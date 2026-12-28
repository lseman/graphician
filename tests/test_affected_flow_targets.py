from unittest.mock import Mock

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.interfaces.cli.response import temporal
from graphician.interfaces.cli.response.flows import handle_affected_flows


def test_explicit_flow_targets_match_members_once_without_git(monkeypatch):
    graph = Graph()
    a, b, c = [graph.add_node(Node.new(NodeKind.FUNCTION, f"app::{name}")) for name in "abc"]
    for entry, member, name in ((a, b, "first"), (b, c, "second")):
        flow = graph.add_node(Node.new(NodeKind.FLOW, name))
        graph.add_edge(entry, flow, Edge.extracted(EdgeKind.ENTRY_OF))
        graph.add_edge(member, flow, Edge.extracted(EdgeKind.MEMBER_OF))
    git = Mock(return_value={})
    monkeypatch.setattr(temporal, "analysis_for_params", git)

    def lookup(targets):
        result = handle_affected_flows(graph, "", {"targets": targets})
        return [row["qualified_name"] for row in result["hits"]]

    assert lookup("app::a") == ["first"]
    assert lookup(["app::a", "app::b", "app::b"]) == ["first", "second"]
    assert lookup("missing") == lookup([]) == []
    git.assert_not_called()
    handle_affected_flows(graph, "", {})
    git.assert_called_once()
