"""Pending hook paths survive writers racing with a queue drain."""

import contextlib
import multiprocessing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import pytest

from graphician.interfaces.cli.rebuild import drain_pending_changes, queue_pending_changes

pytest.importorskip("fcntl")


def test_append_during_drain_is_returned_now_or_remains_queued(tmp_path, monkeypatch):
    first, second = Path("first.ts"), Path("second.ts")
    queue_pending_changes(tmp_path, [first])
    read = Event()
    release = Event()
    original = Path.read_text

    def paused_read(path, *args, **kwargs):
        content = original(path, *args, **kwargs)
        if path.name == ".pending_changes" and not read.is_set():
            read.set()
            assert release.wait(3)
        return content

    monkeypatch.setattr(Path, "read_text", paused_read)
    with ThreadPoolExecutor(max_workers=2) as pool:
        draining = pool.submit(drain_pending_changes, tmp_path)
        try:
            assert read.wait(3)
            writing = pool.submit(queue_pending_changes, tmp_path, [second])
            # A serialized writer waits for the drainer to finish.
            with contextlib.suppress(TimeoutError):
                writing.result(timeout=0.2)
        finally:
            release.set()
        returned = draining.result(timeout=3)
        writing.result(timeout=3)
    remaining = drain_pending_changes(tmp_path)
    assert set(returned + remaining) == {first, second}


def _enqueue_batches(directory, writer):
    for batch in range(20):
        queue_pending_changes(Path(directory), [Path(f"writer{writer}/{batch}-{item}.ts")
                                                for item in range(3)])


def test_multiple_hook_processes_and_a_drainer_preserve_every_path(tmp_path):
    context = multiprocessing.get_context("spawn")
    processes = [context.Process(target=_enqueue_batches, args=(str(tmp_path), writer))
                 for writer in range(3)]
    received = set()
    try:
        for process in processes:
            process.start()
        for _ in range(200):
            received.update(drain_pending_changes(tmp_path))
            for process in processes:
                process.join(timeout=0.01)
            if not any(process.is_alive() for process in processes):
                break
        assert all(process.exitcode == 0 for process in processes)
        received.update(drain_pending_changes(tmp_path))
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
            process.join(timeout=3)
    expected = {Path(f"writer{writer}/{batch}-{item}.ts")
                for writer in range(3) for batch in range(20) for item in range(3)}
    assert received == expected
    assert drain_pending_changes(tmp_path) == []


def test_pending_paths_are_classified_against_discovered_and_indexed_files(tmp_path):
    from graphician.interfaces.cli.rebuild import classify_pending_changes

    changed, deleted = classify_pending_changes(tmp_path, [
        Path("./nested/../live.ts"), tmp_path / "live.ts", Path("removed.ts"),
        tmp_path.parent / "outside.ts", Path("../outside.ts"), Path("ignored.ts"),
    ], {"live.ts": "same-hash"}, {"live.ts": "same-hash", "removed.ts": "old-hash"})
    assert changed == ["live.ts"]  # Explicit queued refresh works even with identical bytes.
    assert deleted == ["removed.ts"]
