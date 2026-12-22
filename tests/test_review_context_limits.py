"""Independent controls and usable relationships in budgeted contexts."""
import json

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import _dispatch, _minimal_context


def records_cost(records):
    return sum((len(json.dumps(record).encode()) + 3) // 4 for record in records)


def sample():
    graph = Graph()
    root = graph.add_node(Node.new(NodeKind.FUNCTION, 'file::app.py::root'))
    placeholder = graph.add_node(Node.new(NodeKind.FUNCTION, 'call::append'))
    leaf = graph.add_node(Node.new(NodeKind.FUNCTION, 'file::app.py::leaf'))
    tail = graph.add_node(Node.new(NodeKind.FUNCTION, 'file::app.py::tail'))
    graph.add_edge(root, placeholder, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(root, leaf, Edge.extracted(EdgeKind.CALLS))
    graph.add_edge(leaf, tail, Edge.extracted(EdgeKind.CALLS))
    return graph


@pytest.mark.parametrize('budget', [0, 100, 300, 600, 1800])
def test_context_reserves_connecting_edges_and_prioritizes_resolved_symbols(budget):
    result = _minimal_context(sample(), {'target': 'file::app.py::root', 'token_budget': budget, 'limit': 2})
    assert records_cost(result['nodes'] + result['edges']) == result['used_tokens'] <= budget
    if budget >= 300:
        assert {n['name'] for n in result['nodes']} == {'root', 'leaf'}
        assert result['edges'] == [{'source': 'file::app.py::root', 'target': 'file::app.py::leaf', 'kind': 'calls'}]


def test_traversal_depth_limit_and_budget_are_independent():
    graph = sample()
    def traverse(**params):
        return _dispatch('traverse', graph, {'target': 'file::app.py::root', **params}, 'standard', '')
    zero = traverse(max_depth=0, limit=4, token_budget=1000)
    assert len(zero['nodes']) == 1
    one = traverse(max_depth=1, limit=4, token_budget=1000)
    assert {n['depth'] for n in one['nodes']} == {0, 1}
    limited = traverse(max_depth=2, limit=1, token_budget=1000)
    assert len(limited['nodes']) == 1
    empty = traverse(max_depth=2, limit=4, token_budget=0)
    assert empty['nodes'] == []
    for result in (zero, one, limited, empty):
        assert records_cost(result['nodes']) == result['used_tokens'] <= result['token_budget']


@pytest.mark.parametrize('params', [{'max_depth': -1}, {'max_depth': True}, {'limit': 0},
                                    {'token_budget': '100'}, {'direction': 'bad'}])
def test_bad_traversal_controls_return_errors(params):
    result = _dispatch('traverse', sample(), {'target': 'file::app.py::root', **params}, 'standard', '')
    assert 'error' in result


def test_seed_source_does_not_starve_its_connecting_edge():
    graph = sample()
    graph.node(graph.find_by_qname('file::app.py::root')).source_text = 'x' * 20000
    result = _minimal_context(graph, {'target': 'file::app.py::root', 'token_budget': 600,
                                      'include_source': True, 'source_char_limit': 10000})
    assert result['edges']
    assert records_cost(result['nodes'] + result['edges']) == result['used_tokens'] <= 600
