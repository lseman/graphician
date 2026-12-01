"""Execution flows computed when queried.

Builds do not store flows: on a large repository their membership edges
outnumbered every other edge combined. ``flow_index`` traces them from the call
graph on first use and caches the result on the graph until it changes. Flows
already materialised in a graph (older databases, or an explicit
``compute_flows``) are read as stored.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

from ...core.edge import EdgeKind
from ...core.gc_pause import gc_paused
from ...core.graph import Graph
from ...core.id import NodeId
from ...core.node import NodeKind
from .entry_points import detect_entry_points
from .trace import _compute_criticality, _is_test_node, trace_flow
from .types import FlowOptions


@dataclass(frozen=True)
class Flow:
    """One execution flow: the functions reached from an entry point."""

    qualified_name: str
    entry: NodeId | None
    members: tuple[NodeId, ...]  # includes the entry point
    properties: dict[str, Any] = field(default_factory=dict)

    @property
    def criticality(self) -> float:
        value = self.properties.get("criticality")
        return value if isinstance(value, (int, float)) else 0.0


@dataclass
class FlowIndex:
    """All flows of a graph, with a lookup by member."""

    flows: list[Flow]

    @cached_property
    def by_node(self) -> dict[int, list[Flow]]:
        found: dict[int, list[Flow]] = defaultdict(list)
        for flow in self.flows:
            for member in flow.members:
                found[member.value].append(flow)
        return dict(found)

    def through(self, node: NodeId) -> list[Flow]:
        """Return the flows that include ``node``, in index order."""
        return self.by_node.get(node.value, [])


def trace_flows(graph: Graph, options: FlowOptions | None = None) -> list[Flow]:
    """Detect entry points and trace their flows without modifying ``graph``."""
    opts = options or FlowOptions()
    entries = detect_entry_points(graph)
    native_members = None
    if graph.node_count() >= 1_000 and len(entries) >= 32:
        try:
            from ...analysis.native import native_graph

            snapshot = native_graph(graph)
            if snapshot is not None:
                placeholders = [
                    node_id.value
                    for node_id, node in graph.nodes()
                    if node.qualified_name.startswith("call::")
                ]
                traced = snapshot.trace_flows(
                    [entry.value for entry in entries],
                    placeholders,
                    opts.max_depth,
                    opts.max_nodes_per_flow,
                )
                native_members = [
                    [(NodeId(node_id), depth) for node_id, depth in members]
                    for members in traced
                ]
        except (AttributeError, ImportError, RuntimeError, TypeError, ValueError):
            native_members = None

    flows: list[Flow] = []
    calls_fanin = graph.in_degree_by_kind(EdgeKind.CALLS)
    for entry_index, entry in enumerate(entries):
        entry_node = graph.node(entry)
        if entry_node is None:
            continue
        is_test_entry = _is_test_node(entry_node)
        members = (
            native_members[entry_index]
            if native_members is not None
            else trace_flow(graph, entry, opts)
        )
        if len(members) < opts.min_flow_size:
            continue
        depth_reached = max((depth for _, depth in members), default=0)
        criticality = _compute_criticality(
            graph, members, entry_node.name, is_test_entry, calls_fanin
        )
        reached = [member for member, _ in members]
        if entry not in reached:
            reached.insert(0, entry)
        flows.append(Flow(
            qualified_name=f"flow::{entry_node.qualified_name}",
            entry=entry,
            members=tuple(reached),
            properties={
                "entry_qualified_name": entry_node.qualified_name,
                "entry_name": entry_node.name,
                "depth": depth_reached,
                "node_count": len(members),
                "criticality": round(criticality, 4),
                "is_test_flow": is_test_entry,
            },
        ))
    return flows


def _stored_flows(graph: Graph) -> list[Flow]:
    flows = []
    for node_id, node in graph.nodes():
        if node.kind != NodeKind.FLOW:
            continue
        members: dict[NodeId, None] = {}
        entry = None
        for member, edge in graph.in_neighbors(node_id):
            if edge.kind == EdgeKind.ENTRY_OF:
                entry = member
                members[member] = None
            elif edge.kind == EdgeKind.MEMBER_OF:
                members[member] = None
        flows.append(Flow(node.qualified_name, entry, tuple(members), node.properties))
    return flows


@gc_paused()
def flow_index(graph: Graph) -> FlowIndex:
    """Return the graph's flows, tracing them on first use."""
    cached = graph.__dict__.get("_flow_index")
    if cached is None:
        cached = FlowIndex(_stored_flows(graph) or trace_flows(graph))
        graph.__dict__["_flow_index"] = cached
    return cached
