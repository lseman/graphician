"""Reference retrieval and budget accounting must not favor the graph method."""

from __future__ import annotations

from graphician.evaluation_bm25 import BM25Baseline, _terms
from graphician.evaluation_retrieval import _budgeted_context, _context


def test_bm25_normalizes_length_and_saturates_repetition(tmp_path):
    long = tmp_path / "a.py"
    short = tmp_path / "z.py"
    long.write_text("focus " * 3 + "filler " * 1000)
    short.write_text("focus")
    baseline = BM25Baseline(tmp_path, [long, short])
    # Raw frequency favors a.py; BM25 favors the concise matching document.
    assert baseline.search("focus", 20) == ["z.py", "a.py"]
    assert baseline.search("focus focus focus", 20) == baseline.search("focus", 20)


def test_bm25_rare_terms_beat_frequent_common_terms(tmp_path):
    paths = [tmp_path / name for name in ("a.py", "b.py", "c.py")]
    for path, source in zip(paths, ("rare common", "common " * 20, "common " * 20), strict=True):
        path.write_text(source)
    baseline = BM25Baseline(tmp_path, list(reversed(paths)))
    assert baseline.search("rare common", 20) == ["a.py", "b.py", "c.py"]
    assert baseline.search("common", 1) == ["b.py"]


def test_bm25_tokenization_paths_and_corpus_are_explicit(tmp_path):
    source = tmp_path / "HTTPClient.py"
    source.write_text("def read_body(): return 'CAFÉ'\n")
    ignored = tmp_path / "ignored.py"
    ignored.write_text("client " * 100)
    baseline = BM25Baseline(tmp_path, [source, source])
    assert baseline.document_count == 1
    assert _terms("HTTPClient.read_body CAFÉ") == ["http", "client", "read", "body", "café"]
    for query in ("http client", "read body", "café"):
        assert baseline.search(query, 20) == ["HTTPClient.py"]
    for query in ("", "---", "unknown"):
        assert baseline.search(query, 20) == []
    assert baseline.search("body", 0) == []
    assert baseline.search("body", -1) == []
    assert BM25Baseline(tmp_path, []).search("body", 20) == []


def test_budget_packing_matches_serialized_context_at_exact_boundaries(tmp_path):
    (tmp_path / "a.py").write_text("café 🌍")
    (tmp_path / "b.py").write_text("target")
    one, _ = _context(tmp_path, ["a.py"])
    both, _ = _context(tmp_path, ["a.py", "b.py"])
    rows = _budgeted_context(tmp_path, ["a.py", "b.py"], {"b.py"}, (one - 1, one, both))
    assert [row["files"] for row in rows] == [[], ["a.py"], ["a.py", "b.py"]]
    assert [row["context_tokens_estimate"] for row in rows] == [0, one, both]
    assert [row["recall"] for row in rows] == [0, 0, 1]
    assert rows[-1]["reciprocal_rank"] == 0.5


def test_budget_packing_never_skips_oversized_files_or_uses_gold_labels(tmp_path):
    (tmp_path / "large.py").write_text("x" * 40000)
    (tmp_path / "gold.py").write_text("target")
    rows = _budgeted_context(tmp_path, ["large.py", "gold.py"], {"gold.py"})
    assert rows[0]["files"] == rows[1]["files"] == []
    assert rows[2]["files"] == ["large.py", "gold.py"]
    assert _budgeted_context(tmp_path, [], {"gold.py"})[0]["recall"] == 0
