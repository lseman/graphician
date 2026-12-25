"""How far each symbol is, in calls, from the nearest test.

A ``tested_by`` edge records that a test calls a symbol directly. Tests also
run whatever those symbols call, so test coverage is judged by distance: 1 is
a direct call, 2 is one call removed, and so on. Longer chains are weaker
evidence, because every call on the way may be conditional, so distances stop
at ``MAX_TEST_DISTANCE``. Callers should report direct and indirect apart.
"""

from __future__ import annotations

from ..core.edge import EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import Node, NodeKind

MAX_TEST_DISTANCE = 5
_STAND_INS = ("call::", "stub::", "type::")


def is_test(node: Node) -> bool:
    value = node.properties.get("is_test", False)
    if isinstance(value, str):
        return value.lower() in {"true", "1", "yes"}
    return bool(value)


def is_stand_in(node: Node) -> bool:
    """Whether a node represents code outside the project."""
    return (node.qualified_name.startswith(_STAND_INS)
            or bool(node.properties.get("_stub") or node.properties.get("is_stub")))


def _constructor(graph: Graph, node: Node) -> int | None:
    """Calling a class runs its ``__init__``."""
    if node.kind is not NodeKind.CLASS:
        return None
    found = graph.find_by_qname(node.qualified_name + "::__init__")
    return found.value if found is not None else None


def distances_from_tests(graph: Graph) -> dict[int, int]:
    """Map each project symbol a test reaches to its distance in calls.

    Cached on the graph until its structure changes.
    """
    cached = graph.__dict__.get("_test_distances")
    if cached is not None:
        return cached
    nodes = {nid.value: node for nid, node in graph.nodes()}
    tests = {index for index, node in nodes.items() if is_test(node)}
    callees: dict[int, list[int]] = {}
    direct: list[int] = []
    for _, source, target, edge in graph.edge_records():
        if edge.kind is EdgeKind.CALLS:
            callees.setdefault(source, []).append(target)
        elif edge.kind is EdgeKind.TESTED_BY:
            direct.append(source)
    for test in tests:
        direct.extend(callees.get(test, ()))

    distances: dict[int, int] = {}
    level = direct
    for distance in range(1, MAX_TEST_DISTANCE + 1):
        following: list[int] = []
        for index in level:
            node = nodes.get(index)
            if node is None or index in distances or index in tests or is_stand_in(node):
                continue
            constructor = _constructor(graph, node)
            for reached in (index, constructor):
                if reached is not None and reached not in distances:
                    distances[reached] = distance
                    following.extend(callees.get(reached, ()))
        level = following
    graph.__dict__["_test_distances"] = distances
    return distances


def nearest_tests(graph: Graph, target: NodeId, *, limit: int = 5) -> list[tuple[Node, int]]:
    """List every direct test of ``target``, and indirect ones up to ``limit``."""
    found: dict[int, int] = {}
    seen = {target.value}
    level = [target]
    for distance in range(1, MAX_TEST_DISTANCE + 1):
        following: list[NodeId] = []
        for current in level:
            node = graph.node(current)
            callers = [nid for nid, edge in graph.in_neighbors(current) if edge.kind is EdgeKind.CALLS]
            linked = {nid for nid, edge in graph.out_neighbors(current) if edge.kind is EdgeKind.TESTED_BY}
            callers += linked
            if node is not None and node.name == "__init__":
                owner = graph.find_by_qname(node.qualified_name.rpartition("::")[0])
                if owner is not None:
                    callers += [nid for nid, edge in graph.in_neighbors(owner) if edge.kind is EdgeKind.CALLS]
            for nid in callers:
                if nid.value in seen:
                    continue
                seen.add(nid.value)
                caller = graph.node(nid)
                if nid in linked or (caller is not None and is_test(caller)):
                    found[nid.value] = distance
                else:
                    following.append(nid)
        if len(found) >= limit:
            break
        level = following
    ranked = [(node, distance) for index, distance in found.items()
              if (node := graph.node(NodeId(index))) is not None]
    ranked.sort(key=lambda item: (item[1], item[0].qualified_name))
    return ranked[:max(limit, sum(1 for _, distance in ranked if distance == 1))]

