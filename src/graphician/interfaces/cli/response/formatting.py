"""Detail levels, pagination, and compact graph summaries for responses."""

from __future__ import annotations

from typing import Any, ClassVar

from ....core.graph import Graph


class DetailLevel:
    """Response compactness control."""

    _MAP: ClassVar[dict[str, str]] = {"minimal": "minimal", "full": "full"}

    @classmethod
    def parse(cls, value: str) -> str:
        return cls._MAP.get(value, "standard")

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> str:
        return cls.parse(params.get("detail_level", "standard"))


_PAGEABLE_KEYS = [
    "hits",
    "nodes",
    "paths",
    "impacted",
    "changed_files",
    "changed_ranges",
    "changed_symbols",
    "changed_nodes",
    "snippets",
    "communities",
    "cross_community_coupling",
    "bridge_nodes",
    "cycles",
    "core_nodes",
    "articulation_points",
    "warnings",
    "questions",
]

HARD_LIMIT = 500


def _apply_guardrails(
    value: dict[str, Any],
    graph: Graph,
    params: dict[str, Any],
    detail: str,
) -> dict[str, Any]:
    """Apply pagination and graph_summary to response."""
    default_limit = {"minimal": 10, "standard": 50, "full": 200}.get(detail, 50)
    offset = max(0, int(params.get("offset", 0)))
    limit = min(
        max(int(params.get("response_limit", params.get("page_limit", default_limit))), 1),
        HARD_LIMIT,
    )
    include_summary = params.get("include_graph_summary", False) is True

    pagination = {}
    for key in _PAGEABLE_KEYS:
        if (
            value.get("operation") in {"minimal_context", "data_flow_slice", "statement_slice"}
            and key == "nodes"
        ):
            continue  # Neighborhood records and edges are budgeted together.
        if key in value and isinstance(value[key], list):
            total = len(value[key])
            start = min(offset, total)
            end = min(start + limit, total)
            page = value[key][start:end]
            value[key] = page
            pagination[key] = {
                "offset": offset,
                "limit": limit,
                "returned": end - start,
                "total": total,
                "has_more": end < total,
            }

    if include_summary and "graph_summary" not in value:
        value["graph_summary"] = _graph_summary_json(graph)

    guardrails: dict[str, Any] = {
        "response_limit": limit,
        "offset": offset,
        "hard_limit": HARD_LIMIT,
    }
    if pagination:
        guardrails["pagination"] = pagination

    value["guardrails"] = guardrails
    return value


def _graph_summary_json(graph: Graph) -> dict[str, Any]:
    """Generate a compact graph summary with source breakdown."""
    from ....analysis.utilities import graph_summary

    summary = graph_summary(graph, include_sources=True)
    return {
        "node_count": summary["node_count"],
        "edge_count": summary["edge_count"],
        "kind_counts": [{"kind": k, "count": c} for k, c in summary["kind_counts"]],
        "top_sources": summary.get("top_sources", []),
    }


def _compact_for_detail(value: dict[str, Any], detail: str) -> dict[str, Any]:
    """Remove snippet fields for minimal detail."""
    if detail == "minimal" and "snippets" in value:
        for item in value["snippets"]:
            if isinstance(item, dict):
                item.pop("snippet", None)
    return value
