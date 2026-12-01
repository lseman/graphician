"""Labeled file retrieval evaluation with a shared source corpus and context cost."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import time
from collections import Counter
from pathlib import Path
from typing import Any

from .analysis.search import hybrid_search
from .analysis.search.vocabulary import _extract_query_identifiers
from .core.graph import Graph
from .evaluation_bm25 import BM25Baseline
from .persistence.store import GraphStore

_CUTOFFS = (1, 5, 10, 20)
_CONTEXT_BUDGETS = (2000, 8000, 16000)


def ranking_metrics(ranked: list[str], relevant: set[str]) -> dict[str, float]:
    """Binary relevance metrics, with each retrieved item counted once."""
    unique = list(dict.fromkeys(ranked))
    first = next((i for i, item in enumerate(unique, 1) if item in relevant), 0)
    metrics = {"reciprocal_rank": 1 / first if first else 0.0}
    for k in _CUTOFFS:
        hits = sum(item in relevant for item in unique[:k])
        gain = sum(1 / math.log2(i + 1) for i, item in enumerate(unique[:k], 1)
                   if item in relevant)
        ideal = sum(1 / math.log2(i + 1) for i in range(1, min(k, len(relevant)) + 1))
        metrics[f"recall_at_{k}"] = hits / len(relevant) if relevant else 0.0
        metrics[f"precision_at_{k}"] = hits / k
        metrics[f"ndcg_at_{k}"] = gain / ideal if ideal else 0.0
    return metrics


def _relative(root: Path, value: str) -> str:
    path = Path(value.replace("\\", "/"))
    if path.is_absolute():
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            return path.as_posix()
    return path.as_posix()


def _symbol_source(graph: Graph, symbol: str) -> str | None:
    nid = graph.find_by_qname(symbol)
    node = graph.node(nid) if nid is not None else None
    if (node is None or not node.source_uri or node.source_uri == "."
            or node.properties.get("_stub") or node.properties.get("is_stub")):
        return None
    return node.source_uri


def _labels(
    query: dict[str, Any], graph: Graph, root: Path, corpus: set[str],
) -> tuple[set[str], set[str], str]:
    files = query.get("relevant_files", [])
    symbols = query.get("relevant_symbols", [])
    for field, values in (("relevant_files", files), ("relevant_symbols", symbols)):
        if not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values):
            raise ValueError(f"{field} must be a list of non-empty strings")
    relevant_files = {_relative(root, value) for value in files}
    relevant_symbols = set(symbols)
    if not files and not symbols and (expected := query.get("expected")):
        # Legacy labels are allowed only when they identify one definition.
        matches = [node.qualified_name for _, node in graph.nodes()
                   if node.source_uri and (node.qualified_name == expected
                                          or node.name == expected)]
        if len(matches) != 1:
            return set(), set(), "ambiguous_label" if matches else "missing_label"
        relevant_symbols.add(matches[0])
    for symbol in relevant_symbols:
        source = _symbol_source(graph, symbol)
        if source is None:
            # Explicit source-file labels remain valid even when extraction
            # missed a symbol. Its symbol retrieval score must still count.
            if files:
                continue
            return relevant_files, relevant_symbols, "missing_label"
        relevant_files.add(_relative(root, source))
    if not relevant_files:
        return relevant_files, relevant_symbols, "unlabeled"
    if relevant_files - corpus:
        return relevant_files, relevant_symbols, "missing_label"
    return relevant_files, relevant_symbols, "labeled"


class _LexicalBaseline:
    """Rank identical source files by literal match count, with stable ties."""

    def __init__(self, root: Path, paths: list[Path]):
        self.root = root
        self.paths = sorted(paths)
        self.rg = shutil.which("rg")
        self.name = "rg_literal_match_count" if self.rg else "python_literal_match_count"

    def search(self, query: str, limit: int) -> list[str]:
        terms = list(dict.fromkeys(_extract_query_identifiers(query)))
        if not terms:
            return []
        counts: Counter[str] = Counter()
        if self.rg:
            patterns = [argument for term in terms for argument in ("-e", term)]
            for start in range(0, len(self.paths), 256):
                result = subprocess.run(
                    [self.rg, "--json", "--ignore-case", "--fixed-strings", *patterns, "--",
                     *(str(path) for path in self.paths[start:start + 256])],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
                )
                if result.returncode not in (0, 1):
                    raise RuntimeError(f"rg baseline failed: {result.stderr.strip()}")
                for line in result.stdout.splitlines():
                    event = json.loads(line)
                    if event["type"] == "match":
                        data = event["data"]
                        path = data["path"].get("text")
                        if path is not None:
                            counts[_relative(self.root, path)] += len(data["submatches"])
        else:
            for path in self.paths:
                text = path.read_text(encoding="utf-8", errors="replace").lower()
                count = sum(text.count(term.lower()) for term in terms)
                if count:
                    counts[_relative(self.root, str(path))] = count
        return sorted(counts, key=lambda path: (-counts[path], path))[:limit]


def _context(root: Path, paths: list[str]) -> tuple[int, float]:
    start = time.perf_counter()
    payload = [{"path": path, "source": (root / path).read_text(encoding="utf-8", errors="replace")}
               for path in paths]
    tokens = math.ceil(len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) / 4)
    return tokens if payload else 0, (time.perf_counter() - start) * 1000


def _budgeted_context(
    root: Path, paths: list[str], relevant: set[str],
    budgets: tuple[int, ...] = _CONTEXT_BUDGETS,
) -> list[dict[str, Any]]:
    """Pack a ranked prefix of whole files, stopping at the first overflow.

    Use the same serialized UTF-8 byte estimator as _context, including list
    separators. Never skip large files or consult relevance to decide packing.
    """
    sizes = [len(json.dumps({
        "path": path, "source": (root / path).read_text(encoding="utf-8", errors="replace"),
    }, ensure_ascii=False).encode("utf-8")) for path in paths]
    results = []
    for budget in budgets:
        packed: list[str] = []
        used_bytes = 2  # JSON list brackets
        for path, size in zip(paths, sizes, strict=True):
            candidate_bytes = used_bytes + size + (2 if packed else 0)
            if math.ceil(candidate_bytes / 4) > budget:
                break
            used_bytes = candidate_bytes
            packed.append(path)
        results.append({
            "budget_tokens_estimate": budget, "files": packed,
            "context_tokens_estimate": math.ceil(used_bytes / 4) if packed else 0,
            "recall": len(set(packed) & relevant) / len(relevant) if relevant else 0.0,
            "reciprocal_rank": ranking_metrics(packed, relevant)["reciprocal_rank"],
        })
    return results


def _corpus_provenance(
    root: Path, corpus: dict[str, Path], store: GraphStore,
) -> dict[str, Any]:
    """Fingerprint the actual comparison corpus and check its indexed bytes."""
    current = {name: hashlib.sha256(path.read_bytes()).hexdigest()
               for name, path in sorted(corpus.items())}
    indexed = {_relative(root, name): digest for name, digest in store.get_file_hashes().items()}
    changed = [name for name, digest in current.items()
               if name in indexed and indexed[name] != digest]
    missing = sorted(current.keys() - indexed.keys())
    encoded = json.dumps(current, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "corpus_sha256": hashlib.sha256(encoded).hexdigest(),
        "corpus_fingerprint_format": "SHA-256 of sorted JSON path-to-SHA-256 mapping",
        "corpus_matches_indexed_hashes": not changed and not missing if indexed else None,
        "changed_corpus_files": changed,
        "unindexed_corpus_files": missing,
    }


def _definition_provenance(graph: Graph, root: Path) -> dict[str, Any]:
    """Identify extracted source records independently of transient node IDs.

    This fingerprints searchable definition fields, not call edges or vectors.
    Matching source hashes alone cannot detect an older/incomplete extraction.
    """
    digest = hashlib.sha256()
    count = 0
    for _, node in sorted(graph.nodes(), key=lambda item: item[1].qualified_name):
        if not node.source_uri or node.source_uri == ".":
            continue
        record = [node.qualified_name, node.kind.value, node.name,
                  _relative(root, node.source_uri), node.line_start, node.line_end,
                  node.source_text, node.properties.get("leading_comments")]
        digest.update(json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        digest.update(b"\n")
        count += 1
    return {
        "graph_node_count": graph.node_count(),
        "graph_edge_count": graph.edge_count(),
        "source_record_count": count,
        "definitions_sha256": digest.hexdigest(),
        "definitions_fingerprint_format": (
            "SHA-256 of qualified-name-sorted JSON records: qualified name, kind, name, "
            "relative source URI, start/end lines, source text, leading comments; newline-delimited; "
            "excludes edges, embeddings, and other properties"
        ),
    }


def evaluate_retrieval(
    repo: Path, store: GraphStore, config: dict[str, Any], source_files: list[Path],
) -> list[dict[str, Any]]:
    """Evaluate exact labels against hybrid search, literal matching and BM25.

    All methods return at most 20 distinct files and read their complete source.
    Latencies measure in-process retrieval and source reading separately. The
    initial graph load is reported separately; warm retrieval repeats each query.
    This is a retrieval benchmark, not an agent-success evaluation.
    """
    root = repo.resolve()
    start = time.perf_counter()
    graph = store.load_graph()
    graph_load_ms = (time.perf_counter() - start) * 1000
    required = config.get("required_symbols", [])
    if not isinstance(required, list) or any(not isinstance(name, str) or not name for name in required):
        raise ValueError("required_symbols must be a list of non-empty strings")
    required = list(dict.fromkeys(required))
    missing_required = []
    for name in required:
        if _symbol_source(graph, name) is None:
            missing_required.append(name)
    corpus = {_relative(root, str(path.resolve())): path.resolve() for path in source_files}
    provenance = _corpus_provenance(root, corpus, store)
    baseline = _LexicalBaseline(root, list(corpus.values()))
    start = time.perf_counter()
    bm25 = BM25Baseline(root, list(corpus.values()))
    bm25_build_ms = (time.perf_counter() - start) * 1000
    rows: list[dict[str, Any]] = []
    for query in config.get("search_queries", []):
        text = query.get("query")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("search query must be a non-empty string")
        relevant, symbols, status = _labels(query, graph, root, set(corpus))
        unavailable_symbols = sorted(symbol for symbol in symbols
                                     if _symbol_source(graph, symbol) is None)
        row: dict[str, Any] = {"query": text, "label_status": status,
                               "relevant_files": sorted(relevant), "relevant_symbols": sorted(symbols),
                               "unavailable_symbols": unavailable_symbols}
        if status != "labeled":
            rows.append(row)
            continue
        start = time.perf_counter()
        hybrid_search(graph, text, limit=100, store=store)
        row["graph_first_retrieval_ms"] = (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        hits = hybrid_search(graph, text, limit=100, store=store)["results"]
        row["graph_warm_retrieval_ms"] = (time.perf_counter() - start) * 1000
        graph_files = list(dict.fromkeys(
            path for hit in hits if hit["source_uri"]
            and (path := _relative(root, hit["source_uri"])) in corpus
        ))[:20]
        start = time.perf_counter()
        lexical_files = baseline.search(text, 20)
        row["lexical_retrieval_ms"] = (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        bm25_files = bm25.search(text, 20)
        row["bm25_retrieval_ms"] = (time.perf_counter() - start) * 1000
        for method, files in (("graph", graph_files), ("lexical", lexical_files),
                              ("bm25", bm25_files)):
            row[f"{method}_files"] = files
            metrics = ranking_metrics(files, relevant)
            row.update({f"{method}_{key}": round(value, 6) for key, value in metrics.items()})
            tokens, read_ms = _context(root, files)
            row[f"{method}_context_tokens_estimate"] = tokens
            row[f"{method}_context_read_ms"] = read_ms
            row[f"{method}_budgeted_context"] = _budgeted_context(root, files, relevant)
            row[f"{method}_relevant_files_per_1000_tokens"] = (
                round(len(set(files) & relevant) * 1000 / tokens, 6) if tokens else None
            )
        if symbols:
            row["symbol_reciprocal_rank"] = ranking_metrics(
                [hit["qualified_name"] for hit in hits[:20]
                 if hit["qualified_name"] not in unavailable_symbols], symbols,
            )["reciprocal_rank"]
        row["rank"] = next((i for i, path in enumerate(graph_files, 1) if path in relevant), 0)
        row["reciprocal_rank"] = row["graph_reciprocal_rank"]
        rows.append(row)
    labeled = [row for row in rows if row["label_status"] == "labeled"]
    aggregate: dict[str, Any] = {
        "_aggregate": True, "evaluation_kind": "file_retrieval", "query_count": len(rows),
        "configured_commit": config.get("commit"),
        "indexed_commit": store.get_metadata("indexed_commit"),
        "indexed_extraction_fingerprint": store.get_metadata("extraction_fingerprint"),
        "required_symbol_count": len(required),
        "extracted_required_symbol_count": len(required) - len(missing_required),
        "missing_required_symbols": missing_required,
        "required_symbol_coverage": (
            (len(required) - len(missing_required)) / len(required) if required else None
        ),
        "evaluation_note": config.get("evaluation_note"),
        "evaluated_query_count": len(labeled), "skipped_query_count": len(rows) - len(labeled),
        "corpus_file_count": len(corpus), "baseline": baseline.name,
        "bm25_baseline": bm25.name, "bm25_build_ms": round(bm25_build_ms, 3),
        "bm25_parameters": {"k1": bm25.k1, "b": bm25.b,
                            "query_term_frequency": "binary",
                            "tokenizer": bm25.tokenizer,
                            "document": "relative path plus complete source",
                            "idf": "log(1 + (N - df + 0.5) / (df + 0.5))"},
        "graph_load_ms": round(graph_load_ms, 3), "file_limit": 20,
        "graph_symbol_candidate_limit": 100, "context_unit": "complete_source_files",
        "token_estimator": "UTF-8 JSON bytes / 4; not model-tokenized",
        "context_budgets_tokens_estimate": list(_CONTEXT_BUDGETS),
        "context_packing": "ranked prefix of complete files; stop at first overflow; no truncation",
        "latency_scope": "in-process search; first graph load and context reads reported separately",
        **provenance,
        **_definition_provenance(graph, root),
    }
    for method in ("graph", "lexical", "bm25"):
        for key in ranking_metrics([], {"gold"}):
            values = [row[f"{method}_{key}"] for row in labeled]
            aggregate[f"mean_{method}_{key}"] = round(sum(values) / len(values), 6) if values else None
        for budget in _CONTEXT_BUDGETS:
            values = [packed["recall"] for row in labeled
                      for packed in row[f"{method}_budgeted_context"]
                      if packed["budget_tokens_estimate"] == budget]
            aggregate[f"mean_{method}_recall_at_{budget}_tokens_estimate"] = (
                round(sum(values) / len(values), 6) if values else None
            )
    symbol_values = [row["symbol_reciprocal_rank"] for row in labeled
                     if "symbol_reciprocal_rank" in row]
    aggregate["symbol_evaluated_query_count"] = len(symbol_values)
    aggregate["queries_with_unavailable_symbols"] = sum(
        bool(row["unavailable_symbols"]) for row in labeled
    )
    aggregate["mean_symbol_reciprocal_rank"] = (
        round(sum(symbol_values) / len(symbol_values), 6) if symbol_values else None
    )
    for field in ("graph_warm_retrieval_ms", "lexical_retrieval_ms", "bm25_retrieval_ms",
                  "graph_context_tokens_estimate", "lexical_context_tokens_estimate",
                  "bm25_context_tokens_estimate"):
        values = sorted(row[field] for row in labeled)
        aggregate[f"mean_{field}"] = round(sum(values) / len(values), 3) if values else None
        if field.endswith("_ms"):
            for percentile in (50, 95):
                aggregate[f"{field}_p{percentile}"] = (
                    round(values[math.ceil((len(values) - 1) * percentile / 100)], 3)
                    if values else None
                )
    configured = config.get("commit")
    indexed = store.get_metadata("indexed_commit")
    aggregate["graph_revision_matches_config"] = configured == indexed if configured and indexed else None
    if shutil.which("git"):
        revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                                  capture_output=True, text=True, timeout=5)
        aggregate["working_commit"] = revision.stdout.strip() if revision.returncode == 0 else None
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=root,
                               capture_output=True, text=True, timeout=5)
        aggregate["working_tree_dirty"] = bool(dirty.stdout.strip()) if dirty.returncode == 0 else None
    aggregate["mrr"] = aggregate["mean_graph_reciprocal_rank"]
    aggregate["summary"] = (f"File retrieval evaluated on {len(labeled)} labeled queries; "
                            f"{len(rows) - len(labeled)} skipped. No agent-success claims.")
    rows.append(aggregate)
    return rows
