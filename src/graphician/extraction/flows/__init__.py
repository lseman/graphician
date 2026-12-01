"""Execution flow detection."""

from __future__ import annotations

from ...core.edge import Edge, EdgeKind
from ...core.node import Node, NodeKind
from .entry_points import detect_entry_points
from .index import Flow, FlowIndex, flow_index, trace_flows
from .trace import trace_flow
from .types import FlowOptions

__all__ = [
    "Flow",
    "FlowIndex",
    "FlowOptions",
    "affected_flows",
    "all_flows",
    "compute_flows",
    "detect_entry_points",
    "flow_index",
    "flows_through",
    "trace_flow",
    "trace_flows",
]


def compute_flows(graph, options=None):
    """Trace flows and materialise them into the graph.

    Builds do not call this; queries use ``flow_index``. Returns the number of
    flows produced.
    """
    produced = 0
    for flow in trace_flows(graph, options):
        flow_node = Node.new(NodeKind.FLOW, flow.qualified_name)
        for key, value in flow.properties.items():
            flow_node = flow_node.with_property(key, value)
        flow_id = graph.add_node(flow_node)

        existing = {
            (source, edge.kind)
            for source, edge in graph.in_neighbors(flow_id)
            if edge.kind in (EdgeKind.MEMBER_OF, EdgeKind.ENTRY_OF)
        }
        if (flow.entry, EdgeKind.ENTRY_OF) not in existing:
            graph.add_edge(flow.entry, flow_id, Edge.extracted(EdgeKind.ENTRY_OF))
        for member in flow.members:
            if member != flow.entry and (member, EdgeKind.MEMBER_OF) not in existing:
                graph.add_edge(member, flow_id, Edge.extracted(EdgeKind.MEMBER_OF))
        produced += 1
    return produced


def all_flows(graph) -> list:
    """Return all Flow nodes in the graph."""
    return [nid for nid, node in graph.nodes() if node.kind == NodeKind.FLOW]


def flows_through(graph, node):
    """Return all flows that pass through a given node."""
    result = []
    for nid, flow_node in graph.nodes():
        if flow_node.kind != NodeKind.FLOW:
            continue
        for member, _ in graph.in_neighbors(nid):
            if member == node:
                result.append(nid)
                break
    return result


def affected_flows(graph, changed):
    """Return all flows affected by a list of changed node IDs."""
    changed_set = set(changed)
    result = []
    for nid, flow_node in graph.nodes():
        if flow_node.kind != NodeKind.FLOW:
            continue
        for member, _ in graph.in_neighbors(nid):
            if member in changed_set:
                result.append(nid)
                break
    return result
