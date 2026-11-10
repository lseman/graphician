"""Bounded, graph-based subdivision of oversized communities."""

from __future__ import annotations

import math
from collections import defaultdict, deque
from copy import deepcopy
from typing import Any

from ...core.graph import Graph
from ...core.id import NodeId
from .core import CommunityOptions
from .leiden import leiden_with_options

_MAX_SPLIT_DEPTH = 4


def split_oversized(
    graph: Graph,
    threshold_pct: float = 0.05,
    min_size: int = 3,
) -> dict[str, Any]:
    """Refine oversized Leiden groups at increasing resolution.

    threshold_pct is a fraction of all nodes. min_size constrains newly split
    groups, not existing isolates. Groups without a valid subdivision remain
    intact, even when they exceed the requested size. Original node IDs are
    preserved across temporary, renumbered subgraphs.
    """
    if not math.isfinite(threshold_pct) or not 0 < threshold_pct <= 1:
        raise ValueError("threshold_pct must be finite and in (0, 1]")
    if min_size < 1:
        raise ValueError("min_size must be positive")
    initial = leiden_with_options(graph, CommunityOptions(max_passes=10, max_levels=5))
    groups: dict[int, list[NodeId]] = defaultdict(list)
    for nid, cid in initial.items():
        groups[cid].append(nid)
    original_count = len(groups)
    threshold = max(math.ceil(graph.node_count() * threshold_pct), min_size)
    next_id = max(groups, default=-1) + 1
    pending = deque((cid, members, 0) for cid, members in sorted(groups.items()))
    splits: list[dict[str, Any]] = []
    unsplit: list[dict[str, Any]] = []
    while pending:
        cid, members, depth = pending.popleft()
        if len(members) <= threshold:
            continue
        reason = ""
        if depth >= _MAX_SPLIT_DEPTH:
            reason = "depth_limit"
        elif len(members) < 2 * min_size:
            reason = "min_size"
        if reason:
            unsplit.append({"community": cid, "size": len(members), "reason": reason})
            continue
        subgraph, originals = _subgraph_with_mapping(graph, members)
        labels = leiden_with_options(subgraph, CommunityOptions(
            resolution=2.0 ** (depth + 1), max_passes=10, max_levels=5,
        ))
        children: dict[int, list[NodeId]] = defaultdict(list)
        for local, label in labels.items():
            children[label].append(originals[local])
        if len(children) < 2 or any(len(child) < min_size for child in children.values()):
            unsplit.append({"community": cid, "size": len(members),
                            "reason": "no_valid_subdivision"})
            continue
        del groups[cid]
        child_ids = []
        for _, child in sorted(children.items()):
            child_ids.append(next_id)
            groups[next_id] = child
            pending.append((next_id, child, depth + 1))
            next_id += 1
        splits.append({"original_community": cid, "original_size": len(members),
                       "sub_communities": len(child_ids), "children": child_ids})

    names = {nid: node.qualified_name for nid, node in graph.nodes()}
    return {
        "operation": "split_oversized",
        "algorithm": "leiden",
        "threshold": threshold,
        "original_count": original_count,
        "split_count": len(splits),
        "final_count": len(groups),
        "splits": splits,
        "unsplit_communities": unsplit,
        "communities": [
            {"id": cid, "size": len(members),
             "node_ids": [nid.value for nid in sorted(members, key=lambda nid: nid.value)],
             "nodes": [names[nid]
                       for nid in sorted(members, key=lambda nid: nid.value)]}
            for cid, members in sorted(groups.items())
        ],
    }


def _subgraph_with_mapping(
    graph: Graph, member_ids: list[NodeId],
) -> tuple[Graph, dict[NodeId, NodeId]]:
    """Return an independent induced graph and local-to-original ID map."""
    local_ids: dict[NodeId, NodeId] = {}
    subgraph = Graph()
    for nid in sorted(member_ids, key=lambda nid: nid.value):
        node = graph.node(nid)
        if node is not None:
            local_ids[nid] = subgraph.add_node(deepcopy(node))
    for nid, local in local_ids.items():
        for dst, edge in graph.out_neighbors(nid):
            if dst in local_ids:
                subgraph.add_edge(local, local_ids[dst], deepcopy(edge))
    return subgraph, {local: original for original, local in local_ids.items()}


def _build_subgraph(graph: Graph, member_ids: list[NodeId]) -> Graph:
    """Build an independent induced subgraph (IDs may be renumbered)."""
    return _subgraph_with_mapping(graph, member_ids)[0]
