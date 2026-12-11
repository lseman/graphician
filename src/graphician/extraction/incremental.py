"""Resolve only what an edit can change, when a file's interface is unchanged.

Repository-wide passes read other files through their interface: definitions,
imports, inheritance and FFI bindings. While an edit leaves that alone, it can
only change what the edited file itself contributes. So the file is resolved
against the other files' interfaces twice, as it was and as it is now, and the
difference between the two results is what the stored graph needs.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from ..core.edge import Edge, EdgeKind
from ..core.graph import Graph, NodeId
from ..core.node import Node, NodeKind
from .cross_language import _detect_ffi_boundaries
from .documents.document_utils import _CODE_KINDS, normalize_for_match
from .pipeline import _LANG_FAMILY

# Node properties no other file's resolution reads.
_BODY_PROPERTIES = frozenset({
    "hash", "pending_mentions",
    "parse_has_errors", "parse_error_count", "parse_error_samples",
})
# Bindings of a function are only visible to the calls inside it.
_SCOPE_PROPERTIES = frozenset({"local_bindings", "reassigned_bindings"})
_CALLABLES = frozenset({NodeKind.FUNCTION, NodeKind.METHOD})
# JavaScript extractors name anonymous functions after their line and column.
_ANONYMOUS = re.compile(r"callback_\d+_\d+")


def _call_placeholders(fragment: Graph) -> set[NodeId]:
    return {nid for nid, node in fragment.nodes() if node.qualified_name.startswith("call::")}


def _is_private_callback(node: Node) -> bool:
    return (node.kind in _CALLABLES and _ANONYMOUS.fullmatch(node.name) is not None
            and not node.properties.get("exported_names"))


def interface_signature(fragment: Graph) -> str:
    """Describe everything in a fragment that resolving other files can read.

    Order is kept: it decides which definition of a shared node wins.
    Anonymous functions that are not exported cannot be referred to from outside,
    so they and the positions in their names are left out.
    """
    placeholders = _call_placeholders(fragment)
    callbacks = {nid for nid, node in fragment.nodes() if _is_private_callback(node)}
    nodes = []
    for nid, node in fragment.nodes():
        if nid in placeholders or nid in callbacks:
            continue
        ignored = _BODY_PROPERTIES | _SCOPE_PROPERTIES if node.kind in _CALLABLES else _BODY_PROPERTIES
        nodes.append([
            node.kind.value, node.name, node.qualified_name, node.source_uri,
            {key: value for key, value in node.properties.items() if key not in ignored},
        ])
    edges = [
        [fragment.node(source).qualified_name, fragment.node(target).qualified_name,
         edge.kind.value, edge.confidence.value, edge.properties]
        for _, source, target, edge in fragment.edges()
        if target not in placeholders and not (
            edge.kind in {EdgeKind.CALLS, EdgeKind.DEFINES} and callbacks & {source, target}
        )
    ]
    bindings = sorted(map(repr, _detect_ffi_boundaries(fragment)))
    return _ANONYMOUS.sub("callback", json.dumps([nodes, edges, bindings], sort_keys=True))


def strip_to_interface(fragment: Graph) -> Graph:
    """Reduce an unchanged file's fragment, in place, to what others can read.

    Call placeholders stay as nodes, without their calls, because the first
    file to define a shared node decides its contents.
    """
    placeholders = _call_placeholders(fragment)
    fragment.remove_edges_by_id([
        edge_id for edge_id, _, target, _ in fragment.edges() if target in placeholders
    ])
    # FFI bindings are found by reading source, so such files keep theirs.
    keep = {binding.source_uri for binding in _detect_ffi_boundaries(fragment)}
    for _, node in fragment.nodes():
        if node.source_uri not in keep:
            node.source_text = None
    return fragment


class RebuildRequiredError(RuntimeError):
    """An edit changes results that only a whole-graph pass can produce."""


@dataclass
class GraphDelta:
    """How a stored graph differs from the graph after an edit."""

    # Qualified name -> (contents, whether the resolved graph holds the node).
    # An absent node may still be used by files outside the comparison; its
    # contents then say which definition wins now, if any file still has one.
    nodes: dict[str, tuple[Node | None, bool]] = field(default_factory=dict)
    # Placeholders and stubs that documents may link to. The difference only
    # holds if the stored graph keeps using, or not using, each of them.
    linked: set[str] = field(default_factory=set)
    removed_edges: list[tuple[str, str, Edge]] = field(default_factory=list)
    added_edges: list[tuple[str, str, Edge]] = field(default_factory=list)


def _node_content(node: Node | None) -> tuple | None:
    if node is None:
        return None
    return (
        node.kind, node.name, node.source_uri, node.line_start, node.line_end,
        json.dumps(node.properties, sort_keys=True), node.source_text,
    )


def _edge_content(source: str, target: str, edge: Edge) -> tuple:
    return (
        source, target, edge.kind, edge.confidence, edge.score(),
        json.dumps(edge.properties, sort_keys=True),
    )


def _find(graph: Graph, name: str) -> Node | None:
    node_id = graph.find_by_qname(name)
    return None if node_id is None else graph.node(node_id)


def _edges_by_identity(graph: Graph) -> dict[int, tuple[str, str, Edge]]:
    return {
        id(edge): (graph.node(source).qualified_name, graph.node(target).qualified_name, edge)
        for _, source, target, edge in graph.edges()
    }


def _mention_tokens(fragments: Sequence[Graph]) -> dict[str, set[str]]:
    """Names that documents try to link to, grouped by normalized form."""
    tokens: dict[str, set[str]] = {}
    for fragment in fragments:
        for _, node in fragment.nodes():
            for entry in node.properties.get("pending_mentions") or ():
                token = str(entry[0])
                tokens.setdefault(normalize_for_match(token), set()).add(token)
    return tokens


def _link_targets(graph: Graph, tokens: dict[str, set[str]]) -> dict[str, list[str | None]]:
    """The node each token would link to, in the order mention resolution tries."""
    letters = {key.replace("_", "") for key in tokens}
    exact: dict[str, str] = {}
    similar: dict[str, str] = {}
    for _, node in graph.nodes():
        # The cheap comparison first: normalizing every name is slow.
        if node.kind not in _CODE_KINDS or node.name.lower().replace("_", "") not in letters:
            continue
        exact.setdefault(node.name, node.qualified_name)
        similar.setdefault(normalize_for_match(node.name), node.qualified_name)
    return {
        key: [exact.get(token, similar.get(key)) for token in sorted(names)]
        for key, names in tokens.items()
    }


def _is_stand_in(name: str) -> bool:
    """Whether resolution creates or drops the node as calls need it."""
    return name.startswith(("call::", "stub::")) and not name.startswith("stub::import::")


def _family(node: Node) -> str | None:
    return _LANG_FAMILY.get((node.source_uri or "").rsplit(".", 1)[-1])


def graph_delta(
    before: Sequence[Graph],
    after: Sequence[Graph],
    changed_names: set[str],
    resolve: Callable[[Graph], None],
) -> GraphDelta:
    """Compare the resolved graphs of two fragment sequences.

    Fragments that appear in both sequences are the same objects, so only what
    differs by identity needs its contents compared. Raises
    ``RebuildRequiredError`` if the edit also affects other files' results:
    a placeholder's language decides which calls to it survive, and the order
    of definitions decides where document mentions link.
    """
    graphs = Graph(search_names=False), Graph(search_names=False)
    for graph, fragments in zip(graphs, (before, after), strict=True):
        for fragment in fragments:
            graph.merge(fragment)
    old, new = graphs

    winners = {name: _find(new, name) for name in changed_names}
    candidates = {
        name for name, node in winners.items()
        if _node_content(_find(old, name)) != _node_content(node)
    }
    # Nodes the edit may add or drop, by qualified name, with their bare names.
    moved: dict[str, str] = {}
    for name in candidates:
        if name.startswith("call::"):
            first, second = _find(old, name), winners[name]
            if first is None or second is None:
                moved[name] = name[len("call::"):]
            elif _family(first) != _family(second):
                raise RebuildRequiredError(f"{name} changed language")
    for name in candidates:
        bare = name.rsplit("::", 1)[-1]
        if _ANONYMOUS.fullmatch(bare) and any(g.find_by_qname("call::" + bare) for g in (old, new)):
            raise RebuildRequiredError(f"code calls the anonymous function name {bare}")
    tokens = _mention_tokens(after)
    # Link targets before resolution, which removes the placeholders.
    old_targets, new_targets = (_link_targets(graph, tokens) for graph in (old, new))
    resolve(old)
    resolve(new)

    old_nodes = {id(node): node for _, node in old.nodes()}
    new_nodes = {id(node): node for _, node in new.nodes()}
    for key in old_nodes.keys() ^ new_nodes.keys():
        name = (old_nodes.get(key) or new_nodes[key]).qualified_name
        first, second = _find(old, name), _find(new, name)
        if _node_content(first) != _node_content(second):
            candidates.add(name)
        present = first or second
        if (first is None or second is None) and present is not None and present.kind in _CODE_KINDS:
            moved[name] = present.name

    delta = GraphDelta()
    for name, bare in moved.items():
        key = normalize_for_match(bare)
        if key not in tokens:
            continue
        pairs = list(zip(old_targets[key], new_targets[key], strict=True))
        if any(a is not None and b is not None and a != b for a, b in pairs):
            raise RebuildRequiredError(f"mentions of {bare} would link elsewhere")
        # A mention that links to a definition or import ignores stand-ins.
        if any(target is None or _is_stand_in(target) for pair in pairs for target in pair):
            delta.linked.add(name)
    for name in sorted(candidates):
        node = _find(new, name)
        chosen = node or winners.get(name)
        if chosen is not None and "pending_mentions" in chosen.properties:
            raise RebuildRequiredError(f"{name} carries document mentions")
        delta.nodes[name] = (node, True) if node is not None else (winners.get(name), False)

    old_edges, new_edges = _edges_by_identity(old), _edges_by_identity(new)
    removed: dict[tuple, list[tuple[str, str, Edge]]] = {}
    for key in old_edges.keys() - new_edges.keys():
        removed.setdefault(_edge_content(*old_edges[key]), []).append(old_edges[key])
    # Iterate in graph order so that inserted rows are deterministic.
    for key, item in new_edges.items():
        if key in old_edges:
            continue
        same = removed.get(_edge_content(*item))
        if same:
            same.pop()
        else:
            delta.added_edges.append(item)
    delta.removed_edges = [item for items in removed.values() for item in items]
    return delta
