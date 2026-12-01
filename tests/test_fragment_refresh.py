"""Updates replay saved fragments and resolve from a clean start."""

from argparse import Namespace

import pytest

from graphician.core.edge import Edge, EdgeKind
from graphician.extraction.compiler import (
    CompilerEdgeEvidence,
    CompilerEvidenceFile,
    apply_compiler_evidence,
)
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli import cmd_build, cmd_update
from graphician.persistence.store import GraphStore
from graphician.persistence.utils import graph_to_payload


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "a.py").write_text("def helper():\n    return 1\n")
    (root / "b.py").write_text("from a import helper\n\ndef run():\n    return helper() + missing()\n")
    (root / "c.py").write_text("def other():\n    return run()\n")
    (root / "notes.md").write_text("# Notes\n\nSee `helper`.\n")
    args = Namespace(path=str(root), db=str(tmp_path / "graph.db"), force=False)
    cmd_build(args)
    return root, args


def _contents(database):
    """Everything stored about the graph, ignoring row ids and order."""
    with GraphStore(database) as store:
        payload = graph_to_payload(store.load_graph())
    for row in (*payload["nodes"], *payload["edges"]):
        del row["valid_from"], row["valid_to"]
    return {key: sorted(map(repr, rows)) for key, rows in payload.items()}


def _clean_contents(root, tmp_path):
    database = tmp_path / "clean.db"
    database.unlink(missing_ok=True)
    cmd_build(Namespace(path=str(root), db=str(database), force=False))
    return _contents(database)


def _parsed(monkeypatch):
    names = []
    process = ExtractionPipeline._process_file

    def record(self, path, root):
        names.append(path.name)
        process(self, path, root)

    monkeypatch.setattr(ExtractionPipeline, "_process_file", record)
    return names


@pytest.mark.parametrize("command", [cmd_update, cmd_build])
@pytest.mark.parametrize("change", ["define_missing", "delete", "document"])
def test_update_matches_clean_build_and_parses_only_changes(
    project, tmp_path, monkeypatch, command, change,
):
    root, args = project
    if change == "define_missing":
        (root / "c.py").write_text("def missing():\n    return 2\n")
        expected = ["c.py"]
    elif change == "delete":
        (root / "a.py").unlink()
        expected = []
    else:
        (root / "notes.md").write_text("# Notes\n\nNow about `run`.\n")
        expected = ["notes.md"]
    parsed = _parsed(monkeypatch)

    command(args)

    assert parsed == expected
    monkeypatch.undo()
    assert _contents(args.db) == _clean_contents(root, tmp_path)


def test_force_build_parses_every_file(project, monkeypatch):
    _, args = project
    parsed = _parsed(monkeypatch)
    args.force = True

    cmd_build(args)

    assert sorted(parsed) == ["a.py", "b.py", "c.py", "notes.md"]


def test_vanished_files_lose_their_fragments(project):
    root, args = project
    (root / "a.py").unlink()

    cmd_update(args)

    with GraphStore(args.db) as store:
        paths = {row[0] for row in store.conn.execute("SELECT path FROM file_fragments")}
    assert paths == {"b.py", "c.py", "notes.md"}


def test_fragments_from_other_extraction_code_are_not_reused(project):
    _, args = project
    with GraphStore(args.db) as store:
        assert store.load_fragments("another-key") == {}


@pytest.mark.parametrize("source_changes", [False, True])
def test_enrichment_edges_survive_while_their_source_is_unchanged(project, source_changes):
    root, args = project
    with GraphStore(args.db) as store:
        graph = store.load_graph()
        source = graph.find_by_qname("file::c.py::other")
        target = graph.find_by_qname("file::a.py::helper")
        edge = Edge.inferred(EdgeKind.CALLS, 0.7)
        edge.properties["resolved_from"] = "jedi_enrichment"
        graph.add_edge(source, target, edge)
        store.save_graph_incremental(graph, store.get_file_hashes())
    changed = root / ("c.py" if source_changes else "b.py")
    changed.write_text(changed.read_text() + "\n\ndef added():\n    return 0\n")

    cmd_update(args)
    cmd_update(args)

    with GraphStore(args.db) as store:
        graph = store.load_graph()
    kept = [
        edge for _, _, _, edge in graph.edges()
        if edge.properties.get("resolved_from") == "jedi_enrichment"
    ]
    assert len(kept) == (0 if source_changes else 1)


def test_existing_rows_keep_the_revision_that_introduced_them(project):
    root, args = project
    with GraphStore(args.db) as store:
        store.conn.execute("UPDATE nodes SET valid_from = 'first'")
        store.conn.execute("UPDATE edges SET valid_from = 'first'")
        store.conn.commit()
    (root / "c.py").write_text("def other():\n    return run()\n\ndef added():\n    return 0\n")

    cmd_update(args)

    with GraphStore(args.db) as store:
        graph = store.load_graph()
    helper = graph.node(graph.find_by_qname("file::a.py::helper"))
    added = graph.node(graph.find_by_qname("file::c.py::added"))
    assert helper.valid_from == "first"
    assert added.valid_from != "first"
    assert any(
        edge.valid_from == "first" and edge.properties
        for _, _, _, edge in graph.edges()
    )


def test_compiler_upgrades_to_extracted_calls_survive_an_update(project):
    root, args = project
    with GraphStore(args.db) as store:
        graph = store.load_graph()
        source = graph.find_by_qname("file::b.py::run")
        target = graph.find_by_qname("file::a.py::helper")
        evidence = CompilerEvidenceFile(1, "test-compiler", (
            CompilerEdgeEvidence("file::b.py::run", "file::a.py::helper", EdgeKind.CALLS, None),
        ))
        assert apply_compiler_evidence(graph, evidence).upgraded == 1
        store.save_graph_incremental(graph, store.get_file_hashes())
    (root / "c.py").write_text("def other():\n    return 3\n")

    cmd_update(args)

    with GraphStore(args.db) as store:
        graph = store.load_graph()
    source = graph.find_by_qname("file::b.py::run")
    target = graph.find_by_qname("file::a.py::helper")
    calls = [edge for node, edge in graph.out_neighbors(source)
             if node == target and edge.kind is EdgeKind.CALLS]
    assert calls and all(edge.properties["provider"] == "test-compiler" for edge in calls)


def test_snapshot_from_rows_matches_snapshot_of_the_loaded_graph(project):
    _, args = project
    with GraphStore(args.db) as store:
        graph = store.load_graph()
        store.create_snapshot("rows")
        store.create_snapshot("loaded", graph)

        assert graph_to_payload(store.load_snapshot("rows")) == graph_to_payload(
            store.load_snapshot("loaded")
        )
        assert any(edge.properties.get("score") for _, _, _, edge in graph.edges())


@pytest.mark.parametrize("requested", ["no", "flag", "environment"])
def test_updates_keep_a_snapshot_only_when_asked(project, monkeypatch, requested):
    root, args = project
    monkeypatch.delenv("GRAPHICIAN_SNAPSHOTS", raising=False)
    if requested == "environment":
        monkeypatch.setenv("GRAPHICIAN_SNAPSHOTS", "1")
    args.snapshot = requested == "flag"
    (root / "c.py").write_text("def other():\n    return 3\n")

    cmd_update(args)

    with GraphStore(args.db) as store:
        assert len(store.list_snapshots()) == (0 if requested == "no" else 1)
