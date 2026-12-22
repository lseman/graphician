"""Bounded response adapter for the experimental definition-site analyzer."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from ....analysis.python_statement_slice import StatementAnalysisLimitError, statement_slice
from ....core.graph import Graph
from ....core.node import NodeKind


def handle_statement_slice(graph: Graph, params: dict[str, Any]) -> dict[str, Any]:
    from .context import _resolve_node
    from .parameters import _required_str

    target = _required_str(params, "target")
    node_id = _resolve_node(graph, target)
    owner = graph.node(node_id) if node_id is not None else None
    base: dict[str, Any] = {"operation": "statement_slice", "experimental": True,
                            "source_scope": "stored_function_snippet"}
    if (owner is None or owner.kind not in {NodeKind.FUNCTION, NodeKind.METHOD}
            or not owner.source_text or not owner.source_uri
            or Path(owner.source_uri).suffix.lower() != ".py"):
        return {**base, "error": "target must be a Python function/method with stored source"}
    source = owner.source_text
    base.update(target=owner.qualified_name, source_sha256=hashlib.sha256(source.encode()).hexdigest())
    # UTF-8 truncation can drop up to three bytes from the 10KB stored cap.
    # A syntactically valid prefix is not sufficient proof of source completeness.
    missing_lines = (owner.line_start is not None and owner.line_end is not None
                     and source.count("\n") + 1 < owner.line_end - owner.line_start + 1)
    if len(source.encode()) >= 9997 or missing_lines:
        return {**base, "analysis_status": "source_incomplete_or_capped",
                "error": "stored snippet completeness cannot be established; use a complete source snapshot"}
    max_nodes = max(1, min(int(params.get("max_analysis_nodes", 2000)), 5000))
    max_steps = max(1, min(int(params.get("max_analysis_steps", 20000)), 100000))
    try:
        analysis = statement_slice(source, owner.name, max_nodes=max_nodes, max_steps=max_steps,
                                   criterion_line=params.get("criterion_line"),
                                   criterion_parameter=params.get("criterion_parameter"),
                                   criterion_column=params.get("criterion_column"),
                                   direction=params.get("direction", "backward"))
    except StatementAnalysisLimitError as error:
        return {**base, "analysis_status": "budget_exhausted", "error": str(error)}
    except (SyntaxError, ValueError, RecursionError) as error:
        return {**base, "analysis_status": "unavailable", "error": str(error)}
    base.update(analysis_status=analysis["analysis_status"], unsupported=analysis["unsupported"],
                limitations=analysis["limitations"], granularity=analysis["granularity"],
                semantics=analysis["semantics"], criterion=analysis["criterion"],
                direction=analysis["direction"],
                criterion_line=analysis["criterion_line"], criterion_node_ids=analysis["criterion_node_ids"],
                criterion_parameter=analysis["criterion_parameter"],
                criterion_status=analysis["criterion_status"],
                syntactic_return_count=analysis["syntactic_return_count"],
                analyzed_return_count=analysis["analyzed_return_count"],
                criterion_column=analysis["criterion_column"], column_unit=analysis["column_unit"],
                column_scope=analysis["column_scope"], column_end_exclusive=analysis["column_end_exclusive"],
                work_steps=analysis["work_steps"], analysis_node_count=analysis["analysis_node_count"])
    if analysis["unsupported"] and params.get("allow_partial") is not True:
        return {**base, "error": "unsupported constructs; set allow_partial=true to inspect a partial analysis"}

    budget = max(0, min(int(params.get("token_budget", 4000)), 32000))
    limit = max(1, min(int(params.get("limit", 50)),
                       int(params.get("response_limit", params.get("page_limit", 500))), 500))
    edge_limit = max(0, min(int(params.get("max_edges", 200)), 2000))
    char_limit = max(0, min(int(params.get("source_char_limit", 2000)), 2000))
    include_source = params.get("include_source", True) is True
    by_id = {record["id"]: record for record in analysis["nodes"]}
    dependencies: dict[int, list[int]] = defaultdict(list)
    for edge in analysis["edges"]:
        if analysis["direction"] == "forward":
            dependencies[edge["source"]].append(edge["target"])
        else:
            dependencies[edge["target"]].append(edge["source"])
    roots = analysis["criterion_node_ids"]
    queue = deque(roots)
    visited = set(roots)
    selected: set[int] = set()
    records: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    used = 0
    reasons: set[str] = set()
    source_omitted = 0

    def cost(record: dict[str, Any]) -> int:
        return (len(json.dumps(record, ensure_ascii=True).encode()) + 3) // 4

    while queue:
        if len(records) >= limit:
            reasons.add("node_limit")
            break
        index = queue.popleft()
        original = by_id[index]
        record = {key: value for key, value in original.items()
                  if key not in {"source_text", "source_truncated"}}
        tokens = cost(record)
        if used + tokens > budget:
            reasons.add("token_budget")
            break
        if include_source:
            candidate = {**record, "source_text": original["source_text"][:char_limit],
                         "source_truncated": original["source_truncated"]
                         or len(original["source_text"]) > char_limit}
            candidate_cost = cost(candidate)
            if used + candidate_cost <= budget:
                record, tokens = candidate, candidate_cost
                if candidate["source_truncated"]:
                    reasons.add("source_char_limit")
            else:
                source_omitted += 1
                reasons.add("source_budget")
        records.append(record)
        selected.add(index)
        used += tokens
        for dependency in sorted(dependencies[index]):
            if dependency not in visited:
                visited.add(dependency)
                queue.append(dependency)
    for edge in analysis["edges"]:
        if edge["source"] not in selected or edge["target"] not in selected:
            continue
        tokens = cost(edge)
        if len(edges) >= edge_limit or used + tokens > budget:
            reasons.add("edge_limit" if len(edges) >= edge_limit else "token_budget")
            break
        edges.append(edge)
        used += tokens
    return {
        **base, "location_scope": "snippet_relative", "source_uri": owner.source_uri,
        "source_start_line": owner.line_start,
        "nodes": records, "edges": edges, "total_slice_nodes": len(by_id),
        "returned_parameter_names": sorted(record["parameter"] for record in records if record["parameter"] is not None),
        "token_budget": budget, "used_tokens": used, "token_budget_scope": "nodes_and_edges",
        "source_omitted_for_budget": source_omitted,
        "truncated": bool(reasons), "truncation_reasons": sorted(reasons),
    }
