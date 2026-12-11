"""Structured response system for MCP tool operations.

Orchestrates:
- ``tool_response`` / ``tool_response_cached`` — main entry points
- ``DetailLevel`` — response compactness control
- Response guardrails (pagination, hard limits)
- Hint generation (workflow adjacency)
- Graph summary insertion

Mirrors the Rust ``mod.rs`` as the response dispatcher.
"""

from __future__ import annotations

import json
import logging
from collections import OrderedDict, deque
from collections.abc import Callable
from itertools import chain
from pathlib import Path
from typing import Any, ClassVar

from ....analysis import find_dead_code
from ....analysis.communities import (
    detect_communities,
    knowledge_gaps,
)
from ....analysis.control_flow import analyze_all_functions, analyze_function_flow
from ....core.edge import EdgeKind
from ....core.graph import Graph
from ....core.id import NodeId
from ....core.node import Node, NodeKind
from ....extraction.on_demand import data_flow_graph, data_flow_owner
from ....extraction.patterns.framework_patterns import framework_matches
from ....persistence.store import GraphStore

# Sub-modules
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
from .flows import handle_affected_flows, handle_blast_radius, handle_flows, handle_test_coverage
from .hints import SessionState, generate_hints
from .impact import handle_god_nodes, handle_impact, hub_nodes_json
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
from .temporal import detect_changes_json, differential_json, graph_diff_json, risk_json
from .token_benchmark import benchmark_json, run_token_benchmark
from .token_savings import token_savings_for_graph

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------
# Types
# -----------------------------------------------------------------------


class DetailLevel:
    """Response compactness control."""

    Minimal = "minimal"
    Standard = "standard"
    Full = "full"

    _MAP: ClassVar[dict[str, str]] = {"minimal": "minimal", "full": "full"}

    @classmethod
    def parse(cls, value: str) -> str:
        return cls._MAP.get(value, "standard")

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> str:
        return cls.parse(params.get("detail_level", "standard"))

    def limit(self, standard: int) -> int:
        if self == "minimal":
            return min(standard, 5)
        elif self == "full":
            return standard * 4
        return standard


def _limit_param(params: dict[str, Any], default: int = 50) -> int:
    return int(params.get("limit", default))


def _required_str(params: dict[str, Any], key: str) -> str:
    val = params.get(key)
    if not isinstance(val, str):
        raise ValueError(f"missing string param '{key}'")
    return val


def _base_param(params: dict[str, Any]) -> str:
    return params.get("base", "HEAD~1")


# -----------------------------------------------------------------------
# Cache (process-lifetime)
# -----------------------------------------------------------------------

_FileStamp = tuple[int, int, int, int, int]
_DatabaseStamp = tuple[_FileStamp, _FileStamp | None]
_CACHE_CAPACITY = 4
_cache_data: OrderedDict[str, tuple[_DatabaseStamp, Graph]] = OrderedDict()
_cache_lock: Any = None

try:
    import threading

    _cache_lock = threading.Lock()
except ImportError:
    _cache_lock = None


def _cache_key(db_path: str) -> str:
    return str(Path(db_path).resolve())


def _database_stamp(db_path: str) -> _DatabaseStamp | None:
    def stamp(path: Path, *, wal: bool = False) -> _FileStamp | None:
        try:
            stat = path.stat()
        except OSError:
            return None
        if wal and stat.st_size <= 32:
            return None  # An empty WAL can appear/disappear when readers open.
        return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    canonical = _cache_key(db_path)
    database = stamp(Path(canonical))
    if database is None:
        return None
    return database, stamp(Path(canonical + "-wal"), wal=True)


def _load_cached(db_path: str) -> Graph | None:
    """Load graph from process-lifetime cache if DB unchanged."""
    key = _cache_key(db_path)
    with _cache_lock:
        entry = _cache_data.get(key)
    if entry is None:
        return None
    fingerprint, graph = entry
    current = _database_stamp(db_path) == fingerprint
    with _cache_lock:
        # Another query may have replaced this entry while stat() ran.
        if _cache_data.get(key) is entry:
            if current:
                _cache_data.move_to_end(key)
            else:
                del _cache_data[key]

    return graph if current else None


def _cache_put(db_path: str, graph: Graph, fingerprint: _DatabaseStamp | None) -> None:
    if fingerprint is None or _database_stamp(db_path) != fingerprint:
        return  # A write during loading must not stamp the older read as current.
    with _cache_lock:
        key = _cache_key(db_path)
        _cache_data[key] = (fingerprint, graph)
        _cache_data.move_to_end(key)
        while len(_cache_data) > _CACHE_CAPACITY:
            _cache_data.popitem(last=False)


