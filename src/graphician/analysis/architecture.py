"""A revision-cached code projection for architectural analysis."""

from __future__ import annotations

from copy import deepcopy

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind

_CODE_KINDS = frozenset({
    NodeKind.FILE, NodeKind.MODULE, NodeKind.CLASS, NodeKind.FUNCTION,
    NodeKind.METHOD, NodeKind.TRAIT, NodeKind.IMPL, NodeKind.TYPE,
})
_STRUCTURAL_KINDS = frozenset({
    EdgeKind.DEFINES, EdgeKind.MEMBER_OF, EdgeKind.CALLS, EdgeKind.IMPORTS,
    EdgeKind.INHERITS, EdgeKind.IMPLEMENTS, EdgeKind.DEPENDS_ON,
})


def architecture_graph(graph: Graph) -> Graph:
    """Return source-backed code and structural dependencies, cached by revision.

    Variables, execution flows, prose, external stubs, and unresolved placeholders
    remain in the original graph. The projection owns its nodes/edges so analysis
    cannot mutate the underlying extraction. Callers must treat it as read-only.
    """
    cached = getattr(graph, "_architecture_projection", None)
    if cached is not None and cached[0] == graph._native_revision:
        return cached[1]
    projected = Graph()
    ids: dict[NodeId, NodeId] = {}
    for nid, node in graph.nodes():
        if (node.kind in _CODE_KINDS and node.source_uri and node.source_uri != "."
                and not node.qualified_name.startswith(("call::", "stub::", "type::"))
                and not node.properties.get("_stub")):
            ids[nid] = projected.add_node(deepcopy(node))
    for _, src, dst, edge in graph.edges():
        if src in ids and dst in ids and edge.kind in _STRUCTURAL_KINDS:
            projected.add_edge(ids[src], ids[dst], deepcopy(edge))
    graph.__dict__["_architecture_projection"] = (graph._native_revision, projected)
    return projected
