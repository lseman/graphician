"""Bridge and surprise scoring for structural analysis.

Provides bridge node scoring (community touchpoints + degree + betweenness)
and surprise edge scoring (cross-community edges with composite weighting).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from ..core.edge import Confidence
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind


@dataclass
class BridgeScore:
    """Bridge node scoring result."""
    node: NodeId
    score: float
    communities_touched: int
    degree: int
    approx_betweenness: float
    articulation: bool = False


def bridge_scores(
    graph: Graph,
    communities: dict[NodeId, int],
    limit: int = 20,
) -> list[BridgeScore]:
    """Bridge node scoring.

    Combines community touchpoints, degree, approximate betweenness, and
    articulation-point bonus into a single score per node.
    """
    from .graph_algorithms import _articulation_points
    from .graph_algorithms import approx_betweenness

    articulation_set: set[NodeId] = {
        NodeId(node_id) for node_id in _articulation_points(graph)
    }
    between = approx_betweenness(graph, max_sources=64)

    touched_by_node: dict[NodeId, set[int]] = defaultdict(set)
    degree_by_node: dict[NodeId, int] = defaultdict(int)
    for _, source, target, _edge in graph.edges():
        degree_by_node[source] += 1
        degree_by_node[target] += 1
        if target in communities:
            touched_by_node[source].add(communities[target])
        if source in communities:
            touched_by_node[target].add(communities[source])

    rows: list[BridgeScore] = []
    for nid, _ in graph.nodes():
        touched = touched_by_node.get(nid, set())
        degree = degree_by_node.get(nid, 0)
        approx_bw_val = between.get(nid, 0.0)
        is_art = nid in articulation_set

        score = (
            len(touched) * 3.0
            + degree
            + approx_bw_val ** 0.5
            + (12.0 if is_art else 0.0)
        )

        if score > 0.0:
            rows.append(BridgeScore(
                node=nid,
                score=float(score),
                communities_touched=len(touched),
                degree=degree,
                approx_betweenness=approx_bw_val,
                articulation=is_art,
            ))

    rows.sort(key=lambda r: r.score, reverse=True)
    return rows[:limit]


def compute_surprise_scoring(
    graph: Graph,
    communities: dict[int, set[int]] | None = None,
    top: int = 50,
) -> dict[str, Any]:
    """Unexpected cross-community / cross-language edges with composite scoring.

    Each surprise edge is scored on 5 weighted dimensions:
      1. Confidence — inferred/ambiguous edges are more notable (0.25)
      2. Cross filetype — code↔doc↔pdf edges signal cross-modal coupling (0.20)
      3. Cross repo — edges spanning different repos (0.15)
      4. Cross community — default surprise signal (0.20)
      5. Peripheral→hub — low-degree node reaching a high-degree hub
         signals unusual dependency (0.20)
    """
    if communities is None:
        from .communities.louvain import detect_communities
        comm_result = detect_communities(graph)
        communities = {}
        for comm in comm_result.get("communities", []):
            for node_info in comm.get("nodes", []):
                qn = node_info.get("qualified_name", "")
                nid = graph.find_by_qname(qn)
                if nid:
                    communities.setdefault(comm["id"], set()).add(nid.value)

    # Pre-compute node degrees for peripheral→hub scoring
    node_degrees: dict[int, int] = {}
    for nid, _ in graph.nodes():
        node_degrees[nid.value] = sum(1 for _ in graph.out_neighbors(nid)) + sum(1 for _ in graph.in_neighbors(nid))

    confidence_w = 0.25
    filetype_w = 0.20
    cross_repo_w = 0.15
    community_w = 0.20
    peripheral_hub_w = 0.20

    surprises: list[dict[str, Any]] = []

    for _, src, dst, edge in graph.edges():
        src_comm = _find_community(src.value, communities)
        dst_comm = _find_community(dst.value, communities)
        src_node = graph.node(src)
        dst_node = graph.node(dst)
        if not src_node or not dst_node:
            continue

        # Only cross-community edges qualify as surprising
        if not (src_comm != dst_comm and src_comm >= 0 and dst_comm >= 0):
            continue

        score = 0.0
        factors: dict[str, float] = {}

        # 1. Confidence weight — INFERRED/AMBIGUOUS edges are more notable
        if edge.confidence == Confidence.INFERRED:
            factors["confidence"] = 0.7
        elif edge.confidence == Confidence.AMBIGUOUS:
            factors["confidence"] = 1.0
        else:
            factors["confidence"] = 0.0

        # 2. Cross filetype — code↔doc↔pdf edges
        code_kinds = {NodeKind.CLASS, NodeKind.FUNCTION, NodeKind.METHOD,
                      NodeKind.TRAIT, NodeKind.IMPL, NodeKind.TYPE, NodeKind.VARIABLE}
        doc_kinds = {NodeKind.DOCUMENT, NodeKind.SECTION, NodeKind.CONCEPT}
        src_code = src_node.kind in code_kinds
        dst_code = dst_node.kind in code_kinds
        src_doc = src_node.kind in doc_kinds
        dst_doc = dst_node.kind in doc_kinds
        factors["cross_filetype"] = 1.0 if (src_code != dst_code) or (src_doc != dst_doc) else 0.0

        # 3. Cross repo — based on source_uri prefix
        src_repo = src_node.source_uri.split("/")[0] if src_node.source_uri else ""
        dst_repo = dst_node.source_uri.split("/")[0] if dst_node.source_uri else ""
        factors["cross_repo"] = 1.0 if src_repo and dst_repo and src_repo != dst_repo else 0.0

        # 4. Cross community — distance between communities
        factors["cross_community"] = 1.0

        # 5. Peripheral→hub — low-degree node reaching high-degree hub
        src_deg = node_degrees.get(src.value, 0)
        dst_deg = node_degrees.get(dst.value, 0)
        max_deg = max(src_deg, dst_deg, 1)
        if src_deg < dst_deg * 0.25:
            factors["peripheral_to_hub"] = 1.0 - (src_deg / max_deg)
        elif dst_deg < src_deg * 0.25:
            factors["peripheral_to_hub"] = 1.0 - (dst_deg / max_deg)
        else:
            factors["peripheral_to_hub"] = 0.0

        score = (confidence_w * factors["confidence"]
                 + filetype_w * factors["cross_filetype"]
                 + cross_repo_w * factors["cross_repo"]
                 + community_w * factors["cross_community"]
                 + peripheral_hub_w * factors["peripheral_to_hub"])

        surprises.append({
            "source": src_node.qualified_name,
            "source_kind": src_node.kind.value,
            "target": dst_node.qualified_name,
            "target_kind": dst_node.kind.value,
            "edge_kind": edge.kind.value,
            "confidence": edge.confidence,
            "from_community": src_comm,
            "to_community": dst_comm,
            "surprise_score": round(score, 3),
            "factors": factors,
        })

    surprises.sort(key=lambda s: s["surprise_score"], reverse=True)
    return {"surprises": surprises[:top], "total": len(surprises)}


def _find_community(node_id: int, communities: dict[int, set[int]]) -> int:
    """Find which community a node belongs to."""
    for cid, nodes in communities.items():
        if node_id in nodes:
            return cid
    return -1