# -----------------------------------------------------------------------
# Response guardrails
# -----------------------------------------------------------------------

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
    offset = int(params.get("offset", 0))
    limit = min(
        max(int(params.get("response_limit", params.get("page_limit", default_limit))), 1),
        HARD_LIMIT,
    )
    include_summary = params.get("include_graph_summary", False) is True

    pagination = {}
    for key in _PAGEABLE_KEYS:
        if value.get("operation") in {"minimal_context", "data_flow_slice", "statement_slice"} and key == "nodes":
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


# -----------------------------------------------------------------------
# Main entry points
# -----------------------------------------------------------------------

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
    try:
        cached = None
        if use_cache:
            cached = _load_cached(db_path)
        if cached is not None:
            graph = cached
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
    operation = {
        "k_core": "core",
        "articulation_points": "articulation",
        "surprise_scoring": "surprises",
        "health": "diagnostics",
        "impact_radius": "blast_radius",
        "differential": "differential",  # alias to itself for clarity
    }.get(operation, operation)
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
            detect_changes_json(graph, base_fn(), _limit_param(params, 2), 2), detail
        ),
        "risk": lambda: _compact_for_detail(
            risk_json(graph, base_fn(), limit_fn()), detail
        ),
        "review_context": lambda: _compact_for_detail(
            review_context_json(graph, base_fn(), _limit_param(params, 200), _limit_param(params, 1600)),
            detail,
        ),
        "traverse": lambda: _compact_for_detail(
            traverse_json(
                graph,
                _required_str(params, "target"),
                params.get("direction", "both"),
                _limit_param(params, 3),
                _limit_param(params, 1200),
            ),
            detail,
        ),
        "large_functions": lambda: _compact_for_detail(
            large_functions_json(
                graph,
                _limit_param(params, 80),
                limit_fn(),
            ),
            detail,
        ),
        "bridge_nodes": lambda: _compact_for_detail(bridge_nodes_json(graph, limit_fn()), detail),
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
                _limit_param(params, 5),
            ),
            detail,
        ),
        "motifs": lambda: _compact_for_detail(_motifs(graph, params), detail),
        "dedup": lambda: _compact_for_detail(_dedup(graph), detail),
        "patterns": lambda: _compact_for_detail(_patterns(graph), detail),
        "control_flow": lambda: _compact_for_detail(
            handle_control_flow(graph, params), detail
        ),
        "suggested_questions": lambda: _compact_for_detail(
            suggested_questions_json(
                detect_changes_json(graph, base_fn(), 2),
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
        "context": lambda: _compact_for_detail(_minimal_context(graph, params, store=store), detail),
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


def _resolve_node(graph: Graph, target: str) -> NodeId | None:
    """Resolve an exact qname, integer ID, or unambiguous symbol name."""
    exact = graph.find_by_qname(target)
    if exact is not None:
        return exact
    try:
        candidate = NodeId(int(target))
    except (TypeError, ValueError):
        candidate = None
    if candidate is not None and graph.node(candidate) is not None:
        return candidate

    matches = [node_id for node_id, node in graph.nodes() if node.name == target]
    return matches[0] if len(matches) == 1 else None


def _data_flow_slice(graph: Graph, params: dict[str, Any]) -> dict[str, Any]:
    """Trace entity-level may-flow within one owner, not statement-level slicing."""
    target = _required_str(params, "target")
    owner_hint = data_flow_owner(graph, target)
    if owner_hint is None:
        owner_hint = _resolve_node(graph, target)
    local = data_flow_graph(graph, owner_hint) if owner_hint is not None else None
    if local is not None and owner_hint is not None:
        # Replace a function reference with its exact name in the local graph.
        if data_flow_owner(graph, target) is None:
            owner_node = graph.node(owner_hint)
            assert owner_node is not None
            target = owner_node.qualified_name
        graph = local
    start = _resolve_node(graph, target)
    node = graph.node(start) if start is not None else None
    if "variable" in params:
        variable = _required_str(params, "variable")
        variable_kind = params.get("variable_kind", "auto")
        if not isinstance(variable_kind, str) or variable_kind not in {"auto", "parameter", "local", "return"}:
            raise ValueError("variable_kind must be auto, parameter, local, or return")
        if node is None or node.kind not in {NodeKind.FUNCTION, NodeKind.METHOD}:
            return {"operation": "data_flow_slice", "error": "with variable, target must be an unambiguous function or method"}
        owner_name = node.qualified_name
        names = {"parameter": f"param::{owner_name}::{variable}",
                 "local": f"var::{owner_name}::{variable}"}
        if variable == "return_value":
            names["return"] = f"return::{owner_name}"
        candidates = []
        for kind, name in names.items():
            if variable_kind != "auto" and kind != variable_kind:
                continue
            candidate_id = graph.find_by_qname(name)
            candidate = graph.node(candidate_id) if candidate_id is not None else None
            if (candidate is not None and candidate.kind is NodeKind.VARIABLE
                    and candidate.properties.get("function_id") == owner_name):
                candidates.append(candidate)
        if len(candidates) != 1:
            return {"operation": "data_flow_slice",
                    "error": "ambiguous variable; specify variable_kind" if candidates else "flow variable not found in owner",
                    "candidates": [candidate.qualified_name for candidate in candidates]}
        node = candidates[0]
    owner = node.properties.get("function_id") if node is not None else None
    if node is None or node.kind is not NodeKind.VARIABLE or not isinstance(owner, str):
        return {"operation": "data_flow_slice", "error": "target must be a flow variable with owner metadata"}
    direction = params.get("direction", "backward")
    if not isinstance(direction, str) or direction not in {"backward", "forward", "both"}:
        raise ValueError("direction must be backward, forward, or both")
    result = _minimal_context(graph, {
        "detail_level": "standard", **params, "target": node.qualified_name,
        "direction": {"backward": "in", "forward": "out", "both": "both"}[direction],
        "edge_kinds": ["data_flow"],
    }, node_filter=lambda candidate: candidate.kind is NodeKind.VARIABLE
        and candidate.properties.get("function_id") == owner, report_hop_truncation=True)
    result.update(operation="data_flow_slice", direction=direction, owner=owner,
                  granularity="entity", semantics="may_flow",
                  limitations=["not_statement_slicing", "no_definition_versions",
                               "no_control_dependencies", "no_alias_analysis", "no_external_bindings",
                               "no_general_loop_fixed_point"])
    owner_id = graph.find_by_qname(owner)
    owner_node = graph.node(owner_id) if owner_id is not None else None
    analysis = owner_node.properties.get("data_flow_analysis") if owner_node is not None else None
    result["analysis_status"] = "available" if isinstance(analysis, dict) else "unavailable"
    if isinstance(analysis, dict):
        result["analysis"] = analysis
    return result


def _minimal_context(graph: Graph, params: dict[str, Any], *,
                     node_filter: Callable[[Node], bool] | None = None,
                     report_hop_truncation: bool = False,
                     store: GraphStore | None = None) -> dict[str, Any]:
    """Return a bounded neighborhood; token_budget covers serialized records.

    Tokens are conservatively estimated from UTF-8 JSON bytes / 4. Envelope
    metadata is excluded. Edges connect returned nodes only.
    """
    target = _required_str(params, "target")
    start = _resolve_node(graph, target)
    resolution: dict[str, Any] = {}
    seeds = [start] if start is not None else []
    if start is None:
        # Exact IDs and qualified names must not silently become a different
        # symbol. Questions and ambiguous bare names can have several roots;
        # expose the retrieval evidence rather than claiming a unique match.
        if len(target.split()) > 1 or ("::" not in target and not target.lstrip("+-").isdecimal()):
            from .search import context_seeds

            seeds, hits = context_seeds(graph, target, params, store=store)
            if seeds:
                start = seeds[0]
                resolution = {"query": target, "resolution_method": "ranked_search",
                              "resolved_seeds": hits,
                              "resolution_note": "Ranked candidates, not a unique symbol resolution"}
        if start is None:
            return {"operation": "minimal_context", "error": f"target not found: {target}"}

    direction = params.get("direction", "both")
    if not isinstance(direction, str) or direction not in {"out", "in", "both"}:
        raise ValueError("direction must be out, in, or both")
    raw_edge_kinds = params.get("edge_kinds")
    if raw_edge_kinds is not None and not isinstance(raw_edge_kinds, list):
        raise ValueError("edge_kinds must be an array of edge-kind names")
    edge_kinds = {EdgeKind(value) for value in raw_edge_kinds} if raw_edge_kinds is not None else None
    max_hops = max(0, min(int(params.get("max_hops", 2)), 8))
    detail_limit = {"minimal": 10, "full": 200}.get(DetailLevel.from_params(params), 50)
    page_limit = int(params.get("response_limit", params.get("page_limit", detail_limit)))
    limit = max(1, min(_limit_param(params, 50), page_limit, 500))
    edge_limit = max(0, min(int(params.get("max_edges", 200)), 2000))
    token_budget = max(0, min(int(params.get("token_budget", 4000)), 32000))
    include_source = params.get("include_source") is True
    include_evidence = params.get("include_evidence") is True
    evidence_omitted = 0
    evidence_returned = 0
    source_char_limit = max(0, min(int(params.get("source_char_limit", 2000)), 10000))
    source_omitted_for_budget = 0
    used_tokens = 0
    reasons: set[str] = set()
    if len(seeds) > limit:
        reasons.add("node_limit")
    queue = deque((seed, 0) for seed in seeds[:limit])
    visited = set(seeds[:limit])
    selected: set[NodeId] = set()
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    def cost(record: dict[str, Any]) -> int:
        return (len(json.dumps(record, ensure_ascii=True).encode("utf-8")) + 3) // 4

    while queue:
        node_id, depth = queue.popleft()
        node = graph.node(node_id)
        if node is None:
            continue
        record: dict[str, Any] = {
            "qualified_name": node.qualified_name,
            "kind": node.kind.value,
            "name": node.name,
            "source_uri": node.source_uri,
            "line_start": node.line_start,
            "line_end": node.line_end,
            "depth": depth,
        }
        placeholder_boundary = None
        if node_id not in seeds:
            if node.qualified_name.startswith("call::"):
                placeholder_boundary = "unresolved_call"
            elif node.qualified_name.startswith("type::"):
                placeholder_boundary = "unresolved_type"
            elif (node.qualified_name.startswith("stub::")
                  or node.properties.get("_stub") or node.properties.get("is_stub")):
                placeholder_boundary = "external_stub"
        if placeholder_boundary:
            record["traversal_boundary"] = placeholder_boundary
        tokens = cost(record)
        if used_tokens + tokens > token_budget:
            reasons.add("token_budget")
            break
        if include_source and node.source_text is not None:
            text = node.source_text
            candidate = {**record, "source_text": "", "source_truncated": bool(text)}
            remaining = token_budget - used_tokens
            if cost(candidate) <= remaining:
                low, high = 0, min(len(text), source_char_limit)
                upper = high
                while low < high:
                    middle = (low + high + 1) // 2
                    candidate["source_text"] = text[:middle]
                    candidate["source_truncated"] = middle < len(text)
                    if cost(candidate) <= remaining:
                        low = middle
                    else:
                        high = middle - 1
                candidate["source_text"] = text[:low]
                candidate["source_truncated"] = low < len(text)
                record = candidate
                tokens = cost(record)
                if upper < len(text):
                    reasons.add("source_char_limit")
                if low < upper:
                    reasons.add("source_budget")
            else:
                source_omitted_for_budget += 1
                reasons.add("source_budget")
        nodes.append(record)
        selected.add(node_id)
        used_tokens += tokens
        # Bare-name call/type placeholders are shared syntax, not resolved dependencies.
        # Explicitly targeting one remains a way to inspect its potential callers.
        if placeholder_boundary or (depth >= max_hops and not report_hop_truncation):
            continue
        # Iterate lazily: a hub must not allocate its complete neighborhood.
        outgoing = graph.out_neighbors(node_id) if direction in {"out", "both"} else ()
        incoming = graph.in_neighbors(node_id) if direction in {"in", "both"} else ()
        for neighbor, traversed_edge in chain(outgoing, incoming):
            if edge_kinds is not None and traversed_edge.kind not in edge_kinds:
                continue
            if node_filter is not None:
                candidate_node = graph.node(neighbor)
                if candidate_node is None or not node_filter(candidate_node):
                    continue
            if neighbor in visited:
                continue
            if depth >= max_hops:
                reasons.add("max_hops")
                break
            if len(visited) >= limit:
                reasons.add("node_limit")
                break
            visited.add(neighbor)
            queue.append((neighbor, depth + 1))

    seen_edges: set[tuple[str, str, str]] = set()
    stop = False
    for node_id in sorted(selected, key=lambda item: item.value):
        node = graph.node(node_id)
        assert node is not None
        for neighbor, edge in graph.out_neighbors(node_id):
            if edge_kinds is not None and edge.kind not in edge_kinds:
                continue
            if neighbor not in selected:
                continue
            neighbor_node = graph.node(neighbor)
            assert neighbor_node is not None
            key = (node.qualified_name, neighbor_node.qualified_name, edge.kind.value)
            if key in seen_edges:
                continue
            seen_edges.add(key)
            record = {"source": key[0], "target": key[1], "kind": key[2]}
            tokens = cost(record)
            if len(edges) >= edge_limit or used_tokens + tokens > token_budget:
                reasons.add("edge_limit" if len(edges) >= edge_limit else "token_budget")
                stop = True
                break
            evidence = edge.properties.get("flow_evidence")
            if include_evidence and isinstance(evidence, dict):
                evidence_record = {**record, "flow_evidence": evidence}
                evidence_tokens = cost(evidence_record)
                if used_tokens + evidence_tokens <= token_budget:
                    record = evidence_record
                    tokens = evidence_tokens
                    evidence_returned += 1
                else:
                    evidence_omitted += 1
                    reasons.add("evidence_budget")
            edges.append(record)
            used_tokens += tokens
        if stop:
            break

    start_node = graph.node(start)
    return {
        **({"evidence_scope": "first_extracted_sites", "evidence_returned": evidence_returned,
            "evidence_omitted_for_budget": evidence_omitted} if include_evidence else {}),
        **({"source_scope": "stored_snippets", "source_char_limit": source_char_limit,
            "source_omitted_for_budget": source_omitted_for_budget} if include_source else {}),
        "operation": "minimal_context",
        **resolution,
        "target": start_node.qualified_name if start_node is not None else target,
        "mode": params.get("mode", "review"),
        **({"direction": direction, "edge_kinds": sorted(kind.value for kind in edge_kinds)
            if edge_kinds is not None else None} if direction != "both" or edge_kinds is not None else {}),
        "nodes": nodes,
        "edges": edges,
        "token_budget": token_budget,
        "used_tokens": used_tokens,
        "token_budget_scope": "nodes_and_edges",
        "truncated": bool(reasons),
        "truncation_reasons": sorted(reasons),
    }


def _call_neighbors(
    graph: Graph, params: dict[str, Any], *, incoming: bool
) -> dict[str, Any]:
    target = _required_str(params, "target")
    node_id = _resolve_node(graph, target)
    operation = "callers_of" if incoming else "callees_of"
    result_key = "callers" if incoming else "callees"
    if node_id is None:
        return {"operation": operation, result_key: [], "error": f"target not found: {target}"}
    iterator = graph.in_neighbors(node_id) if incoming else graph.out_neighbors(node_id)
    hits: list[dict[str, str | None]] = []
    for neighbor_id, edge in iterator:
        if edge.kind is not EdgeKind.CALLS:
            continue
        if edge.score() < 0.5:
            continue
        node = graph.node(neighbor_id)
        if node is not None:
            hits.append({
                "qualified_name": node.qualified_name,
                "kind": node.kind.value,
                "source_uri": node.source_uri,
                "edge_kind": edge.kind.value,
            })
    hits.sort(key=lambda item: item["qualified_name"] or "")
    hits = hits[: _limit_param(params, 50)]
    return {"operation": operation, result_key: hits, "total": len(hits)}


def _dead_code(graph: Graph, limit: int) -> dict[str, Any]:
    result = find_dead_code(graph, limit)
    return {
        "operation": "dead_code",
        "dead_nodes": result["dead_code"],
        "total_dead": result["total"],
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

    built_in = str(params.get("built_in", "security_audit"))
    factories = {
        "security_audit": security_audit_motif,
        "diamond": diamond_inheritance_motif,
        "doc_triangle": doc_function_triangle,
    }
    factory = factories.get(built_in)
    if factory is None:
        return {
            "operation": "motifs",
            "error": (
                f"unknown built-in motif {built_in}; expected "
                "security_audit, diamond, or doc_triangle"
            ),
        }
    matches = find_motifs(graph, factory(), _limit_param(params, 50))
    return {
        "operation": "motifs",
        "built_in": built_in,
        "match_count": len(matches),
        "matches": [match.to_dict() for match in matches],
    }


def _dedup(graph: Graph) -> dict[str, Any]:
    from ....analysis.dedup import deduplicate_nodes

    return {"operation": "dedup", **deduplicate_nodes(graph.clone())}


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


def _session() -> SessionState:
    """Process-lifetime session state (singleton)."""
    return SessionState()
