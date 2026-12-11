"""Edits that leave file interfaces alone are patched into the stored graph."""

import json
from argparse import Namespace

import pytest

from graphician.core.edge import Edge, EdgeKind
from graphician.interfaces import cli
from graphician.persistence.store import GraphStore
from graphician.persistence.utils import graph_to_payload

SOURCES = {
    # Sorted first, so that it defines the placeholders it shares with others.
    "a.py": (
        "from pkg import external\n"
        "from b import Base\n\n"
        "class Child(Base):\n"
        "    def run(self):\n"
        "        self.shared()\n"
        "        mystery()\n"
        "        return external()\n"
    ),
    "b.py": (
        "class Base:\n"
        "    def shared(self):\n"
        "        return mystery()\n\n"
        "def helper():\n"
        "    return 1\n"
    ),
    "test_b.py": (
        "from b import helper\n\n"
        "def test_helper():\n"
        "    assert helper() == 1\n"
    ),
    "web.ts": (
        "export function start() {\n"
        "  run([1].map((value) => value + 1));\n"
        "}\n"
    ),
    "notes.md": "# Notes\n\nSee `helper` and `Base`.\n",
}


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.delenv("GRAPHICIAN_INCREMENTAL", raising=False)
    root = tmp_path / "project"
    root.mkdir()
    for name, source in SOURCES.items():
        (root / name).write_text(source)
    args = Namespace(path=str(root), db=str(tmp_path / "graph.db"), force=False)
    cli.cmd_build_full(args)
    return root, args


