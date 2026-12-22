"""Watcher upgrades cannot mix extractors or drop queued work on failures."""

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli import watch
from graphician.interfaces.cli.rebuild import (
    drain_pending_changes,
    queue_pending_changes,
    rebuild_lock,
)
from graphician.persistence.store import GraphStore

pytest.importorskip("fcntl")


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "project"
    root.mkdir()
    source = root / "example.ts"
    source.write_text("export function run() {}\n")
    out = root / ".graphician"
    pipeline = ExtractionPipeline(LanguageRegistry(), strict=True, workers=1)
    monkeypatch.setattr(watch, "extraction_fingerprint", lambda: "new")
    monkeypatch.setattr(watch, "apply_resource_limits", lambda: None)
    monkeypatch.setattr(watch, "get_git_head", lambda _: "new-commit")
    with GraphStore(tmp_path / "index.db") as store:
        graph = Graph()
        graph.add_node(Node.new(NodeKind.FUNCTION, "stale::old_engine"))
        store.save_graph(graph)
        store.set_metadata("extraction_fingerprint", "old")
        store.set_metadata("indexed_commit", "old-commit")
        yield root, source, out, pipeline, store


def test_watcher_refreshes_under_lock_then_preserves_no_change_fast_path(project, monkeypatch):
    root, _, out, pipeline, store = project
    build = pipeline.build
    builds = []
    extractions = []
    extract = pipeline.extract_file

    def locked_extract(path, root):
        with rebuild_lock(out) as acquired:
            assert not acquired, "incremental extraction must retain the watcher lock"
        extractions.append(path)
        return extract(path, root)

    monkeypatch.setattr(pipeline, "extract_file", locked_extract)

    def locked_build(path, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired, "extraction must retain the watcher rebuild lock"
        builds.append(path)
        return build(path, **kwargs)

    save = store.save_graph

    def locked_save(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired, "persistence must retain the watcher rebuild lock"
        return save(*args, **kwargs)

    monkeypatch.setattr(pipeline, "build", locked_build)
    monkeypatch.setattr(store, "save_graph", locked_save)
    assert watch._run_update(store, pipeline, root, out)
    assert store.get_metadata("extraction_fingerprint") == "new"
    assert store.get_metadata("indexed_commit") == "new-commit"
    assert store.load_graph().find_by_qname("stale::old_engine") is None
    assert not watch._run_update(store, pipeline, root, out)
    source = root / "example.ts"
    source.write_text("export function run() {}\nexport function added() {}\n")
    assert watch._run_update(store, pipeline, root, out)
    assert len(builds) == 1, "declaration updates should not rebuild the full graph"
    assert source in extractions, "the incremental refresh must extract under the same lock"
    assert store.load_graph().find_by_qname("file::example.ts::added") is not None
    assert store.get_metadata("extraction_fingerprint") == "new"


def test_failed_refresh_requeues_pending_paths_and_preserves_old_index(project, monkeypatch):
    root, source, out, pipeline, store = project
    queue_pending_changes(out, [source])

    def fail(*_args, **_kwargs):
        raise RuntimeError("extractor failed")

    monkeypatch.setattr(pipeline, "build", fail)
    with pytest.raises(RuntimeError, match="extractor failed"):
        watch._run_update(store, pipeline, root, out)
    assert drain_pending_changes(out) == [source]
    assert store.get_metadata("extraction_fingerprint") == "old"
    assert store.get_metadata("indexed_commit") == "old-commit"
    assert store.load_graph().find_by_qname("stale::old_engine") is not None


def test_busy_watcher_does_not_drain_existing_pending_work(project):
    root, source, out, pipeline, store = project
    pending = root / "already-queued.ts"
    queue_pending_changes(out, [pending])
    with rebuild_lock(out) as acquired:
        assert acquired
        assert not watch._run_update(store, pipeline, root, out)
        assert store.get_metadata("extraction_fingerprint") == "old"
    assert {pending, source} <= set(drain_pending_changes(out))
    lock = out / ".rebuild.lock"
    inode = lock.stat().st_ino
    with rebuild_lock(out) as acquired:
        assert acquired
        assert lock.stat().st_ino == inode
    assert lock.stat().st_ino == inode


def test_unrelated_queued_paths_do_not_abort_project_updates(project):
    root, _, out, pipeline, store = project
    assert watch._run_update(store, pipeline, root, out)
    outside = root.parent / "outside.ts"
    outside.write_text("export function unrelated() {}\n")
    queue_pending_changes(out, [outside, root / "never-indexed.ts"])
    assert not watch._run_update(store, pipeline, root, out)
    assert not drain_pending_changes(out)
    assert all(node.name != "unrelated" for _, node in store.load_graph().nodes())


def test_queued_deletion_removes_previously_indexed_symbols(project):
    root, source, out, pipeline, store = project
    assert watch._run_update(store, pipeline, root, out)
    source.unlink()
    queue_pending_changes(out, [source])
    assert watch._run_update(store, pipeline, root, out)
    assert store.load_graph().find_by_qname("file::example.ts::run") is None
    assert "example.ts" not in store.get_file_hashes()
