"""Evaluate explicit call-edge labels without treating extraction gaps as success."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .core import EdgeKind
from .evaluation_retrieval import _corpus_provenance, _definition_provenance, _relative
from .persistence.store import GraphStore


def evaluate_calls(repo: Path, store: GraphStore, config: dict[str, Any],
                   source_files: list[Path]) -> list[dict[str, Any]]:
    """Score configured positive/negative pairs, not unrestricted graph precision."""
    checks = config.get("call_checks", [])
    if not isinstance(checks, list):
        raise ValueError("call_checks must be a list of tables")
    seen = set()
    for check in checks:
        if not isinstance(check, dict) or any(not isinstance(check.get(key), str) or not check[key].strip()
                                              for key in ("caller", "callee")):
            raise ValueError("each call check requires non-empty caller and callee names")
        if not isinstance(check.get("expected", True), bool):
            raise ValueError("call check expected must be a boolean")
        pair = (check["caller"], check["callee"])
        if pair in seen:
            raise ValueError("duplicate call check pair: " + repr(pair))
        seen.add(pair)
    graph = store.load_graph()
    root = repo.resolve()
    corpus = {_relative(root, str(path.resolve())): path.resolve() for path in source_files}
    edges: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for _, source, target, edge in graph.edges():
        if edge.kind is not EdgeKind.CALLS:
            continue
        caller, callee = graph.node(source), graph.node(target)
        if caller is not None and callee is not None:
            edges.setdefault((caller.qualified_name, callee.qualified_name), []).append({
                "confidence": edge.confidence.value, "properties": edge.properties,
            })
    rows = []
    counts = dict.fromkeys(("true_positive", "false_positive", "true_negative", "false_negative"), 0)
    for check in checks:
        pair = (check["caller"], check["callee"])
        missing = []
        for name in pair:
            nid = graph.find_by_qname(name)
            node = graph.node(nid) if nid is not None else None
            if (node is None or not node.source_uri or node.source_uri == "."
                    or node.properties.get("_stub") or node.properties.get("is_stub")
                    or _relative(root, node.source_uri) not in corpus):
                missing.append(name)
        expected = check.get("expected", True)
        evidence = edges.get(pair, [])
        observed = bool(evidence)
        outcome = ("true_positive" if observed else "false_negative") if expected else (
            "false_positive" if observed else "true_negative")
        if not missing:
            counts[outcome] += 1
        rows.append({"caller": pair[0], "callee": pair[1], "expected": expected,
                     "observed": observed, "status": "unavailable_symbols" if missing else outcome,
                     "passed": None if missing else observed == expected,
                     "unavailable_symbols": missing, "matching_edges": evidence,
                     "note": check.get("note")})
    evaluated = sum(counts.values())
    passed = counts["true_positive"] + counts["true_negative"]
    predicted_positive = counts["true_positive"] + counts["false_positive"]
    labeled_positive = counts["true_positive"] + counts["false_negative"]
    encoded = json.dumps(checks, sort_keys=True, separators=(",", ":")).encode()
    rows.append({"_aggregate": True, "evaluation_kind": "labeled_call_pairs",
                 "metric_scope": "configured pairs only; not whole-graph precision or recall",
                 "check_count": len(checks), "evaluated_check_count": evaluated,
                 "unavailable_check_count": len(checks) - evaluated, **counts,
                 "check_pass_rate": passed / len(checks) if checks else None,
                 "evaluated_accuracy": passed / evaluated if evaluated else None,
                 "labeled_pair_precision": counts["true_positive"] / predicted_positive if predicted_positive else None,
                 "labeled_positive_recall": counts["true_positive"] / labeled_positive if labeled_positive else None,
                 "labels_sha256": hashlib.sha256(encoded).hexdigest(),
                 "configured_commit": config.get("commit"),
                 "indexed_commit": store.get_metadata("indexed_commit"),
        "indexed_extraction_fingerprint": store.get_metadata("extraction_fingerprint"),
                 "evaluation_note": config.get("evaluation_note"),
                 **_corpus_provenance(root, corpus, store),
                 **_definition_provenance(graph, root)})
    return rows