@pytest.fixture
def rebuilds(monkeypatch):
    """Record the updates that rebuild the graph."""
    calls = []
    original = cli.refresh_graph

    def record(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(cli, "refresh_graph", record)
    return calls


def _contents(database):
    """Everything stored about the graph, ignoring row ids."""
    with GraphStore(database) as store:
        payload = graph_to_payload(store.load_graph())
        search = {tuple(row) for row in store.conn.execute(
            "SELECT rowid, kind, name, qualified_name FROM nodes_fts")}
        nodes = {tuple(row) for row in store.conn.execute(
            "SELECT id, kind, name, qualified_name FROM nodes")}
        assert search == nodes
        assert store.get_metadata("node_count") == str(len(payload["nodes"]))
        assert store.get_metadata("edge_count") == str(len(payload["edges"]))
        state = store.get_file_hashes()
    rows = {key: sorted(json.dumps(row, sort_keys=True) for row in value)
            for key, value in payload.items()}
    return rows, state


def _assert_matches_clean_build(root, args, tmp_path):
    clean = Namespace(path=str(root), db=str(tmp_path / "clean.db"), force=False)
    (tmp_path / "clean.db").unlink(missing_ok=True)
    cli.cmd_build_full(clean)
    assert _contents(args.db) == _contents(clean.db)


def _edit(root, name, old, new):
    path = root / name
    source = path.read_text()
    assert old in source
    path.write_text(source.replace(old, new))


@pytest.mark.parametrize(("name", "old", "new"), [
    pytest.param("a.py", "        mystery()\n", "        helper()\n", id="resolves-a-new-call"),
    pytest.param("a.py", "        mystery()\n", "", id="drops-a-shared-placeholder"),
    pytest.param("a.py", "    def run(self):\n", "    def run(self):\n        # moved\n",
                 id="moves-lines"),
    pytest.param("a.py", "        self.shared()\n", "        unheard_of()\n",
                 id="adds-a-placeholder"),
    pytest.param("a.py", "        mystery()\n",
                 "        items = []\n        items.append(mystery())\n", id="uses-a-library-type"),
    pytest.param("b.py", "        return mystery()\n", "        return helper()\n",
                 id="edits-a-called-file"),
    pytest.param("test_b.py", "    assert helper() == 1\n", "    assert True\n",
                 id="stops-testing"),
    pytest.param("test_b.py", "    assert helper() == 1\n",
                 "    assert Base().shared() or helper() == 1\n", id="tests-more"),
    pytest.param("web.ts", "export function start() {\n",
                 "export function start() {\n  // moved\n", id="moves-a-callback"),
])
def test_body_edits_are_patched_like_a_clean_build(
    project, rebuilds, tmp_path, name, old, new,
):
    root, args = project
    _edit(root, name, old, new)

    cli.cmd_update(args)

    assert not rebuilds
    _assert_matches_clean_build(root, args, tmp_path)


def test_successive_edits_to_several_files_stay_exact(project, rebuilds, tmp_path):
    root, args = project
    _edit(root, "a.py", "        mystery()\n", "        helper()\n")
    _edit(root, "b.py", "        return mystery()\n", "        return 2\n")
    cli.cmd_update(args)
    _edit(root, "a.py", "        helper()\n", "        mystery()\n")
    cli.cmd_update(args)

    assert not rebuilds
    _assert_matches_clean_build(root, args, tmp_path)


@pytest.mark.parametrize(("name", "old", "new"), [
    pytest.param("b.py", "def helper():", "def renamed():", id="renamed-definition"),
    pytest.param("a.py", "from b import Base\n", "from b import Base, helper\n", id="new-import"),
    pytest.param("a.py", "class Child(Base):", "class Child:", id="changed-base-class"),
    pytest.param("web.ts", "export function start() {\n",
                 "export function other() {}\nexport function start() {\n", id="new-function"),
    pytest.param("notes.md", "See", "Read", id="document"),
])
def test_interface_edits_rebuild(project, rebuilds, tmp_path, name, old, new):
    root, args = project
    _edit(root, name, old, new)

    cli.cmd_update(args)

    assert rebuilds
    _assert_matches_clean_build(root, args, tmp_path)


@pytest.mark.parametrize(("document", "old", "new", "rebuilt"), [
    # The first call gives the document something to link to.
    pytest.param("`lonely`", "        mystery()\n", "        lonely()\n", True,
                 id="mentioned-placeholder-appears"),
    # Another file still calls it, so the link stays where it is.
    pytest.param("`mystery`", "        mystery()\n", "", False,
                 id="mentioned-placeholder-stays"),
    # Edits to calls no document names need no check.
    pytest.param("`external_thing`", "        return external()\n", "        return 0\n", False,
                 id="unrelated-mention"),
])
def test_document_links_to_placeholders_follow_calls(
    project, rebuilds, tmp_path, document, old, new, rebuilt,
):
    root, args = project
    (root / "notes.md").write_text(f"# Notes\n\nSee {document}.\n")
    cli.cmd_update(args)
    rebuilds.clear()
    _edit(root, "a.py", old, new)

    cli.cmd_update(args)

    assert bool(rebuilds) is rebuilt
    _assert_matches_clean_build(root, args, tmp_path)


@pytest.mark.parametrize("change", ["added", "deleted"])
def test_added_and_deleted_files_rebuild(project, rebuilds, tmp_path, change):
    root, args = project
    if change == "added":
        (root / "c.py").write_text("def mystery():\n    return 3\n")
    else:
        (root / "test_b.py").unlink()

    cli.cmd_update(args)

    assert rebuilds
    _assert_matches_clean_build(root, args, tmp_path)


@pytest.mark.parametrize("reason", ["disabled", "other-writer", "tsconfig", "damaged"])
def test_updates_rebuild_when_the_stored_graph_cannot_be_patched(
    project, rebuilds, monkeypatch, tmp_path, reason,
):
    root, args = project
    if reason == "disabled":
        monkeypatch.setenv("GRAPHICIAN_INCREMENTAL", "0")
    elif reason == "other-writer":
        with GraphStore(args.db) as store:
            store.save_graph_incremental(store.load_graph(), store.get_file_hashes())
    elif reason == "tsconfig":
        (root / "tsconfig.json").write_text('{"compilerOptions": {"baseUrl": "."}}')
    else:
        # A row the update expects to replace is gone, with the counts intact.
        with GraphStore(args.db) as store:
            store.conn.execute(
                "UPDATE edges SET properties = '{\"altered\": true}' WHERE kind = 'calls'")
            store.conn.commit()
    _edit(root, "a.py", "        mystery()\n", "        helper()\n")

    cli.cmd_update(args)

    assert rebuilds
    if reason != "damaged":
        _assert_matches_clean_build(root, args, tmp_path)


def test_enrichment_edges_of_the_edited_file_are_dropped(project, tmp_path):
    root, args = project
    with GraphStore(args.db) as store:
        graph = store.load_graph()
        edge = Edge.inferred(EdgeKind.CALLS, 0.7)
        edge.properties["resolved_from"] = "jedi_enrichment"
        graph.add_edge(graph.find_by_qname("file::a.py::Child::run"),
                       graph.find_by_qname("file::b.py::helper"), edge)
        store.save_graph_incremental(graph, store.get_file_hashes())
    _edit(root, "b.py", "    return 1\n", "    return 2\n")
    cli.cmd_update(args)  # Rebuilds, after which in-place updates apply again.
    _edit(root, "a.py", "        mystery()\n", "        helper()\n")

    cli.cmd_update(args)

    _assert_matches_clean_build(root, args, tmp_path)


def test_patched_rows_keep_ids_and_introducing_revisions(project, rebuilds):
    root, args = project
    with GraphStore(args.db) as store:
        store.conn.execute("UPDATE nodes SET valid_from = 'first'")
        store.conn.execute("UPDATE edges SET valid_from = 'first'")
        store.conn.commit()
        query = "SELECT id, valid_from FROM nodes WHERE qualified_name = 'file::a.py::Child::run'"
        before = tuple(store.conn.execute(query).fetchone())
    _edit(root, "a.py", "    def run(self):\n", "    def run(self):\n        # moved\n")

    cli.cmd_update(args)

    assert not rebuilds
    with GraphStore(args.db) as store:
        assert tuple(store.conn.execute(query).fetchone()) == before
        revisions = {row[0] for row in store.conn.execute("SELECT valid_from FROM edges")}
    assert revisions == {"first"}
