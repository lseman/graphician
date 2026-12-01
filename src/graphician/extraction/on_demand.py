"""Data flow computed for one function when it is queried.

Builds do not store data-flow variables or edges: they were most of the nodes
in a graph and are only meaningful within the function that owns them. Data flow
already stored in a graph (older databases, or an explicit extraction) is read
as stored.
"""

from __future__ import annotations

from copy import copy

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind
from .pipeline import extract_data_flow

_VARIABLE_PREFIXES = ("var::", "param::", "return::")


def data_flow_owner(graph: Graph, target: str) -> NodeId | None:
    """Find the function that owns the flow variable named ``target``."""
    for prefix in _VARIABLE_PREFIXES:
        if target.startswith(prefix):
            owner = target[len(prefix):]
            if prefix != "return::":
                owner = owner.rpartition("::")[0]
            return graph.find_by_qname(owner)
    return None


def data_flow_graph(graph: Graph, function_id: NodeId) -> Graph | None:
    """Return a new graph holding one function and its data flow.

    ``graph`` is left unchanged. Returns None if ``function_id`` is not a
    function or method with indexed source, or if ``graph`` already stores its
    data flow.
    """
    owner = graph.node(function_id)
    if (owner is None or owner.kind not in (NodeKind.FUNCTION, NodeKind.METHOD)
            or not owner.source_text or _stores_data_flow(graph, owner.qualified_name)):
        return None
    result = Graph()
    # A shallow copy keeps the derived search fields that live outside the dataclass.
    local = copy(owner)
    local.properties = dict(owner.properties)
    local_id = result.add_node(local)
    extract_data_flow(result, local_id, owner.source_text, source_path=owner.source_uri or "")
    return result


def _stores_data_flow(graph: Graph, owner: str) -> bool:
    for _, _, target, edge in graph.edges():
        if edge.kind is EdgeKind.DATA_FLOW:
            node = graph.node(target)
            if node is not None and node.properties.get("function_id") == owner:
                return True
    return False
