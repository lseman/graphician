"""Foreground index writers wait for the same project lock as hooks/watchers."""

from argparse import Namespace
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli import cmd_build, cmd_update
from graphician.interfaces.cli.rebuild import rebuild_lock
from graphician.persistence.store import GraphStore

pytest.importorskip("fcntl")


@pytest.mark.parametrize("command,force,changed", [
    (cmd_build, False, True), (cmd_build, True, True),
    (cmd_update, False, True), (cmd_build, False, False),
])
def test_foreground_writer_waits_then_extracts_under_project_lock(tmp_path, monkeypatch, command, force, changed, capsys):
    root = tmp_path / "project"
    root.mkdir()
    source = root / "example.ts"
    source.write_text("export function run() {}\n")
    db = tmp_path / "index.db"
    args = Namespace(path=str(root), db=str(db), typescript=True, force=False)
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "engine")
    cmd_build(args)
    if changed:
        source.write_text("export function run() {}\nexport function added() {}\n")
    args.force = force
    started = Event()
    out = root / ".graphician"
    build, update = ExtractionPipeline.build, ExtractionPipeline.update
    extract = ExtractionPipeline.extract_file
    def locked_extract(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return extract(*args, **kwargs)

    monkeypatch.setattr(ExtractionPipeline, "extract_file", locked_extract)
    save, save_incremental = GraphStore.save_graph, GraphStore.save_graph_incremental

    def locked_build(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return build(*args, **kwargs)

    def locked_update(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return update(*args, **kwargs)

    def locked_save(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return save(*args, **kwargs)

    def locked_save_incremental(*args, **kwargs):
        with rebuild_lock(out) as acquired:
            assert not acquired
        return save_incremental(*args, **kwargs)

    monkeypatch.setattr(GraphStore, "save_graph", locked_save)
    monkeypatch.setattr(GraphStore, "save_graph_incremental", locked_save_incremental)
    monkeypatch.setattr(ExtractionPipeline, "build", locked_build)
    monkeypatch.setattr(ExtractionPipeline, "update", locked_update)

    def run():
        started.set()
        command(args)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with rebuild_lock(out) as acquired:
            assert acquired
            future = pool.submit(run)
            assert started.wait(3)
            with pytest.raises(TimeoutError):
                future.result(timeout=0.1)
        future.result(timeout=3)
    assert "Waiting for another graph writer" in capsys.readouterr().err
    with GraphStore(db) as store:
        symbol = "added" if changed else "run"
        assert store.load_graph().find_by_qname("file::example.ts::" + symbol) is not None


@pytest.mark.parametrize("command", [cmd_build, cmd_update])
def test_foreground_extraction_failure_releases_project_lock(tmp_path, monkeypatch, command):
    root = tmp_path / "project"
    root.mkdir()
    source = root / "example.ts"
    source.write_text("export function run() {}\n")
    db = tmp_path / "index.db"
    args = Namespace(path=str(root), db=str(db), typescript=True, force=False)
    monkeypatch.setattr("graphician.interfaces.cli.extraction_fingerprint", lambda: "engine")
    cmd_build(args)
    source.write_text("export function added() {}\n")
    args.force = command is cmd_build

    def fail(*_args, **_kwargs):
        raise RuntimeError("extraction failed")

    monkeypatch.setattr(ExtractionPipeline, "_process_file", fail)
    with pytest.raises(RuntimeError, match="extraction failed"):
        command(args)
    with rebuild_lock(root / ".graphician") as acquired:
        assert acquired
    with GraphStore(db) as store:
        assert store.load_graph().find_by_qname("file::example.ts::run") is not None
