import pytest

from graphician.analysis.search.search import ranked_search
from graphician.analysis.search.trigram_index import task_candidate_scores
from graphician.core import Graph, Node, NodeKind


@pytest.mark.parametrize("rank", [ranked_search, task_candidate_scores])
def test_ranked_candidates_respect_nonpositive_limits(rank):
    graph = Graph()
    for i in range(3):
        graph.add_node(Node.new(NodeKind.FUNCTION, f"example{i}"))
    assert len(rank(graph, "example", 1)) == 1
    assert rank(graph, "example", 0) == []
    assert rank(graph, "example", -1) == []
