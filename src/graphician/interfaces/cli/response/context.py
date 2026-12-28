"""Bounded symbol neighborhoods and entity-level data-flow responses."""
from __future__ import annotations

import json
from collections import deque
from collections.abc import Callable
from typing import Any

from ...._extract import ContextTraversal
from ....core.edge import EdgeKind
from ....core.graph import Graph
from ....core.id import NodeId
from ....core.node import Node, NodeKind
from ....extraction.on_demand import data_flow_graph, data_flow_owner
from ....persistence.store import GraphStore
from .formatting import DetailLevel
from .parameters import _limit_param, _required_str, integer_param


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

    matches = graph.find_by_name(target)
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


def _definitions(graph: Graph, name: str) -> dict[NodeId, Node]:
    definitions = {}
    for node_id in graph.find_by_name(name):
        node = graph.node(node_id)
        if node is None or node.kind not in {NodeKind.METHOD, NodeKind.FUNCTION}:
            continue
        if (node.qualified_name.startswith("file::") and not node.properties.get("_stub")
                and not node.properties.get("is_stub")):
            definitions[node_id] = node
    return definitions


def _nearby_definitions(graph: Graph, name: str, anchor: NodeId) -> tuple[list[NodeId], str]:
    """Prefer direct relationships, then a shared enclosing scope or file."""
    definitions = _definitions(graph, name)
    if not definitions:
        return [], ""
    calls: set[NodeId] = set()
    defines: set[NodeId] = set()
    for neighbor, edge in graph.out_neighbors(anchor):
        if neighbor not in definitions or edge.kind not in {EdgeKind.CALLS, EdgeKind.DEFINES}:
            continue
        if edge.score() > 0:
            (calls if edge.kind == EdgeKind.CALLS else defines).add(neighbor)
    for related, reason in ((calls, "calls"), (defines, "defines")):
        if related:
            return [nid for nid in definitions if nid in related], reason

    origin = graph.node(anchor)
    if origin is None or not origin.qualified_name.startswith("file::"):
        return [], ""
    scope = origin.qualified_name.split("::")
    if origin.kind in {NodeKind.FUNCTION, NodeKind.METHOD}:
        scope.pop()
    if len(scope) > 2:
        siblings = [nid for nid, node in definitions.items()
                    if node.qualified_name.split("::")[:-1] == scope]
        if siblings:
            return siblings, "same_scope"
    local = [nid for nid, node in definitions.items()
             if node.qualified_name.split("::", 2)[:2] == scope[:2]]
    return local, "same_file"


def _owned_definitions(graph: Graph, target: str) -> list[NodeId]:
    """Match an owner and member at scope boundaries, including overloads."""
    separator = "::" if "::" in target else "."
    parts = target.split(separator)
    if len(parts) < 2 or not all(part.isidentifier() for part in parts):
        return []
    if separator == "::" and parts[0] in {"file", "call", "stub", "type", "module", "doc"}:
        return []
    matches = []
    for node_id, node in _definitions(graph, parts[-1]).items():
        # Drop the file component and final name (which may carry @line).
        owners = node.qualified_name.split("::")[2:-1]
        if owners[-(len(parts) - 1):] == parts[:-1]:
            matches.append(node_id)
    return matches


