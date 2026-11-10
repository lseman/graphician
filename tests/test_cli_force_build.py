"""A forced build refreshes unchanged files after extractor changes."""

from graphician.core import Node, NodeKind
from graphician.interfaces.cli import main
from graphician.persistence.store import GraphStore


def test_force_build_reextracts_unchanged_sources(tmp_path, monkeypatch, capsys):
    root = tmp_path / "project"
    root.mkdir()
    (root / "example.ts").write_text("// Rotate encryption keys.\nexport const opaque = () => 1;\n")
    db = tmp_path / "index.db"

    def build(*options):
        monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root),
                                         "--typescript", *options])
        main()
        return capsys.readouterr().err

    build()
    with GraphStore(db) as store:
        graph = store.load_graph()
        wanted = graph.find_by_qname("file::example.ts::opaque")
        graph.node(wanted).properties.pop("leading_comments", None)
        graph.add_node(Node.new(NodeKind.FUNCTION, "legacy::stale"))
        hashes = store.get_file_hashes()
        store.save_graph(graph, hashes)

    assert "up to date" in build()
    with GraphStore(db) as store:
        graph = store.load_graph()
        assert graph.find_by_qname("legacy::stale") is not None
        assert not graph.node(graph.find_by_qname("file::example.ts::opaque")).properties.get("leading_comments")

    assert "Built:" in build("--force")
    with GraphStore(db) as store:
        graph = store.load_graph()
        assert graph.find_by_qname("legacy::stale") is None
        node = graph.node(graph.find_by_qname("file::example.ts::opaque"))
        assert "Rotate encryption" in node.properties["leading_comments"]
        assert store.get_file_hashes() == hashes
        assert store.get_metadata("repository_root") == str(root.resolve())


def test_build_automatically_refreshes_after_extraction_fingerprint_change(tmp_path, monkeypatch, capsys):
    root = tmp_path / "project"
    root.mkdir()
    (root / "example.ts").write_text("export const run = () => 1;\n")
    db = tmp_path / "index.db"
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root), "--typescript"])
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "old-engine")
    main()
    with GraphStore(db) as store:
        graph = store.load_graph()
        graph.add_node(Node.new(NodeKind.FUNCTION, "stale::old_extraction"))
        hashes = store.get_file_hashes()
        store.save_graph(graph, hashes)
        assert store.get_metadata("extraction_fingerprint") == "old-engine"
    capsys.readouterr()
    main()
    assert "up to date" in capsys.readouterr().err
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "new-engine")
    main()
    assert "Extraction code or backend changed" in capsys.readouterr().err
    with GraphStore(db) as store:
        assert store.get_metadata("extraction_fingerprint") == "new-engine"
        assert store.get_file_hashes() == hashes
        assert store.load_graph().find_by_qname("stale::old_extraction") is None
    main()
    assert "up to date" in capsys.readouterr().err


def test_legacy_index_without_fingerprint_is_refreshed(tmp_path, monkeypatch, capsys):
    import hashlib

    root = tmp_path / "project"
    root.mkdir()
    source = root / "example.ts"
    source.write_text("export function run() {}\n")
    db = tmp_path / "index.db"
    from graphician.core import Graph

    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "stale::legacy"))
    with GraphStore(db) as store:
        store.save_graph(graph, {"example.ts": hashlib.sha256(source.read_bytes()).hexdigest()})
        assert store.get_metadata("extraction_fingerprint") is None
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root), "--typescript"])
    main()
    assert "Extraction code or backend changed" in capsys.readouterr().err
    with GraphStore(db) as store:
        assert store.load_graph().find_by_qname("stale::legacy") is None
        assert store.get_metadata("extraction_fingerprint")


def test_failed_automatic_rebuild_preserves_previous_graph_and_fingerprint(tmp_path, monkeypatch):
    import pytest

    root = tmp_path / "project"
    root.mkdir()
    (root / "example.ts").write_text("export function run() {}\n")
    db = tmp_path / "index.db"
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root), "--typescript"])
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "old")
    main()
    with GraphStore(db) as store:
        before = store.status()
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "new")

    def fail(*_args, **_kwargs):
        raise RuntimeError("extraction failed")

    monkeypatch.setattr("graphician.interfaces.cli.ExtractionPipeline.build", fail)
    with pytest.raises(RuntimeError, match="extraction failed"):
        main()
    with GraphStore(db) as store:
        assert store.get_metadata("extraction_fingerprint") == "old"
        assert store.status()["node_count"] == before["node_count"]
        assert store.load_graph().find_by_qname("file::example.ts::run") is not None


def test_incremental_cli_entry_points_refresh_changed_extractors(tmp_path, monkeypatch):
    root = tmp_path / "project"
    root.mkdir()
    (root / "example.ts").write_text("export function run() {}\n")
    db = tmp_path / "index.db"
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "current")
    for command in ("update", "rebuild"):
        monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root), "--typescript"])
        main()
        with GraphStore(db) as store:
            graph = store.load_graph()
            graph.add_node(Node.new(NodeKind.FUNCTION, "stale::old_engine"))
            store.save_graph(graph, store.get_file_hashes())
            store.set_metadata("extraction_fingerprint", "old")
        monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), command, str(root), "--typescript"])
        main()
        with GraphStore(db) as store:
            assert store.get_metadata("extraction_fingerprint") == "current"
            assert store.load_graph().find_by_qname("stale::old_engine") is None


def test_hook_rebuild_ignores_outside_queue_paths_and_refreshes_known_paths(tmp_path, monkeypatch):
    from graphician.interfaces.cli.rebuild import queue_pending_changes

    root = tmp_path / "project"
    root.mkdir()
    source = root / "example.ts"
    source.write_text("export function run() {}\n")
    outside = tmp_path / "outside.ts"
    outside.write_text("export function unrelated() {}\n")
    db = tmp_path / "index.db"
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root), "--typescript"])
    main()
    queue_pending_changes(root / ".graphician", [outside, source])
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "rebuild", str(root), "--typescript"])
    main()
    with GraphStore(db) as store:
        graph = store.load_graph()
        assert graph.find_by_qname("file::example.ts::run") is not None
        assert all(node.name != "unrelated" for _, node in graph.nodes())
        assert set(store.get_file_hashes()) == {"example.ts"}
