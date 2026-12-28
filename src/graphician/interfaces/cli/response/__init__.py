"""Structured response system for MCP tool operations.

Orchestrates:
- ``tool_response`` / ``tool_response_cached`` — main entry points
- ``DetailLevel`` — response compactness control
- Response guardrails (pagination, hard limits)
- Hint generation (workflow adjacency)
- Graph summary insertion

Context construction, formatting, and graph caching live in dedicated modules.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ....analysis import find_dead_code
from ....analysis.communities import (
    detect_communities,
    knowledge_gaps,
)
from ....analysis.control_flow import analyze_all_functions, analyze_function_flow
from ....core.graph import Graph
from ....core.node import NodeKind
from ....extraction.patterns.framework_patterns import framework_matches
from ....persistence.store import GraphStore
from .analysis import (
    articulation_json,
    bridge_nodes_json,
    core_json,
    cycles_json,
    diagnostics_json,
    gaps_json,
    large_functions_json,
    surprises_json,
)
from .architecture import architecture_overview_json, community_split_json
from .cache import _cache_put, _database_stamp, _load_cached
from .context import _call_neighbors, _data_flow_slice, _minimal_context, _resolve_node
from .flows import handle_affected_flows, handle_blast_radius, handle_flows, handle_test_coverage
from .formatting import DetailLevel, _apply_guardrails, _compact_for_detail
from .hints import generate_hints
from .impact import handle_god_nodes, handle_impact, hub_nodes_json
from .parameters import _base_param, _limit_param, _required_str, integer_param
from .paths import handle_paths
from .refactor_response import rename_preview_json
from .reports import export_graphml, generate_report_markdown
from .reviews import (
    counterfactual_json,
    review_context_json,
    suggested_questions_json,
    traverse_json,
)
from .search import find_related_json, handle_context_pack, handle_search
from .snapshot_diff import snapshot_diff_json
from .statement_slice import handle_statement_slice
from .temporal import analysis_for_params, differential_json, graph_diff_json, risk_json
from .token_benchmark import benchmark_json, run_token_benchmark
from .token_savings import token_savings_for_graph


def tool_response(db_path: str, operation: str, params: dict[str, Any]) -> dict[str, Any]:
    """One-shot JSON interface for agents (no cache)."""
    return _tool_response(db_path, operation, params, False)


def tool_response_cached(
    db_path: str, operation: str, params: dict[str, Any]
) -> dict[str, Any]:
    """Cached JSON interface for long-lived processes."""
    return _tool_response(db_path, operation, params, True)


def _tool_response(
    db_path: str,
    operation: str,
    params: dict[str, Any],
    use_cache: bool,
) -> dict[str, Any]:
    """Internal: build response."""
    store = GraphStore(db_path)
    query_view: Graph | None = None
    try:
        cached = None
        if use_cache:
            cached = _load_cached(db_path)
        if cached is not None:
            graph = cached
        elif (operation in {"search", "context_pack", "impact", "minimal_context", "callers_of", "callees_of"}
              and params.get("include_graph_summary") is not True
              and isinstance(params.get("query", ""), str)):
            # Local retrieval and traversal share a request-scoped DB snapshot.
            # Other operations still reuse the complete process-cached graph.
            query = params.get("query", "").strip()
            if operation in {"minimal_context", "callers_of", "callees_of"}:
                target = params.get("target", "")
                query = target.strip() if isinstance(target, str) else ""
            if operation == "search":
                graph = query_view = store.load_query_graph(query)
            else:
                graph = query_view = store.load_query_graph(query, with_edges=True)
        else:
            fingerprint = _database_stamp(db_path) if use_cache else None
            graph = store.load_graph()
            if use_cache:
                _cache_put(db_path, graph, fingerprint)

        detail = DetailLevel.from_params(params)
        response = _dispatch(operation, graph, params, detail, db_path, store)
        response = _apply_guardrails(response, graph, params, detail)
        if store.get_metadata("repository_root") is not None:
            from ..git import extraction_freshness
            extraction = extraction_freshness(store)
            if extraction["requires_rebuild"]:
                response["_index"] = {"extraction_state": extraction["state"], "requires_rebuild": True}

        # Attach hints
        no_hints = params.get("no_hints", False) is True
        if not no_hints:
            hints = generate_hints(operation, response)
            if hints and (
                hints.get("next_steps")
                or hints.get("related")
                or hints.get("warnings")
            ):
                response["_hints"] = hints

        return response
    finally:
        try:
            close_view = getattr(query_view, "close", None)
            if close_view is not None:
                close_view()
        finally:
            store.close()


def _dispatch(
    operation: str,
    graph: Graph,
    params: dict[str, Any],
    detail: str,
    db_path: str,
    store: GraphStore | None = None,
) -> dict[str, Any]:
    """Route operation to handler."""
    def limit_fn(d=_limit_param, p=params):
        return d(p)
    def base_fn(p=params):
        return _base_param(p)

    handlers = {
        "status": lambda: _status(graph),
        "freshness": lambda: _freshness(db_path),
        "search": lambda: _compact_for_detail(handle_search(graph, params, store=store), detail),
        "context_pack": lambda: _compact_for_detail(
            handle_context_pack(graph, params, store=store), detail
        ),
        "impact": lambda: _compact_for_detail(handle_impact(graph, params), detail),
        "detect_changes": lambda: _compact_for_detail(
            analysis_for_params(graph, db_path, params), detail
        ),
        "risk": lambda: _compact_for_detail(
            risk_json(graph, base_fn(), limit_fn(), analysis=analysis_for_params(graph, db_path, params)), detail
        ),
        "review_context": lambda: _compact_for_detail(
            review_context_json(
                graph, base_fn(), integer_param(params, "max_lines_per_file", 200, minimum=1, maximum=2000),
                integer_param(params, "token_budget", 1600),
                analysis=analysis_for_params(graph, db_path, params),
                limit=integer_param(params, "limit", 25, minimum=1, maximum=500),
            ),
            detail,
        ),
        "traverse": lambda: _compact_for_detail(
            traverse_json(
                graph,
                _required_str(params, "target"),
                params.get("direction", "both"),
                integer_param(params, "max_depth" if "max_depth" in params else "max_hops", 3, maximum=8),
                integer_param(params, "token_budget", 1200),
                limit=integer_param(params, "limit", 50, minimum=1, maximum=500),
            ),
            detail,
        ),
        "large_functions": lambda: _compact_for_detail(
            large_functions_json(
                graph,
                int(params.get("min_lines", 80)),
                limit_fn(),
            ),
            detail,
        ),
        "bridge_nodes": lambda: _compact_for_detail(bridge_nodes_json(graph, integer_param(params, "limit", 25, minimum=1, maximum=500),
                              timeout_ms=integer_param(params, "timeout_ms", 5000, minimum=1, maximum=60000)), detail),
        "cycles": lambda: _compact_for_detail(cycles_json(graph, limit_fn()), detail),
        "core": lambda: _compact_for_detail(core_json(graph, limit_fn()), detail),
        "articulation": lambda: _compact_for_detail(
            articulation_json(graph, limit_fn()), detail
        ),
        "gaps": lambda: _compact_for_detail(gaps_json(graph, limit_fn()), detail),
        "surprises": lambda: _compact_for_detail(surprises_json(graph, limit_fn()), detail),
        "diagnostics": lambda: _compact_for_detail(
            diagnostics_json(db_path, limit_fn()), detail
        ),
        "graph_diff": lambda: _compact_for_detail(
            _graph_diff(graph, db_path, params), detail
        ),
        "differential": lambda: _compact_for_detail(
            differential_json(
                graph,
                base_fn(),
                _required_str(params, "head") if "head" in params else "HEAD",
                limit_fn(),
            ),
            detail,
        ),
        "counterfactual": lambda: _compact_for_detail(
            counterfactual_json(
                graph,
                _required_str(params, "target"),
                params.get("direction", "out"),
                int(params["max_depth"]) if "max_depth" in params else _limit_param(params, 5),
            ),
            detail,
        ),
        "motifs": lambda: _compact_for_detail(_motifs(graph, params), detail),
        "dedup": lambda: _compact_for_detail(_dedup(graph, params), detail),
        "patterns": lambda: _compact_for_detail(_patterns(graph), detail),
        "control_flow": lambda: _compact_for_detail(
            handle_control_flow(graph, params), detail
        ),
        "suggested_questions": lambda: _compact_for_detail(
            suggested_questions_json(
                analysis_for_params(graph, db_path, params),
                limit_fn(),
            ),
            detail,
        ),
        "architecture_overview": lambda: architecture_overview_json(
            graph, detail, include_synthetic=params.get("include_synthetic", False) is True,
        ),
        "architecture": lambda: architecture_overview_json(
            graph, detail, include_synthetic=params.get("include_synthetic", False) is True,
        ),
        "god_nodes": lambda: _compact_for_detail(handle_god_nodes(graph, params), detail),
        "flows": lambda: _compact_for_detail(handle_flows(graph, params), detail),
        "affected_flows": lambda: _compact_for_detail(
            handle_affected_flows(graph, db_path, params), detail
        ),
        "blast_radius": lambda: _compact_for_detail(
            handle_blast_radius(graph, db_path, params), detail
        ),
        "test_coverage": lambda: _compact_for_detail(
            handle_test_coverage(graph, db_path, params), detail
        ),
        "report": lambda: _write_report(db_path, _required_str(params, "output")),
        "hub_nodes": lambda: _compact_for_detail(hub_nodes_json(graph, limit_fn()), detail),
        "community_split": lambda: _compact_for_detail(
            community_split_json(
                graph,
                float(params.get("threshold", 0.25)),
                int(params.get("min_size", _limit_param(params, 10))),
                include_synthetic=params.get("include_synthetic", False) is True,
            ),
            detail,
        ),
        "dead_code": lambda: _compact_for_detail(_dead_code(graph, limit_fn()), detail),
        "find_related": lambda: _compact_for_detail(
            find_related_json(graph, _required_str(params, "target"), params.get("line")),
            detail,
        ),
        "minimal_context": lambda: _compact_for_detail(
            _minimal_context(graph, params, store=store), detail
        ),
        "data_flow_slice": lambda: _data_flow_slice(graph, params),
        "statement_slice": lambda: handle_statement_slice(graph, params),
        "communities": lambda: _compact_for_detail(
            detect_communities(graph, params.get("algorithm", "leiden")), detail
        ),
        "knowledge_gaps": lambda: _compact_for_detail(knowledge_gaps(graph), detail),
        "callers_of": lambda: _compact_for_detail(
            _call_neighbors(graph, params, incoming=True), detail
        ),
        "callees_of": lambda: _compact_for_detail(
            _call_neighbors(graph, params, incoming=False), detail
        ),
        "export_graphml": lambda: _compact_for_detail(
            export_graphml(graph, _required_str(params, "output")),
            detail,
        ),
        "paths": lambda: _compact_for_detail(handle_paths(graph, params), detail),
        "rename_preview": lambda: _compact_for_detail(
            rename_preview_json(
                graph,
                _required_str(params, "target"),
                _required_str(params, "new_name"),
            ) or {"error": "Node not found"},
            detail,
        ),
        "snapshot_diff": lambda: _compact_for_detail(
            snapshot_diff_json(db_path, _required_str(params, "head_db"), limit_fn()),
            detail,
        ),
        "token_savings": lambda: _compact_for_detail(
            token_savings_for_graph(
                graph,
                params.get("mode", "overview"),
                params.get("include_files", False),
            ),
            detail,
        ),
        "token_benchmark": lambda: _compact_for_detail(
            benchmark_json(run_token_benchmark(
                db_path,
                graph,
                str(Path(db_path).parent),
                params.get("questions", []),
            )),
            detail,
        ),
        "wiki": lambda: _wiki(graph, params),
    }

    handler = handlers.get(operation)
    if handler:
        try:
            return handler()
        except Exception as e:  # noqa: BLE001 -- tool dispatch must return an error, not crash
            return {"operation": operation, "error": str(e)}

    return {"operation": operation, "error": f"unknown tool operation {operation}"}


def _dead_code(graph: Graph, limit: int) -> dict[str, Any]:
    result = find_dead_code(graph, limit)
    return {
        "operation": "dead_code",
        "dead_nodes": result,
        "total_dead": len(result),
    }


def _freshness(db_path: str) -> dict[str, Any]:
    from ..git import graph_freshness

    with GraphStore(db_path) as store:
        return {"operation": "freshness", **graph_freshness(store)}


def _write_report(db_path: str, output: str) -> dict[str, Any]:
    markdown = generate_report_markdown(db_path)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown, encoding="utf-8")
    return {"operation": "report", "output": str(path), "written": True}


def _graph_diff(
    graph: Graph, db_path: str, params: dict[str, Any]
) -> dict[str, Any]:
    with GraphStore(db_path) as store:
        repo_root = store.get_metadata("repository_root")
    return graph_diff_json(
        graph,
        _base_param(params),
        str(params.get("head", "HEAD")),
        _limit_param(params, 50),
        repo_root,
    )


def _motifs(graph: Graph, params: dict[str, Any]) -> dict[str, Any]:
    from ....analysis.motifs import (
        diamond_inheritance_motif,
        doc_function_triangle,
        find_motifs,
        security_audit_motif,
    )
    from ....analysis.motifs.builtins import bi_fan_motif, feed_forward_loop_motif

    built_in = str(params.get("built_in", "security_audit"))
    factories = {
        "security_audit": security_audit_motif,
        "diamond": diamond_inheritance_motif,
        "ffl": feed_forward_loop_motif,
        "bi-fan": bi_fan_motif,
        "doc_triangle": doc_function_triangle,
    }
    factory = factories.get(built_in)
    if factory is None:
        return {
            "operation": "motifs",
            "error": (
                f"unknown built-in motif {built_in}; expected "
                + ", ".join(factories)
            ),
        }
    matches = find_motifs(graph, factory(), _limit_param(params, 50))
    return {
        "operation": "motifs",
        "built_in": built_in,
        "match_count": len(matches),
        "matches": [match.to_dict() for match in matches],
    }


def _dedup(graph: Graph, params: dict[str, Any]) -> dict[str, Any]:
    from ....analysis.dedup import DedupOptions, deduplicate_nodes

    def score(key: str, default: float) -> float:
        value = params.get(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(f"{key} must be a number between 0 and 1")
        return float(value)

    options = DedupOptions(
        jw_threshold=score("threshold", DedupOptions.jw_threshold),
        community_boost=score("community_boost", DedupOptions.community_boost),
    )

    return {"operation": "dedup", **deduplicate_nodes(graph.clone(), options)}


def _patterns(graph: Graph) -> dict[str, Any]:
    from ....analysis.patterns import detect_patterns

    matches = detect_patterns(graph)
    return {
        "operation": "patterns",
        "patterns": [
            {
                "pattern_id": match.pattern_id,
                "display_name": match.display_name,
                "framework": match.framework,
                "category": match.category,
                "confidence": match.confidence,
                "matched_nodes": match.matched_nodes,
                "matched_edges": match.matched_edges,
            }
            for match in matches
        ],
        "total": len(matches),
        "framework_patterns": framework_matches(graph),
    }


def _wiki(graph: Graph, params: dict[str, Any]) -> dict[str, Any]:
    from ..wiki import _generate_wiki

    output = _required_str(params, "output")
    result = _generate_wiki(graph, output, bool(params.get("force", False)))
    return {"operation": "wiki", "output_dir": output, **result}

def handle_control_flow(
    graph: Graph,
    params: dict[str, Any],
) -> dict[str, Any]:
    """Handle control flow analysis operation."""
    if "target" in params:
        # Analyze a single function
        target = _required_str(params, "target")
        node_id = _resolve_node(graph, target)
        if node_id is None:
            return {"error": f"Node not found: {target}"}
        return analyze_function_flow(graph, node_id)
    else:
        # Analyze all functions
        limit = _limit_param(params, 100)
        return analyze_all_functions(graph, limit)

def _status(graph: Graph) -> dict[str, Any]:
    """Status response with graph stats."""
    from ....analysis import call_resolution_stats

    calls = call_resolution_stats(graph)
    files = [node for _, node in graph.nodes() if node.kind is NodeKind.FILE]
    checked = [node for node in files if isinstance(node.properties.get("parse_has_errors"), bool)]
    errors = [node for node in checked if node.properties["parse_has_errors"]]
    error_nodes = sum(max(0, count) for node in checked
                      if isinstance(count := node.properties.get("parse_error_count"), int)
                      and not isinstance(count, bool))

    return {
        "operation": "status",
        "nodes": graph.node_count(),
        "edges": graph.edge_count(),
        "parsing": {"checked_files": len(checked), "unchecked_files": len(files) - len(checked),
                    "files_with_errors": len(errors), "error_nodes": error_nodes,
                    "sample_files": sorted(node.source_uri or node.qualified_name for node in errors)[:5]},
        "call_resolution": {
            "resolved": calls["resolved"],
            "unresolved": calls["unresolved"],
            "rate": calls["rate"],
        },
    }
