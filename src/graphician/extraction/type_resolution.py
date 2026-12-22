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
    _module_matches_source,
    _visible_imports,
)
from .import_resolution import ModuleResolver

logger = logging.getLogger(__name__)


def resolve_type_placeholders(graph: Graph) -> int:
    """Resolve ``type::<Name>`` placeholders left by supertype extraction.

    Returns the number of edges rewired (not removed).
    """
    constraints = _source_constraints(graph)
    rewires, orphaned = plan_type_resolution(
        [
            (nid.value, "stub" if node.properties.get("_stub") or node.properties.get("declaration_variant") else node.kind.value, node.name, node.qualified_name)
            for nid, node in graph.nodes()
        ],
        [
            (eid.value, src.value, dst.value, edge.kind.value)
            for eid, src, dst, edge in graph.edges()
        ],
        [(eid.value, [target.value for target in targets]) for eid, targets in constraints.items()],
    )
    original_edges = {eid.value: edge for eid, _, _, edge in graph.edges()}
    for _edge_id, src, dst, _kind in rewires:
        graph.add_edge(NodeId(src), NodeId(dst), original_edges[_edge_id])
    graph.remove_edges_by_id([EdgeId(edge_id) for edge_id, *_ in rewires])
    for node_id in orphaned:
        graph.remove_node(NodeId(node_id))
    return len(rewires)




def _build_real_type_by_name(graph: Graph) -> dict[str, list[NodeId]]:
    """Map bare type name → every non-placeholder Class/Trait node with that name."""
    by_name: dict[str, list[NodeId]] = {}
    for nid, node in graph.nodes():
        if (
            node.kind in (NodeKind.CLASS, NodeKind.TRAIT)
            and not node.qualified_name.startswith("type::")
            and not node.properties.get("_stub")
            and not node.properties.get("declaration_variant")
        ):
            by_name.setdefault(node.name, []).append(nid)
    return by_name


def _source_constraints(graph: Graph) -> dict[EdgeId, list[NodeId]]:
    """Resolve Python/JavaScript/TypeScript supertypes in their import scope."""
    imports = _build_imported_symbol_modules(graph)
    types = _build_real_type_by_name(graph)
    modules = ModuleResolver(graph, types, imports,
                             lambda module, caller, target: _module_matches_source(module, caller, target, exact=True))
    type_imports = None
    type_modules = None
    constraints = {}
    for eid, source, target, edge in graph.edges():
        if edge.kind not in {EdgeKind.INHERITS, EdgeKind.IMPLEMENTS}:
            continue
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
                graph, type_types, type_imports,
                lambda module, caller, target: _module_matches_source(module, caller, target, exact=True),
                include_type_exports=True,
            )
        visible_imports, resolver = imports, modules
        if type_context:
            assert type_imports is not None and type_modules is not None
            visible_imports, resolver = type_imports, type_modules
        bindings, shadowed = _visible_imports(graph, source, root, visible_imports)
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
