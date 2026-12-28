"""Test coverage analysis for change analysis."""

from __future__ import annotations

from typing import Any

from ...core.graph import Graph
from ...core.node import NodeKind
from ..reach_from_tests import distances_from_tests, is_stand_in, is_test


def compute_test_coverage(
    graph: Graph,
    base: str | None = None,
    *,
    symbols: set[str] | None = None,
) -> dict[str, Any]:
    """Compute test coverage for symbols.

    A symbol counts as tested when a test calls it directly or through other
    functions; see ``reach_from_tests``. The two are counted separately.
    """
    # Keep paths through tests and intermediate callers outside the report scope.
    distances = distances_from_tests(graph)
    direct = indirect = 0
    untested: list[dict[str, Any]] = []
    for nid, node in graph.nodes():
        if symbols is not None and node.qualified_name not in symbols:
            continue
        if (node.kind not in (NodeKind.FUNCTION, NodeKind.METHOD, NodeKind.CLASS)
                or is_test(node) or is_stand_in(node)):
            continue
        distance = distances.get(nid.value)
        if distance is None:
            untested.append({
                "qualified_name": node.qualified_name,
                "kind": node.kind.value,
                "name": node.name,
                "source_uri": node.source_uri,
            })
        elif distance == 1:
            direct += 1
        else:
            indirect += 1

    untested.sort(key=lambda x: x["qualified_name"])

    tested = direct + indirect
    total = len(untested) + tested
    return {
        "coverage": round(tested / total, 4) if total else 0.0,
        "direct_coverage": round(direct / total, 4) if total else 0.0,
        "tested_count": tested,
        "directly_tested_count": direct,
        "indirectly_tested_count": indirect,
        "untested_count": len(untested),
        "untested": untested[:100],
    }
