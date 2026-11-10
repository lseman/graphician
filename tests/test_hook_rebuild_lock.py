"""Hook rebuilds cooperate with watchers and preserve pending work on failure."""

import pytest

from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli import main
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
    db = tmp_path / "index.db"
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "engine")
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "build", str(root), "--typescript"])
    main()
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "rebuild", str(root), "--typescript"])
    return root, source, db, root / ".graphician"


@pytest.mark.parametrize("upgrade", [False, True])
def test_hook_holds_rebuild_lock_during_extraction_and_persistence(project, monkeypatch, upgrade):
    _, source, db, out = project
    if upgrade:
        with GraphStore(db) as store:
            store.set_metadata("extraction_fingerprint", "old-engine")
    queue_pending_changes(out, [source])
    update = ExtractionPipeline.update
    build = ExtractionPipeline.build
    save = GraphStore.save_graph

    def locked_update(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return update(*args, **kwargs)

    def locked_build(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return build(*args, **kwargs)

    def locked_save(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return save(*args, **kwargs)

    monkeypatch.setattr(ExtractionPipeline, "update", locked_update)
    monkeypatch.setattr(ExtractionPipeline, "build", locked_build)
    monkeypatch.setattr(GraphStore, "save_graph", locked_save)
    main()
    assert drain_pending_changes(out) == []


@pytest.mark.parametrize("upgrade", [False, True])
def test_failed_hook_update_requeues_drained_paths(project, monkeypatch, upgrade):
    _, source, db, out = project
    previous = "old-engine" if upgrade else "engine"
    with GraphStore(db) as store:
        store.set_metadata("extraction_fingerprint", previous)
    queue_pending_changes(out, [source])

    def fail(*_args, **_kwargs):
        raise RuntimeError("update failed")

    monkeypatch.setattr(ExtractionPipeline, "build" if upgrade else "update", fail)
    with pytest.raises(RuntimeError, match="update failed"):
        main()
    assert drain_pending_changes(out) == [source]
    with GraphStore(db) as store:
        assert store.load_graph().find_by_qname("file::example.ts::run") is not None
        assert store.get_metadata("extraction_fingerprint") == previous


def test_busy_hook_queues_work_without_starting_another_update(project, monkeypatch):
    _, source, _, out = project
    queue_pending_changes(out, [source])

    def unexpected(*_args, **_kwargs):
        raise AssertionError("busy hook must not run extraction")

    monkeypatch.setattr(ExtractionPipeline, "update", unexpected)
    with rebuild_lock(out) as acquired:
        assert acquired
        main()
    assert source in drain_pending_changes(out)


def test_missing_hook_project_is_rejected_without_creating_it(tmp_path, monkeypatch):
    root = tmp_path / "missing-project"
    db = tmp_path / "index.db"
    monkeypatch.setattr("sys.argv", ["graphician", "--db", str(db), "rebuild", str(root)])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    assert not root.exists()
    assert not db.exists()
