"""The optional MiniLM query backend must agree with the cached reference."""

import math
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from graphician.persistence.embeddings import learned, minilm


def test_gelu_matches_reference():
    values = np.linspace(-10, 10, 2001, dtype=np.float32)
    reference = [0.5 * x * (1 + math.erf(x / math.sqrt(2))) for x in values.tolist()]
    np.testing.assert_allclose(minilm._gelu(values), reference, atol=1e-6, rtol=0)


def test_never_assume_another_snapshot_is_compatible(monkeypatch):
    hub = SimpleNamespace(try_to_load_from_cache=lambda *_: "/cache/other/model.safetensors")
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    assert minilm.load_cached() is None


@pytest.mark.parametrize("force_reference", [False, True])
def test_backend_choice_is_cached(monkeypatch, force_reference):
    monkeypatch.setattr(learned, "_ENCODERS", {})
    monkeypatch.setenv("GRAPHICIAN_MINILM_BACKEND", "sentence-transformers" if force_reference else "")
    fast, reference = object(), object()
    monkeypatch.setattr(minilm, "load_cached", lambda: fast)
    module = SimpleNamespace(SentenceTransformer=lambda *a, **kw: reference)
    monkeypatch.setitem(sys.modules, "sentence_transformers", module)
    expected = reference if force_reference else fast
    assert learned.get_encoder("all-MiniLM-L6-v2") is expected
    assert learned.get_encoder("all-MiniLM-L6-v2") is expected


def test_incomplete_cache_uses_reference_loader(monkeypatch):
    def broken():
        raise OSError("missing tokenizer")

    monkeypatch.setattr(learned, "_ENCODERS", {})
    monkeypatch.delenv("GRAPHICIAN_MINILM_BACKEND", raising=False)
    monkeypatch.setattr(minilm, "load_cached", broken)
    module = SimpleNamespace(SentenceTransformer=lambda *a, **kw: "reference")
    monkeypatch.setitem(sys.modules, "sentence_transformers", module)
    assert learned.get_encoder(minilm.MODEL) == "reference"


def test_cached_vectors_match_sentence_transformers():
    hub = pytest.importorskip("huggingface_hub")
    pytest.importorskip("tokenizers")
    pytest.importorskip("safetensors")
    encoder = minilm.load_cached()
    if encoder is None:
        pytest.skip("supported MiniLM snapshot is not cached")
    reference = pytest.importorskip("sentence_transformers").SentenceTransformer(
        minilm.MODEL, revision=minilm._REVISION, local_files_only=True, device="cpu"
    )
    assert hub.try_to_load_from_cache(minilm.MODEL, "tokenizer.json")
    queries = ["_minimal_context", "  CAFÉ\nhello中文! ", "", "αβ 🥰",
               "how are embeddings refreshed", "RustPython " * 300]
    vectors = encoder.encode(queries, normalize_embeddings=True, show_progress_bar=False)
    expected = reference.encode(queries, normalize_embeddings=True, show_progress_bar=False)
    np.testing.assert_allclose(vectors, expected, atol=2e-6, rtol=0)
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-6)
