"""Review operations: context, traverse, counterfactual, suggested questions.

Mirrors the Rust ``reviews.rs`` module.
"""

from __future__ import annotations

import json
import logging
from collections import deque
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _record_tokens(record: dict[str, Any]) -> int:
    return (len(json.dumps(record, ensure_ascii=True).encode("utf-8")) + 3) // 4


def review_context_json(
    graph, base: str, max_lines_per_file: int = 200, token_budget: int = 1600, *,
    analysis: dict[str, Any] | None = None, limit: int = 25,
) -> dict[str, Any]:
    """Return changed-range snippets; the budget covers serialized snippet records."""
    from .temporal import detect_changes_json

    if token_budget < 0 or max_lines_per_file < 1 or limit < 1:
        raise ValueError("Invalid review limits")
    if analysis is None:
        analysis = detect_changes_json(graph, base)
    files = list(dict.fromkeys([
        *analysis.get("changed_files", []),
        *(item["source_uri"] for item in analysis.get("impacted", []) if item.get("source_uri")),
    ]))
    root = Path(analysis["repository_root"]) if analysis.get("repository_root") else None
    snippets: list[dict[str, Any]] = []
    used = 0
    omitted = []
    reasons = set()
    for relative in files:
        if len(snippets) >= limit:
            reasons.add("result_limit")
            break
        if root is None:
            omitted.append(relative)
            continue
        path = (root / relative).resolve()
        if not path.is_relative_to(root):
            omitted.append(relative)
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
        except OSError:
            omitted.append(relative)
            continue
        ranges = [h for h in analysis.get("changed_ranges", []) if h["file"] == relative]
        anchors = sorted({max(1, h["line_start"]) for h in ranges}) or [1]
        # Give each changed hunk a window instead of always reading the file header.
        per_window = max(1, max_lines_per_file // len(anchors))
        selected: set[int] = set()
        for anchor in anchors:
            start = max(0, min(anchor - 1, max(0, len(lines) - 1)) - min(3, per_window // 4))
            selected.update(range(start, min(len(lines), start + per_window)))
        positions = sorted(selected)[:max_lines_per_file]
        record = {"path": relative, "changed_ranges": ranges,
                  "snippet": "", "source_truncated": len(positions) < len(lines)}
        # Include each line with its original number. Binary search a prefix to
        # account for all JSON escaping and metadata, including the first record.
        text = "".join(f"{i + 1}: {lines[i]}" for i in positions)
        low, high = 0, len(text)
        while low < high:
            middle = (low + high + 1) // 2
            candidate = {**record, "snippet": text[:middle],
                         "source_truncated": middle < len(text) or record["source_truncated"]}
            if used + _record_tokens(candidate) <= token_budget:
                low = middle
            else:
                high = middle - 1
        record["snippet"] = text[:low]
        record["source_truncated"] = low < len(text) or record["source_truncated"]
        if low < len(text):
            reasons.add("token_budget")
        if (not low and text) or used + _record_tokens(record) > token_budget:
            omitted.append(relative)
            reasons.add("token_budget")
            continue
        used += _record_tokens(record)
        snippets.append(record)
    return {
        "operation": "review_context", "base": base, "token_budget": token_budget,
        "used_tokens": used, "token_budget_scope": "snippet_records", "analysis": analysis,
        "analysis_state": analysis["analysis_state"], "mapping_precision": analysis["mapping_precision"],
        **({"error": analysis["error"]} if "error" in analysis else {}),
        "snippets": snippets, "omitted_files": omitted,
        "truncated": bool(reasons), "truncation_reasons": sorted(reasons),
    }


def traverse_json(
    graph,
    target: str,
    direction: str = "both",
    max_depth: int = 3,
    token_budget: int = 1200,
    *, limit: int = 50,
) -> dict[str, Any]:
    """Traverse graph relationships from a target with a token budget.

    Args:
        graph: The code graph.
        target: Qualified name or node ID to start from.
        direction: "in", "out", or "both".
        max_depth: Max BFS depth.
        token_budget: Max tokens for traversal output.

    Returns:
        Traversal nodes with depth, degrees, etc.
    """
    if direction not in {"in", "out", "both"}:
        raise ValueError("direction must be in, out, or both")
    if not 0 <= max_depth <= 8 or token_budget < 0 or not 1 <= limit <= 500:
        raise ValueError("Invalid traversal limits")
    # Resolve target to node ID
    seed = _resolve(graph, target)
    if seed is None:
        return {
            "operation": "traverse",
            "direction": direction,
            "used_tokens": 0,
            "error": f"target not found: {target}",
            "nodes": [],
        }

    queue = deque([(seed, 0)])
    seen = {seed}
    nodes: list[dict[str, Any]] = []
    used = 0

    while queue:
        if len(nodes) >= limit or used >= token_budget:
            break
        node_id, depth = queue.popleft()
        node = graph.node(node_id) if hasattr(graph, "node") else None
        if node is None:
            # Try iterating
            for _, n in graph.nodes():
                if _ids_match(n, node_id):
                    node = n
                    break

        if node:
            item = {
                "depth": depth,
                "qualified_name": node.qualified_name,
                "kind": str(node.kind),
                "source_uri": node.source_uri,
                "in_degree": 0,
                "out_degree": 0,
            }
            # Count degrees
            if hasattr(graph, "in_neighbors"):
                item["in_degree"] = sum(1 for _ in graph.in_neighbors(node_id))
            if hasattr(graph, "out_neighbors"):
                item["out_degree"] = sum(1 for _ in graph.out_neighbors(node_id))

            tokens = _record_tokens(item)
            if used + tokens > token_budget:
                queue.appendleft((node_id, depth))
                break
            used += tokens
            nodes.append(item)

        if depth >= max_depth:
            continue

        # Add neighbors to queue
        neighbors: list[Any] = []
        if direction in ("out", "both") and hasattr(graph, "out_neighbors"):
            neighbors.extend(n for n, _ in graph.out_neighbors(node_id))
        if direction in ("in", "both") and hasattr(graph, "in_neighbors"):
            neighbors.extend(n for n, _ in graph.in_neighbors(node_id))

        for next_id in neighbors:
            if next_id not in seen:
                seen.add(next_id)
                queue.append((next_id, depth + 1))

    return {
        "operation": "traverse",
        "direction": direction,
        "used_tokens": used,
        "token_budget": token_budget,
        "token_budget_scope": "node_records",
        "truncated": bool(queue),
        "nodes": nodes,
    }


def counterfactual_json(
    graph,
    target: str,
    direction: str = "out",
    max_depth: int = 5,
) -> dict[str, Any]:
    """Drop a symbol's edges, rerun BFS, report now-unreachable nodes.

    Args:
        graph: The code graph.
        target: Qualified name or node ID.
        direction: "in", "out", or "both" — which edges to drop.
        max_depth: Max BFS depth for reachability.

    Returns:
        Counterfactual analysis with before/after reachability.
    """
    target_id = _resolve(graph, target)
    if target_id is None:
        return {
            "operation": "counterfactual",
            "target": target,
            "direction": direction,
            "error": f"target not found: {target}",
            "dropped_edges": 0,
            "reachable_before": 0,
            "reachable_after": 0,
            "unreachable_count": 0,
            "now_unreachable": [],
        }

    # Collect edges to drop
    dropped_edge_ids: set = set()
    for edge_id, src, dst, _edge in graph.edges():
        drop = False
        if (direction == "in" and dst == target_id) or (direction == "out" and src == target_id) or (direction == "both" and (src == target_id or dst == target_id)):
            drop = True
        if drop:
            dropped_edge_ids.add(edge_id)

    # BFS from target with all edges
    def _reach(all_edges: list[tuple]) -> set:
        adjacency: dict[Any, list[Any]] = {}
        for _edge_id, src, dst, _edge in all_edges:
            if direction in ("out", "both"):
                adjacency.setdefault(src, []).append(dst)
            if direction in ("in", "both"):
                adjacency.setdefault(dst, []).append(src)
        seen: set = {target_id}
        queue = deque([(target_id, 0)])
        while queue:
            node_id, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for n in adjacency.get(node_id, ()):
                if n not in seen:
                    seen.add(n)
                    queue.append((n, depth + 1))
        return seen

    # All edges
    all_edges = list(graph.edges())
    before = _reach(all_edges)

    # Without dropped edges
    remaining = [edge for edge in all_edges if edge[0] not in dropped_edge_ids]
    after = _reach(remaining)

    lost = sorted(before - after, key=lambda x: str(x))

    # Get names for lost nodes
    now_unreachable = []
    for nid in lost[:50]:
        node = graph.node(nid) if hasattr(graph, "node") else None
        if node is None:
            for _, n in graph.nodes():
                if _ids_match(n, nid):
                    node = n
                    break
        if node:
            now_unreachable.append({
                "qualified_name": node.qualified_name,
                "kind": str(node.kind),
                "source_uri": node.source_uri,
            })

    return {
        "operation": "counterfactual",
        "target": target,
        "direction": direction,
        "dropped_edges": len(dropped_edge_ids),
        "reachable_before": len(before),
        "reachable_after": len(after),
        "unreachable_count": len(lost),
        "now_unreachable": now_unreachable,
    }


def suggested_questions_json(
    analysis: dict[str, Any],
    limit: int = 10,
) -> dict[str, Any]:
    """Generate prioritized review questions from graph analysis.

    Args:
        analysis: Change analysis from detect_changes_json.
        limit: Max questions to return.

    Returns:
        Questions dict with list of suggested questions.
    """
    questions: list[str] = []

    for file in analysis.get("changed_files", []):
        if isinstance(file, str):
            questions.append(
                f"What behavior changed in {file} and is it covered by tests?"
            )

    for hit in analysis.get("impacted", []):
        if isinstance(hit, dict):
            name = hit.get("qualified_name", "")
            if name:
                questions.append(f"Does the change alter assumptions relied on by {name}?")

    questions.append(
        "Are any unresolved calls or large functions involved in this change?"
    )

    return {
        "operation": "suggested_questions",
        "questions": questions[:limit],
    }


def file_snippet(path: str, max_lines: int = 200) -> str:
    """Read file and return lines with line numbers.

    Args:
        path: File path to read.
        max_lines: Max lines to return.

    Returns:
        File content with line numbers, or empty string on error.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        out = []
        for i, line in enumerate(lines[:max_lines]):
            out.append(f"{i + 1:4d}: {line.rstrip()}")
        return "\n".join(out)
    except OSError:
        return ""


# ── Internal helpers ───────────────────────────────────────────────


def _resolve(graph, target: str) -> Any:
    """Resolve a target string to a node ID.

    Tries exact qname match, then name match.
    """
    # Try exact qname
    nid = graph.find_by_qname(target) if hasattr(graph, "find_by_qname") else None
    if nid is not None:
        return nid

    # Try as integer node ID
    try:
        return int(target)
    except (ValueError, TypeError):
        pass

    # Try substring match
    for node_id, node in graph.nodes():
        if node.qualified_name == target or node.name == target:
            return node_id

    return None


def _ids_match(node: Any, node_id: Any) -> bool:
    """Check if a node matches a node ID."""
    if not hasattr(node, "id"):
        return False
    return node.id == node_id