def _minimal_context(graph: Graph, params: dict[str, Any], *,
                     node_filter: Callable[[Node], bool] | None = None,
                     report_hop_truncation: bool = False,
                     store: GraphStore | None = None) -> dict[str, Any]:
    """Return a bounded neighborhood; token_budget covers serialized records.

    Tokens are conservatively estimated from UTF-8 JSON bytes / 4. Envelope
    metadata is excluded. Edges connect returned nodes only.
    """
    target = _required_str(params, "target")
    mode = params.get("mode", "review")
    if mode not in ("review", "debug", "implement"):
        raise ValueError("mode must be review, debug, or implement")
    start = _resolve_node(graph, target)
    resolution: dict[str, Any] = {}
    matches = []
    if start is None and ("::" in target or "." in target):
        matches = _owned_definitions(graph, target)
        if matches:
            resolution = {"query": target, "resolution_method": "owner_match"}
    elif start is None and target.isidentifier() and "context_symbol" in params:
        symbol = _required_str(params, "context_symbol")
        anchor = _resolve_node(graph, symbol)
        if anchor is None:
            return {"operation": "minimal_context", "error": f"unknown or ambiguous context_symbol: {symbol}"}
        matches, reason = _nearby_definitions(graph, target, anchor)
        if matches:
            resolution = {"query": target, "resolution_method": "context_match",
                          "context_symbol": symbol, "context_reason": reason,
                          "resolution_note": "Suggested by indexed relationships or location, not a unique name"}
    if len(matches) > 1:
        limit = max(1, min(int(params.get("seed_limit", 3)), 10))
        return {
            "operation": "minimal_context", **resolution,
            "error": f"ambiguous target: {target}. Use a full qualified name.",
            "candidate_count": len(matches),
            "candidates": [node.qualified_name for nid in matches[:limit]
                           if (node := graph.node(nid)) is not None],
        }
    if matches:
        start = matches[0]
    seeds = [start] if start is not None else []
    if start is None:
        # Exact IDs and qualified names must not silently become a different
        # symbol. Questions and ambiguous bare names can have several roots;
        # expose the retrieval evidence rather than claiming a unique match.
        if "::" not in target and not target.lstrip("+-").isdecimal():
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
    max_hops = integer_param(params, "max_hops", 2, maximum=8)
    detail_limit = {"minimal": 10, "full": 200}.get(DetailLevel.from_params(params), 50)
    page_limit = int(params.get("response_limit", params.get("page_limit", detail_limit)))
    limit = max(1, min(_limit_param(params, 50), page_limit, 500))
    edge_limit = integer_param(params, "max_edges", 200, maximum=2000)
    token_budget = integer_param(params, "token_budget", 4000)
    include_source = params.get("include_source") is True
    include_evidence = params.get("include_evidence") is True
    evidence_omitted = 0
    evidence_returned = 0
    source_char_limit = integer_param(params, "source_char_limit", 2000, maximum=10000)
    source_omitted_for_budget = 0
    used_tokens = 0
    reasons: set[str] = set()
    if len(seeds) > limit:
        reasons.add("node_limit")
    queue: deque[tuple[NodeId, int, dict[str, Any] | None]] = deque(
        (seed, 0, None) for seed in seeds[:limit]
    )
    traversal = ContextTraversal([seed.value for seed in seeds[:limit]], limit, mode, direction)
    selected: set[NodeId] = set()
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def cost(record: dict[str, Any]) -> int:
        return (len(json.dumps(record, ensure_ascii=True)) + 3) // 4

    while queue:
        node_id, depth, connecting = queue.popleft()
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
        connecting_evidence = connecting.pop("flow_evidence", None) if connecting is not None else None
        connection_key = (connecting["source"], connecting["target"], connecting["kind"]) if connecting is not None else None
        connection_tokens = cost(connecting) if connecting is not None and connection_key not in seen_edges else 0
        if connecting is not None and edge_limit and len(edges) >= edge_limit:
            reasons.add("edge_limit")
            connection_tokens = 0
        if edge_limit == 0:
            connection_tokens = 0
        tokens = cost(record)
        if used_tokens + tokens + connection_tokens > token_budget:
            reasons.add("token_budget")
            continue
        if include_source and node.source_text is not None:
            text = node.source_text
            candidate = {**record, "source_text": "", "source_truncated": bool(text)}
            remaining = token_budget - used_tokens - connection_tokens
            if (node_id in seeds and max_hops > 0 and edge_limit > 0 and limit > 1
                    and (next(iter(graph.out_neighbors(node_id)), None) is not None
                         or next(iter(graph.in_neighbors(node_id)), None) is not None)):
                remaining = min(remaining, max(tokens, token_budget // 2))
            # ASCII JSON has one byte per output character. Each input
            # character adds at least one byte, even before escaping.
            empty_size = len(json.dumps(candidate, ensure_ascii=True))
            available = 4 * remaining - empty_size
            if available >= 0:
                upper = min(len(text), source_char_limit)
                low, high = 0, min(upper, available)
                # Try the entire possible prefix first. Only search when
                # escaping or the extra byte in "false" pushes it over budget.
                probe = high
                best_cost = (empty_size + 3) // 4
                while low < high:
                    candidate["source_text"] = text[:probe]
                    candidate["source_truncated"] = probe < len(text)
                    probe_cost = cost(candidate)
                    if probe_cost <= remaining:
                        low, best_cost = probe, probe_cost
                    else:
                        high = probe - 1
                    probe = (low + high + 1) // 2
                candidate["source_text"] = text[:low]
                candidate["source_truncated"] = low < len(text)
                record = candidate
                tokens = best_cost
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
        if connection_tokens:
            assert connecting is not None and connection_key is not None
            if isinstance(connecting_evidence, dict):
                enriched = {**connecting, "flow_evidence": connecting_evidence}
                extra = cost(enriched) - connection_tokens
                if used_tokens + connection_tokens + extra <= token_budget:
                    connecting = enriched
                    connection_tokens += extra
                    evidence_returned += 1
                else:
                    evidence_omitted += 1
                    reasons.add("evidence_budget")
            edges.append(connecting)
            seen_edges.add(connection_key)
            used_tokens += connection_tokens
        # Bare-name call/type placeholders are shared syntax, not resolved dependencies.
        # Explicitly targeting one remains a way to inspect its potential callers.
        if placeholder_boundary or (depth >= max_hops and not report_hop_truncation):
            continue
        neighbors, truncated = traversal.expand(
            graph, node_id, depth >= max_hops, edge_kinds, node_filter,
        )
        if truncated:
            reasons.add("max_hops" if depth >= max_hops else "node_limit")
        for neighbor_id, candidate_node, traversed_edge, is_outgoing in neighbors:
            edge_source, edge_target = node.qualified_name, candidate_node.qualified_name
            if not is_outgoing:
                edge_source, edge_target = edge_target, edge_source
            connecting_record: dict[str, Any] = {
                "source": edge_source, "target": edge_target, "kind": traversed_edge.kind.value,
            }
            if include_evidence and isinstance(traversed_edge.properties.get("flow_evidence"), dict):
                connecting_record["flow_evidence"] = traversed_edge.properties["flow_evidence"]
            queue.append((NodeId(neighbor_id), depth + 1, connecting_record))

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
        "mode": mode,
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
