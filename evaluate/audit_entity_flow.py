"""Inventory Python entity-flow diagnostics on a fresh, pinned repository index."""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from graphician.core import EdgeKind, NodeKind
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.persistence.store import GraphStore


def audit(root: Path, output: Path) -> None:
    root = root.resolve()
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    database = root / "graphician.db"
    if not database.is_file():
        raise FileNotFoundError(database)
    with GraphStore(database) as store:
        if store.get_metadata("indexed_commit") != commit:
            raise ValueError("index revision differs from checkout")
        fingerprint = extraction_fingerprint()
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
        limits: Counter[str] = Counter()
        rows = []
        for _, node in graph.nodes():
            if (node.kind not in {NodeKind.FUNCTION, NodeKind.METHOD} or not node.source_text
                    or not node.source_uri or not node.source_uri.endswith(".py")):
                continue
            diagnostic = node.properties.get("data_flow_analysis")
            available = isinstance(diagnostic, dict)
            if available:
                expected = hashlib.sha256(node.source_text.encode()).hexdigest()
                if diagnostic["source_sha256"] != expected:
                    raise ValueError("owner source differs from analyzed snippet: " + node.qualified_name)
                limits.update(set(diagnostic["construct_limits"]))
            rows.append({"owner": node.qualified_name, "source_uri": node.source_uri,
                         "diagnostics_available": available,
                         "parse_has_errors": diagnostic["parse_has_errors"] if available else None,
                         "construct_limits": diagnostic["construct_limits"] if available else None})
        python_owners = {row["owner"] for row in rows}
        flow_count = evidence_count = 0
        for _, source, target, edge in graph.edges():
            if edge.kind is not EdgeKind.DATA_FLOW:
                continue
            endpoints = [graph.node(source), graph.node(target)]
            if not any(node is not None and node.properties.get("function_id") in python_owners
                       for node in endpoints):
                continue
            flow_count += 1
            if isinstance(edge.properties.get("flow_evidence"), dict):
                evidence_count += 1
    result = {
        "commit": commit, "extraction_fingerprint": fingerprint,
        "indexed_corpus_sha256": hashlib.sha256(json.dumps(corpus, sort_keys=True).encode()).hexdigest(),
        "indexed_file_hash_count": len(corpus), "owner_count": len(rows),
        "owners_with_diagnostics": sum(row["diagnostics_available"] for row in rows),
        "owners_with_parser_recovery": sum(row["parse_has_errors"] is True for row in rows),
        "owners_with_reported_construct_limits": sum(bool(row["construct_limits"]) for row in rows),
        "owner_counts_by_limit": dict(limits.most_common()),
        "python_entity_flow_edges": flow_count, "flow_edges_with_source_evidence": evidence_count,
        "note": "Indexed snippet inventory, including tests/vendor code. Availability is not semantic accuracy; recovery is not a compiler verdict. Corpus scope is stored file hashes.",
        "owners": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "owners"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.repo, args.output)
