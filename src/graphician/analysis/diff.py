"""Graph snapshot comparison.

Compares two Graph states and reports added/removed/modified nodes and
edges, plus community membership changes when community data is present.

Nodes are matched by qualified name. Edges are matched by
(source_qualified_name, target_qualified_name, kind).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..core.edge import Edge
from ..core.graph import Graph


@dataclass
class DiffNode:
    """A node in a diff."""
    id: int
    qualified_name: str
    kind: str
    source: str | None = None


@dataclass
class DiffEdge:
    """An edge in a diff."""
    id: int
    src: int
    dst: int
    kind: str


@dataclass
class CommunityChange:
    """Community membership change for a node."""
    node_id: int
    qualified_name: str
    old_community: str | None
    new_community: str | None


@dataclass
class GraphDiff:
    """Diff between two graph snapshots."""
    added_nodes: list[DiffNode] = field(default_factory=list)
    removed_nodes: list[DiffNode] = field(default_factory=list)
    modified_nodes: list[DiffNode] = field(default_factory=list)
    added_edges: list[DiffEdge] = field(default_factory=list)
    removed_edges: list[DiffEdge] = field(default_factory=list)
    community_changes: list[CommunityChange] = field(default_factory=list)


_EdgeRecord = tuple[int, int, int, Edge]


def _edge_groups(graph: Graph) -> dict[tuple[str, str, str], list[_EdgeRecord]]:
    groups: dict[tuple[str, str, str], list[_EdgeRecord]] = {}
    for eid, src, dst, edge in graph.edges():
        source, target = graph.node(src), graph.node(dst)
        key = (source.qualified_name if source else "",
               target.qualified_name if target else "", edge.kind.value)
        groups.setdefault(key, []).append((eid.value, src.value, dst.value, edge))
    return groups


def _surplus(records: list[_EdgeRecord], other: list[_EdgeRecord]) -> list[_EdgeRecord]:
    """Prefer identical evidence, then pair changed evidence in occurrence order."""
    if len(records) <= len(other):
        return []
    if not other:
        return records
    # Edge properties can contain unhashable lists and dictionaries.
    remaining = [record[3] for record in reversed(other)]
    unmatched = []
    for record in records:
        if not remaining:
            unmatched.append(record)
        elif record[3] == remaining[-1]:
            remaining.pop()
        else:
            for index, edge in enumerate(remaining):
                if edge == record[3]:
                    remaining.pop(index)
                    break
            else:
                unmatched.append(record)
    return unmatched[len(remaining):]


def graph_diff(base: Any, head: Any) -> dict[str, Any]:
    """Compute a diff between two graph snapshots.

    Args:
        base: The older graph snapshot.
        head: The newer graph snapshot.

    Returns:
        Dict with added_nodes, removed_nodes, modified_nodes,
        added_edges, removed_edges, community_changes.
    """
    diff = GraphDiff()

    # Build lookup maps by qualified name
    base_by_qname: dict[str, int] = {}
    head_by_qname: dict[str, int] = {}
    for nid, node in base.nodes():
        base_by_qname[node.qualified_name] = nid.value
    for nid, node in head.nodes():
        head_by_qname[node.qualified_name] = nid.value

    # Added nodes: in head but not in base
    for qname, head_id in head_by_qname.items():
        if qname not in base_by_qname:
            node = head.node_by_value(head_id)
            if node is not None:
                diff.added_nodes.append(DiffNode(
                    id=head_id,
                    qualified_name=node.qualified_name,
                    kind=node.kind.value,
                    source=node.source_uri,
                ))

    # Removed nodes: in base but not in head
    for qname, base_id in base_by_qname.items():
        if qname not in head_by_qname:
            node = base.node_by_value(base_id)
            if node is not None:
                diff.removed_nodes.append(DiffNode(
                    id=base_id,
                    qualified_name=node.qualified_name,
                    kind=node.kind.value,
                    source=node.source_uri,
                ))

    # Modified nodes: in both but different
    for qname, head_id in head_by_qname.items():
        previous_id = base_by_qname.get(qname)
        if previous_id is None:
            continue
        base_node = base.node_by_value(previous_id)
        head_node = head.node_by_value(head_id)
        if base_node is None or head_node is None:
            continue
        if (base_node.kind != head_node.kind
                or base_node.name != head_node.name
                or base_node.source_uri != head_node.source_uri
                or base_node.line_start != head_node.line_start
                or base_node.line_end != head_node.line_end
                or base_node.properties != head_node.properties):
            diff.modified_nodes.append(DiffNode(
                id=head_id,
                qualified_name=head_node.qualified_name,
                kind=head_node.kind.value,
                source=head_node.source_uri,
            ))

        old_comm = base_node.properties.get("community")
        new_comm = head_node.properties.get("community")
        if old_comm != new_comm:
            diff.community_changes.append(CommunityChange(
                node_id=head_id,
                qualified_name=head_node.qualified_name,
                old_community=str(old_comm) if old_comm is not None else None,
                new_community=str(new_comm) if new_comm is not None else None,
            ))

    base_edge_keys = _edge_groups(base)
    head_edge_keys = _edge_groups(head)
    for current, other, changes in (
        (head_edge_keys, base_edge_keys, diff.added_edges),
        (base_edge_keys, head_edge_keys, diff.removed_edges),
    ):
        for key, records in current.items():
            for edge_id, src_id, dst_id, _ in _surplus(records, other.get(key, [])):
                changes.append(DiffEdge(
                    id=edge_id,
                    src=src_id,
                    dst=dst_id,
                    kind=key[2],
                ))

    return _diff_to_dict(diff)


def _diff_to_dict(diff: GraphDiff) -> dict[str, Any]:
    """Convert GraphDiff to serializable dict."""
    return {
        "added_nodes": [
            {"id": n.id, "qualified_name": n.qualified_name,
             "kind": n.kind, "source": n.source}
            for n in diff.added_nodes
        ],
        "removed_nodes": [
            {"id": n.id, "qualified_name": n.qualified_name,
             "kind": n.kind, "source": n.source}
            for n in diff.removed_nodes
        ],
        "modified_nodes": [
            {"id": n.id, "qualified_name": n.qualified_name,
             "kind": n.kind, "source": n.source}
            for n in diff.modified_nodes
        ],
        "added_edges": [
            {"id": e.id, "src": e.src, "dst": e.dst, "kind": e.kind}
            for e in diff.added_edges
        ],
        "removed_edges": [
            {"id": e.id, "src": e.src, "dst": e.dst, "kind": e.kind}
            for e in diff.removed_edges
        ],
        "community_changes": [
            {"node_id": c.node_id, "qualified_name": c.qualified_name,
             "old_community": c.old_community,
             "new_community": c.new_community}
            for c in diff.community_changes
        ],
    }
