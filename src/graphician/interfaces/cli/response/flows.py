"""Execution flow operations: list flows, affected flows, blast radius, test coverage.

Mirrors the Rust ``flows.rs`` module.
"""

from __future__ import annotations

import logging
from typing import Any

from ....analysis.reach_from_tests import nearest_tests
from ....core.node import NodeKind
from ....extraction.flows import flow_index
from .parameters import resolve_target

logger = logging.getLogger(__name__)


def handle_flows(graph, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """List all execution flows in the graph.

    Args:
        graph: The code graph.
        params: Optional parameters (limit, etc.).

    Returns:
        Flow listing with hits and totals.
    """
    if params is None:
        params = {}
    limit = int(params.get("limit", 25))

    hits: list[dict[str, Any]] = []
    for flow in flow_index(graph).flows:
        props = flow.properties
        hits.append({
            "qualified_name": flow.qualified_name,
            "entry_qualified_name": props.get("entry_qualified_name"),
            "entry_name": props.get("entry_name"),
            "criticality": props.get("criticality"),
            "node_count": props.get("node_count"),
            "depth": props.get("depth"),
            "is_test_flow": props.get("is_test_flow"),
        })

    hits.sort(key=lambda x: (x.get("criticality") or 0, x.get("node_count") or 0), reverse=True)
    return {
        "operation": "flows",
        "hits": hits[:limit],
        "total": len(hits),
        "truncated": len(hits) > limit,
    }


def handle_affected_flows(graph, db_path: str, params: dict[str, Any]) -> dict[str, Any]:
    """Find flows containing explicit targets or affected by recent changes.

    Args:
        graph: The code graph.
        db_path: Path to the database.
        params: Parameters (targets, base, limit).

    Returns:
        Affected flows with base and hits.
    """
    from .temporal import analysis_for_params

    base = params.get("base", "HEAD~1")
    limit = int(params.get("limit", 10))

    if "targets" in params:
        targets = params["targets"]
        if isinstance(targets, str):
            targets = [targets]
        if not isinstance(targets, list) or not all(isinstance(t, str) for t in targets):
            raise ValueError("targets must be a symbol or a list of symbols")
        seeds = {resolve_target(graph, target, unique=True) for target in targets}
        seeds.discard(None)
        hits = [
            {"qualified_name": flow.qualified_name, "entry": flow.properties.get("entry_qualified_name")}
            for flow in flow_index(graph).flows if seeds.intersection(flow.members)
        ] if seeds else []
        return {
            "operation": "affected_flows",
            "base": None,
            "hits": hits[:max(0, limit)],
            "total": len(hits),
        }

    analysis = analysis_for_params(graph, db_path, params)
    payload = analysis.get("affected_flows", {
        "hits": [],
        "total": 0,
        "truncated": False,
    })

    truncated_hits = payload.get("hits", [])[:limit]
    return {
        **_analysis_state(analysis),
        "operation": "affected_flows",
        "base": base,
        "hits": truncated_hits,
        "total": payload.get("total", len(truncated_hits)),
    }


def handle_blast_radius(graph, db_path: str, params: dict[str, Any]) -> dict[str, Any]:
    """Compute blast radius of changes from a git base.

    Args:
        graph: The code graph.
        db_path: Path to the database.
        params: Parameters (base, max_depth, limit).

    Returns:
        Blast radius analysis with changed files, symbols, impacted nodes.
    """
    from .temporal import analysis_for_params

    base = params.get("base", "HEAD~1")
    limit = int(params.get("limit", 25))

    analysis = analysis_for_params(graph, db_path, params)

    changed_files = analysis.get("changed_files", [])[:limit]
    changed_symbols = analysis.get("changed_symbols", analysis.get("changed_nodes", []))[:limit]
    impacted = analysis.get("impacted", [])[:limit]
    test_cov = analysis.get("test_coverage", {
        "covered": [], "missing": [], "missing_count": 0,
    })

    return {
        **_analysis_state(analysis),
        "operation": "blast_radius",
        "base": base,
        "risk": analysis.get("risk", "low"),
        "risk_score": analysis.get("risk_score", 0.0),
        "changed_files": changed_files,
        "changed_files_count": len(changed_files),
        "changed_symbols": changed_symbols,
        "changed_symbols_count": len(changed_symbols),
        "impacted": impacted,
        "impacted_count": len(impacted),
        "test_coverage": test_cov,
    }


def handle_test_coverage(graph, db_path: str, params: dict[str, Any]) -> dict[str, Any]:
    """Test coverage for changed files or a specific target.

    Args:
        graph: The code graph.
        db_path: Path to the database.
        params: Parameters (base, target).

    Returns:
        Test coverage with covered/missing nodes.
    """
    from .temporal import analysis_for_params

    base = params.get("base")
    target = params.get("target")

    if base:
        # Coverage for changed files
        analysis = analysis_for_params(graph, db_path, params)
        result = analysis.get("test_coverage", {
            "covered": [], "missing": [], "missing_count": 0,
        })
    elif target:
        # Coverage for a specific target
        nid = resolve_target(graph, target)
        covered: list[dict[str, Any]] = []
        missing: list[dict[str, Any]] = []

        if nid is not None:
            node = graph.node(nid)
            if node is None:
                for _, n in graph.nodes():
                    if _ids_match(n, nid):
                        node = n
                        break
            if node and node.kind in (NodeKind.FUNCTION, NodeKind.METHOD):
                reaching = nearest_tests(graph, nid, limit=20)
                tests = [
                    {"qualified_name": test.qualified_name, "source_uri": test.source_uri}
                    for test, distance in reaching if distance == 1
                ]
                indirect = [
                    {"qualified_name": test.qualified_name, "source_uri": test.source_uri, "distance": distance}
                    for test, distance in reaching if distance > 1
                ]

                entry = {
                    "qualified_name": node.qualified_name,
                    "kind": str(node.kind),
                    "source_uri": node.source_uri,
                    "tests": tests,
                    "indirect_tests": indirect,
                }
                if reaching:
                    covered.append(entry)
                else:
                    missing.append(entry)

        result = {
            "target": target,
            "covered": covered,
            "missing": missing,
            "missing_count": len(missing),
        }
    else:
        result = {"covered": [], "missing": [], "missing_count": 0}

    return {"operation": "test_coverage", "result": result,
            **(_analysis_state(analysis) if base else {})}


# ── Helpers ────────────────────────────────────────────────────────


def _ids_match(node: Any, node_id: Any) -> bool:
    """Check if a node matches a node ID."""
    if not hasattr(node, "id"):
        return False
    return node.id == node_id


def _analysis_state(analysis: dict[str, Any]) -> dict[str, Any]:
    return {key: analysis[key] for key in ("analysis_state", "mapping_precision", "warnings", "error")
            if key in analysis}
