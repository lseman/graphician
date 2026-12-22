"""LSH index for MinHash signatures."""

from __future__ import annotations

from ..._extract import dedup_candidate_pairs as _native_candidate_pairs
from ...core.id import NodeId
from ...core.node import Node
from .types import DedupOptions


def lsh_candidate_pairs(
    nodes: list[Node],
    node_ids: list[NodeId],
    options: DedupOptions,
) -> list[tuple[NodeId, NodeId, float]]:
    """Run MinHash/LSH to find candidate pairs.

    Returns list of (node_id_a, node_id_b, jaccard_estimate) for pairs
    sharing at least one LSH band with Jaccard >= threshold.
    """
    native_pairs = _native_candidate_pairs(
        [(node_id.value, node.name) for node, node_id in zip(nodes, node_ids, strict=True)],
        options.shingle_size,
        options.num_permutations,
        options.num_bands,
        options.row_length,
        options.jaccard_threshold,
    )
    return [(NodeId(left), NodeId(right), score) for left, right, score in native_pairs]
