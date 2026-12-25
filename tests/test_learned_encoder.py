"""Learned search should work from cache without checking the Hub."""

import sys
from types import SimpleNamespace

import pytest

from graphician.persistence.embeddings import learned


@pytest.mark.parametrize("cached", [True, False])
def test_encoder_prefers_local_files_and_reuses_loaded_model(monkeypatch, cached):
    calls = []
    model = object()

    def load(name, **kwargs):
        calls.append((name, kwargs))
        if kwargs.get("local_files_only") and not cached:
            raise OSError("missing model files")
        return model

    monkeypatch.setattr(learned, "_ENCODERS", {})
    monkeypatch.setitem(sys.modules, "sentence_transformers", SimpleNamespace(SentenceTransformer=load))
    assert learned.get_encoder("example") is model
    assert learned.get_encoder("example") is model
    expected = [("example", {"local_files_only": True})]
    if not cached:
        expected.append(("example", {}))
    assert calls == expected


@pytest.mark.parametrize("omp,mkl,expected", [
    (None, None, "4"), ("9", None, "9"), (None, "6", None),
])
def test_mcp_inference_respects_thread_configuration(monkeypatch, omp, mkl, expected):
    import os

    from graphician.interfaces.cli import cmd_mcp_server
    from graphician.interfaces.transport.mcp import GraphicianMCP

    monkeypatch.setattr(os, "cpu_count", lambda: 16)
    monkeypatch.setattr(os, "sched_getaffinity", lambda _: set(range(16)), raising=False)
    for key, value in (("OMP_NUM_THREADS", omp), ("MKL_NUM_THREADS", mkl)):
        # Make monkeypatch restore the original even when the CLI adds a key.
        monkeypatch.setenv(key, value or "")
        if value is None:
            monkeypatch.delenv(key)
    monkeypatch.setattr(GraphicianMCP, "run", lambda self: None)
    cmd_mcp_server(SimpleNamespace(db=":memory:"))
    assert os.environ.get("OMP_NUM_THREADS") == expected
    assert os.environ.get("MKL_NUM_THREADS") == mkl
