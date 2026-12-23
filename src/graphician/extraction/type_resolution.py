"""Resolve supertype placeholders while preserving source binding evidence.

Python and JavaScript edges use explicit imports, re-exports, and local
class declarations. One shared placeholder can therefore resolve differently
for different importing sources. Unsupported or ambiguous bindings remain
unresolved. Other languages and source-less graphs retain unique-name
resolution. Rewiring preserves the original edge's confidence and properties.
"""

from __future__ import annotations

import logging
from pathlib import Path

from .._extract import plan_type_resolution
from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import EdgeId, NodeId
from ..core.node import NodeKind
from .call_resolution import (
    _build_imported_symbol_modules,
)
from .import_resolution import ImportVisibility, ModuleResolver

logger = logging.getLogger(__name__)


def resolve_type_placeholders(graph: Graph, *, visibility: ImportVisibility | None = None) -> int:
    """Resolve ``type::<Name>`` placeholders left by supertype extraction.

    Returns the number of edges rewired (not removed).
    """
    by_name: dict[str, list[NodeId]] = {}
    types = []
    placeholders = set()
    for nid, node in graph.nodes():
        if node.kind not in {NodeKind.CLASS, NodeKind.TRAIT}:
            continue
        if node.properties.get("_stub") or node.properties.get("declaration_variant"):
            continue
        types.append((nid.value, node.kind.value, node.name, node.qualified_name))
        if not node.qualified_name.startswith("type::"):
            by_name.setdefault(node.name, []).append(nid)
        elif node.kind is NodeKind.CLASS:
            placeholders.add(nid.value)
    if not placeholders:
        return 0

    # Even unrelated edge kinds can keep a placeholder alive.
    edges = [
        (eid, src, dst, edge.kind.value)
        for eid, src, dst, edge in graph.edge_records()
        if src in placeholders or dst in placeholders
    ]
    visibility = visibility or ImportVisibility(graph, _build_imported_symbol_modules(graph))
    constraints = _source_constraints(visibility, by_name)
    rewires, orphaned = plan_type_resolution(
        types, edges,
        [(eid.value, [target.value for target in targets]) for eid, targets in constraints.items()],
    )
    for edge_id, src, dst, _kind in rewires:
        edge = graph.edge(EdgeId(edge_id))
        assert edge is not None
        graph.add_edge(NodeId(src), NodeId(dst), edge)
    graph.remove_edges_by_id([EdgeId(edge_id) for edge_id, *_ in rewires])
    graph.remove_nodes(NodeId(nid) for nid in orphaned)
    return len(rewires)


def _source_constraints(visibility: ImportVisibility, types: dict[str, list[NodeId]]) -> dict[EdgeId, list[NodeId]]:
    """Resolve Python/JavaScript/TypeScript supertypes in their import scope."""
    graph = visibility.graph
    modules = ModuleResolver(visibility, types)
    type_modules = None
    constraints = {}
    for eid, source, target, edge in graph.edges_of_kind(EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
        owner, placeholder = graph.node(source), graph.node(target)
        if (owner is None or not owner.source_uri or placeholder is None
                or not placeholder.qualified_name.startswith("type::")):
            continue
        suffix = Path(owner.source_uri).suffix.lower()
        if suffix not in {".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}:
            continue
        name = placeholder.qualified_name.removeprefix("type::")
        root, _, member = name.partition(".")
        type_context = suffix in {".ts", ".tsx"} and (owner.kind is NodeKind.TRAIT or edge.kind is EdgeKind.IMPLEMENTS)
        if type_context and type_modules is None:
            type_imports = _build_imported_symbol_modules(graph, include_types=True)
            type_types = {name: list(candidates) for name, candidates in types.items()}
            for nid, alias_node in graph.nodes():
                if alias_node.kind is NodeKind.TYPE and alias_node.properties.get("role") == "type_alias":
                    type_types.setdefault(alias_node.name, []).append(nid)
            type_modules = ModuleResolver(
                ImportVisibility(graph, type_imports), type_types,
                include_type_exports=True,
            )
        resolver = type_modules if type_context else modules
        assert resolver is not None
        bindings, shadowed = resolver.visibility.lookup(source, root)
        allowed = []
        alternatives = []
        for module, original in bindings:
            public = (member if original == "*" else original + "." + member) if member else original
            candidates = resolver.resolve(owner.source_uri, module, public)
            alternatives.append(set(candidates))
            allowed.extend(candidates)
        if len(alternatives) > 1 and any(candidates != alternatives[0] for candidates in alternatives[1:]):
            allowed = []
        if not bindings:
            scope = shadowed or owner.qualified_name.rsplit("::", 1)[0]
            local = graph.find_by_qname(scope + "::" + name.replace(".", "::"))
            if local is not None:
                allowed.append(local)
        constraints[eid] = list(dict.fromkeys(candidate for candidate in allowed
                                              if (node := graph.node(candidate)) is not None
                                              and (node.kind in {NodeKind.CLASS, NodeKind.TRAIT}
                                                   or (type_context and node.kind is NodeKind.TYPE
                                                       and node.properties.get("role") == "type_alias"))))
    return constraints
