"""Development ablation: weight declaration documentation separately from code.

Uses identical stored graphs and frozen labels for every weight. This does not
change production retrieval or establish held-out/agent-success performance.
"""

import argparse
import ast
import hashlib
import json
import math
import sqlite3
import threading
from pathlib import Path
from unittest.mock import patch

from graphician.analysis.search import content
from graphician.core import NodeId
from graphician.evaluation import _source_files, load_config
from graphician.evaluation_retrieval import evaluate_retrieval
from graphician.persistence.store import GraphStore


def documentation(node):
    comments = node.properties.get("leading_comments", "")
    if not (node.source_uri or "").endswith(".py") or not node.source_text:
        return comments
    try:
        tree = ast.parse(node.source_text)
        owner = tree if node.kind.value == "file" else tree.body[0]
        if not isinstance(owner, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            return comments
        return (ast.get_docstring(owner) or "") + "\n" + comments
    except (SyntaxError, IndexError, ValueError):
        return comments  # A capped source snippet may be syntactically incomplete.


class DocumentationIndex(content._ContentIndex):
    def __init__(self, graph, weight):
        self._lock = threading.Lock()
        self.weight = weight
        self._connection = sqlite3.connect(":memory:", check_same_thread=False)
        self._connection.execute('''CREATE VIRTUAL TABLE code_search USING fts5(
            name, path, body, documentation,
            tokenize = "porter unicode61 separators '_' remove_diacritics 1"
        )''')
        with self._connection:
            self._connection.executemany(
                "INSERT INTO code_search(rowid,name,path,body,documentation) VALUES (?,?,?,?,?)",
                [(nid.value, content._split_words(node.name), content._split_words(node.source_uri or ""),
                  content._split_words((node.source_text or "") + "\n"
                                       + str(node.properties.get("leading_comments", ""))),
                  content._split_words(documentation(node)))
                 for nid, node in graph.nodes()
                 if node.kind in content._CODE_KINDS and node.source_uri and node.source_uri != "."
                 and not node.qualified_name.startswith(("call::", "stub::", "type::"))
                 and not node.properties.get("_stub")],
            )

    def search(self, query, limit):
        terms = list(dict.fromkeys(content._extract_query_identifiers(content._split_words(query))))
        if not terms or limit <= 0:
            return []
        literals = ['"' + term.replace('"', '""') + '"' for term in terms]
        sql = ("SELECT rowid,bm25(code_search,4.0,1.0,1.0,?) AS score FROM code_search "
               "WHERE code_search MATCH ? ORDER BY score,rowid LIMIT ?")
        with self._lock:
            complete = self._connection.execute(sql, (self.weight, " AND ".join(literals), limit)).fetchall()
            partial = (self._connection.execute(sql, (self.weight, " OR ".join(literals), limit)).fetchall()
                       if len(complete) < limit and len(terms) > 1 else [])
        seen, results = set(), []
        for full_match, rows in ((True, complete), (False, partial)):
            for nid, score in rows:
                if nid in seen:
                    continue
                seen.add(nid)
                relevance = max(0.0, -score)
                results.append((NodeId(nid), int(full_match) + relevance / (1 + relevance)))
                if len(results) >= limit:
                    return results
        return results


def experiment(root, database, config, weights):
    rows = {}
    files = _source_files(root)
    with GraphStore(database) as store:
        rows["baseline"] = evaluate_retrieval(root, store, config, files)
        baseline = rows["baseline"][-1]
        if baseline["corpus_matches_indexed_hashes"] is not True:
            raise ValueError("Refresh the index before this ablation: source hashes must match")
        for weight in weights:
            if not math.isfinite(weight) or weight <= 0:
                raise ValueError("Documentation weights must be finite and positive")
            with patch.object(content, "_ContentIndex", lambda graph, weight=weight: DocumentationIndex(graph, weight)):
                rows[str(weight)] = evaluate_retrieval(root, store, config, files)
            aggregate = rows[str(weight)][-1]
            assert aggregate["definitions_sha256"] == baseline["definitions_sha256"]
            assert aggregate["corpus_sha256"] == baseline["corpus_sha256"]
    labels = json.dumps(config["search_queries"], sort_keys=True, separators=(",", ":")).encode()
    return {"labels_sha256": hashlib.sha256(labels).hexdigest(),
            "documentation_source": "AST docstrings from stored snippets plus leading comments; incomplete Python snippets omit docstrings",
            "scope": "Development ablation on unchanged graph and labels; production search unchanged",
            "config": config["name"], "variants": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--repo-path", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--weights", type=float, nargs="+", default=[1.0, 2.0, 4.0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = experiment(args.repo_path.resolve(), args.db, load_config(Path("evaluate/configs"), args.config), args.weights)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for variant, rows in result["variants"].items():
        aggregate = rows[-1]
        print(variant, aggregate["mean_graph_reciprocal_rank"], aggregate["mean_symbol_reciprocal_rank"])
