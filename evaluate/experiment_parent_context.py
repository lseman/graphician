"""Development ablation: add enclosing-class documentation to method retrieval."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from unittest.mock import patch

import experiment_documentation_ranking as documentation_ranking

from graphician.analysis.search import content
from graphician.core import NodeKind
from graphician.evaluation import _source_files, load_config
from graphician.evaluation_retrieval import evaluate_retrieval
from graphician.persistence.store import GraphStore


def experiment(root, database, config, weights):
    files = _source_files(root)
    variants = {}
    with GraphStore(database) as store:
        variants["baseline"] = evaluate_retrieval(root, store, config, files)
        baseline = variants["baseline"][-1]
        if baseline["corpus_matches_indexed_hashes"] is not True:
            raise ValueError("Refresh the index: corpus hashes must match before this ablation")

        original_documentation = documentation_ranking.documentation
        # Keep the original parser outside the patched global function.
        def build_index(graph, weight):
            def parent_documentation(node):
                parent_id = graph.find_by_qname(node.qualified_name.rsplit("::", 1)[0])
                parent = graph.node(parent_id) if parent_id is not None else None
                if (node.kind is not NodeKind.METHOD or parent is None
                        or parent.kind not in {NodeKind.CLASS, NodeKind.TRAIT}):
                    return ""
                return original_documentation(parent)
            with patch.object(documentation_ranking, "documentation", parent_documentation):
                return documentation_ranking.DocumentationIndex(graph, weight)

        for weight in weights:
            if not math.isfinite(weight) or weight <= 0:
                raise ValueError("Weights must be finite and positive")
            with patch.object(content, "_ContentIndex", lambda graph, w=weight: build_index(graph, w)):
                variants[str(weight)] = evaluate_retrieval(root, store, config, files)
            aggregate = variants[str(weight)][-1]
            assert aggregate["corpus_sha256"] == baseline["corpus_sha256"]
            assert aggregate["definitions_sha256"] == baseline["definitions_sha256"]
    labels = json.dumps(config["search_queries"], sort_keys=True, separators=(",", ":")).encode()
    return {"config": config["name"], "labels_sha256": hashlib.sha256(labels).hexdigest(),
            "scope": "Development ablation; method-only parent-class documentation field, original code fields unchanged. No production ranking change or held-out claim.",
            "variants": variants}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--repo-path", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--weights", nargs="+", type=float, default=[0.25, 1.0, 2.0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = experiment(args.repo_path.resolve(), args.db,
                        load_config(Path("evaluate/configs"), args.config), args.weights)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
