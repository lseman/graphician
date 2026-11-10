"""Audit bounded statement-query behavior on a fresh repository index."""

import argparse
import hashlib
import inspect
import json
import subprocess
from collections import Counter
from pathlib import Path

from graphician.analysis import python_statement_slice
from graphician.core import NodeKind
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.interfaces.cli.response.statement_slice import handle_statement_slice
from graphician.persistence.store import GraphStore


def audit(root: Path, output: Path, budget: int) -> None:
    root = root.resolve()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    with GraphStore(root / "graphician.db") as store:
        fingerprint = extraction_fingerprint()
        if store.get_metadata("indexed_commit") != commit:
            raise ValueError("indexed revision differs from checkout")
        if store.get_metadata("extraction_fingerprint") != fingerprint:
            raise ValueError("rebuild index with current extractor")
        corpus = {}
        for name, expected in store.get_file_hashes().items():
            path = Path(name)
            path = path if path.is_absolute() else root / path
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError("indexed bytes changed: " + name)
            corpus[path.relative_to(root).as_posix()] = actual
        graph = store.load_graph()
    rows = []
    for _, owner in graph.nodes():
        if (owner.kind not in {NodeKind.FUNCTION, NodeKind.METHOD} or not owner.source_text
                or not owner.source_uri or not owner.source_uri.endswith(".py")):
            continue
        params = {"target": owner.qualified_name, "token_budget": budget}
        strict = handle_statement_slice(graph, params)
        partial = handle_statement_slice(graph, {**params, "allow_partial": True}) if "error" in strict else strict
        records = partial.get("nodes", []) + partial.get("edges", [])
        measured = sum((len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4 for record in records)
        if "error" not in partial:
            assert measured == partial["used_tokens"] <= budget
            ids = {node["id"] for node in partial["nodes"]}
            assert all(edge["source"] in ids and edge["target"] in ids for edge in partial["edges"])
        rows.append({"owner": owner.qualified_name,
                     "source_sha256": hashlib.sha256(owner.source_text.encode()).hexdigest(),
                     "analysis_status": partial.get("analysis_status"), "unsupported": partial.get("unsupported", []),
                     "strict_accepted": "error" not in strict, "partial_accepted": "error" not in partial,
                     "error": partial.get("error"), "total_slice_nodes": partial.get("total_slice_nodes"),
                     "returned_nodes": len(partial.get("nodes", [])), "used_tokens": partial.get("used_tokens"),
                     "criterion_roots": len(partial.get("criterion_node_ids", [])),
                     "criterion_status": partial.get("criterion_status"),
                     "truncated": partial.get("truncated"), "truncation_reasons": partial.get("truncation_reasons", [])})
    report = {
        "purpose": "indexed stored-snippet/query-budget development inventory, not semantic accuracy",
        "scope": "indexed Python function/method snapshots, including tests/vendor; explicit return criterion",
        "source_execution": False, "commit": commit, "extraction_fingerprint": fingerprint,
        "indexed_corpus_sha256": hashlib.sha256(json.dumps(corpus, sort_keys=True).encode()).hexdigest(),
        "indexed_file_hash_count": len(corpus), "token_budget": budget,
        "analyzer_sha256": hashlib.sha256(Path(inspect.getfile(python_statement_slice)).read_bytes()).hexdigest(),
        "response_sha256": hashlib.sha256(Path(inspect.getfile(handle_statement_slice)).read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "owners": len(rows), "statuses": dict(Counter(row["analysis_status"] for row in rows)),
        "strict_accepted": sum(row["strict_accepted"] for row in rows),
        "partial_accepted": sum(row["partial_accepted"] for row in rows),
        "accepted_without_analyzed_returns": sum(row["partial_accepted"] and row["criterion_roots"] == 0 for row in rows),
        "accepted_without_explicit_returns": sum(row["partial_accepted"] and row["criterion_status"] == "no_explicit_returns" for row in rows),
        "accepted_with_unanalyzed_return_sites": sum(row["partial_accepted"] and row["criterion_status"] == "no_analyzed_return_sites" for row in rows),
        "accepted_with_record_truncation": sum(row["partial_accepted"] and row["truncated"] is True for row in rows),
        "rows": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--token-budget", type=int, default=4000)
    args = parser.parse_args()
    if not 0 <= args.token_budget <= 32000:
        parser.error("token-budget must be 0..32000")
    audit(args.repo, args.output, args.token_budget)
