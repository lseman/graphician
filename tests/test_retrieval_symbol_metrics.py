"""Symbol evaluation must remain distinct from file-only labels."""

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.evaluation_retrieval import evaluate_retrieval
from graphician.persistence.store import GraphStore


@pytest.mark.parametrize("include_symbol", [False, True])
def test_symbol_mrr_uses_only_valid_symbol_labeled_queries(tmp_path, include_symbol):
    queries = [{"query": "persist", "relevant_files": ["save.py"]},
               {"query": "missing", "relevant_symbols": ["missing"]}]
    if include_symbol:
        queries.append({"query": "persist", "relevant_symbols": ["file::save.py::persist"]})
    source = "def persist():\n    return 'database save'\n"
    (tmp_path / "save.py").write_text(source)
    graph = Graph()
    graph.add_node(Node.new(NodeKind.FUNCTION, "file::save.py::persist")
                   .with_source("save.py", 1, 2).with_source_text(source))
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        aggregate = evaluate_retrieval(tmp_path, store, {"search_queries": queries},
                                       list(tmp_path.glob("*.py")))[-1]
    assert aggregate["symbol_evaluated_query_count"] == int(include_symbol)
    assert aggregate["mean_symbol_reciprocal_rank"] == (1.0 if include_symbol else None)
    assert aggregate["skipped_query_count"] == 1
