"""Knowledge gaps — structural weaknesses in the codebase graph."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ...core.edge import EdgeKind
from ...core.graph import Graph
from ...core.node import Node, NodeKind
from .core import CommunityOptions
from .leiden import leiden_with_options


def knowledge_gaps(graph: Graph) -> dict[str, Any]:
    """Knowledge gaps — structural weaknesses in the codebase graph.

    Identifies:
    - isolated_nodes: nodes with degree <= 1 (excluding File nodes)
    - thin_communities: communities with fewer than 3 members
    - untested_hotspots: high-degree (>= 5) nodes with no TestedBy edge
    - single_file_communities: communities of size >= 3 all in one file
    """
    # Build node lookup: index -> Node
    node_by_idx: dict[int, Node] = {}
    for nid, node in graph.nodes():
        node_by_idx[nid.value] = node

    # Compute degrees and tested nodes
    degree: dict[int, int] = defaultdict(int)
    tested_nodes: set[int] = set()
    for _, src, dst, edge in graph.edges():
        degree[src.value] += 1
        degree[dst.value] += 1
        if edge.kind == EdgeKind.TESTED_BY:
            tested_nodes.add(src.value)

    # Isolated nodes: degree <= 1, excluding File nodes
    isolated: list[dict[str, Any]] = []
    for idx, node in node_by_idx.items():
        if node.kind == NodeKind.FILE:
            continue
        d = degree.get(idx, 0)
        if d <= 1:
            isolated.append({
                "qualified_name": node.qualified_name,
                "name": node.name,
                "kind": node.kind.value,
                "file": node.source_uri,
                "degree": d,
            })

    comm_sizes: dict[int, int] = defaultdict(int)
    comm_files: dict[int, set[str]] = defaultdict(set)
    for nid, cid in leiden_with_options(graph, CommunityOptions()).items():
        comm_sizes[cid] += 1
        node = node_by_idx[nid.value]
        if node.source_uri:
            comm_files[cid].add(node.source_uri)

    # Thin communities: size < 3
    thin: list[dict[str, Any]] = [
        {"community_id": cid, "size": size}
        for cid, size in comm_sizes.items()
        if size < 3
    ]

    # Untested hotspots: degree >= 5, not tested, not File
    untested: list[dict[str, Any]] = []
    for idx, node in node_by_idx.items():
        if node.properties.get("is_test"):
            continue
        d = degree.get(idx, 0)
        if d >= 5 and idx not in tested_nodes:
            untested.append({
                "qualified_name": node.qualified_name,
                "name": node.name,
                "kind": node.kind.value,
                "file": node.source_uri,
                "degree": d,
            })

    # Single-file communities: size >= 3, all in one file
    single_file: list[dict[str, Any]] = []
    for cid, size in comm_sizes.items():
        files = comm_files.get(cid)
        if size >= 3 and files and len(files) == 1:
            single_file.append({
                "community_id": cid,
                "size": size,
                "file": next(iter(files)),
            })

    total_gaps = len(isolated) + len(thin) + len(untested) + len(single_file)

    return {
        "operation": "knowledge_gaps",
        "total_gaps": total_gaps,
        "isolated_nodes": isolated,
        "thin_communities": thin,
        "untested_hotspots": untested,
        "single_file_communities": single_file,
    }
