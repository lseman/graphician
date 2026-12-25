"""Context pack: token-budgeted diverse source bundle.

Combines ranked search seeds with non-ambiguous one-hop calls and test edges.
Selection penalizes repeated files and kinds, avoids overlapping source ranges,
and fits whole-line excerpts to a serialized-record budget. Response envelope
fields are excluded from that budget.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from ..core.edge import Confidence, EdgeKind
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind
from .source_excerpts import fit_excerpt, minimum_excerpt_tokens, record_tokens

if TYPE_CHECKING:
    from ..persistence.store import GraphStore


@dataclass
class ContextItem:
    """A single item in a context pack."""
    qualified_name: str
    kind: str
    name: str
    source_uri: str | None
    content: str
    evidence: list[str] = field(default_factory=list)
    token_count: int = 0
    line_start: int | None = None
    line_end: int | None = None
    source_truncated: bool = False
    priority: float = 0.0

    def record(self) -> dict[str, Any]:
        """The exact record charged against the context budget."""
        return {key: getattr(self, key) for key in (
            "qualified_name", "kind", "name", "source_uri", "content", "evidence",
            "token_count", "line_start", "line_end", "source_truncated",
        )}


def build_context_pack(
    graph: Graph,
    query: str,
    intent: str = "implementation",
    token_budget: int = 2400,
    max_items: int = 20,
    *,
    store: GraphStore | None = None,
) -> dict[str, Any]:
    """Retrieve line-addressed source excerpts under a serialized-record budget.

    All search seeds are admitted before bounded one-hop expansion. Only
    non-ambiguous calls and explicit test edges contribute relationship evidence.
    Source comes from the indexed snapshot; no arbitrary filesystem reads occur.
    """
    from .search import hybrid_search

    if token_budget < 0 or max_items < 0:
        raise ValueError("token_budget and max_items must be non-negative")
    if token_budget > 32000 or max_items > 100:
        raise ValueError("token_budget must be <= 32000 and max_items <= 100")
    expanded: dict[str, ContextItem] = {}

    def add(nid: NodeId, evidence: str, priority: float) -> None:
        node = graph.node(nid)
        if (node is None or not node.source_text or not node.source_uri
                or node.source_uri == "." or node.properties.get("is_stub")
                or node.properties.get("_stub") or node.kind is NodeKind.VARIABLE):
            return
        existing = expanded.get(node.qualified_name)
        if existing:
            if evidence not in existing.evidence:
                existing.evidence.append(evidence)
            existing.priority = max(existing.priority, priority)
            return
        start = node.line_start if node.line_start and node.line_start > 0 else None
        content = node.source_text
        lines = content.splitlines(keepends=True)
        end = start + len(lines) - 1 if start is not None and lines else None
        truncated = bool(node.line_end and end is not None and end < node.line_end)
        # Indexed source can end at an extractor character cap, mid-line.
        # Do not label that fragment as a complete source line.
        if truncated and lines and not lines[-1].endswith(("\n", "\r")):
            lines.pop()
            content = "".join(lines)
            end = start + len(lines) - 1 if start is not None and lines else None
        if not content:
            return
        expanded[node.qualified_name] = ContextItem(
            qualified_name=node.qualified_name, kind=node.kind.value, name=node.name,
            source_uri=node.source_uri, content=content, evidence=[evidence],
            line_start=start, line_end=end,
            source_truncated=truncated,
            priority=priority,
        )

    from .search.graph_ranking import preserve_file_slots, rerank
    from .search.vocabulary import _extract_query_identifiers

    seeds = hybrid_search(graph, query, intent=intent, limit=20, store=store)["results"]
    descriptive = len(query.split()) > 1 and len(_extract_query_identifiers(query)) > 1
    if descriptive and len({seed["source_uri"] for seed in seeds}) < len(seeds):
        seeds = preserve_file_slots(seeds, rerank(graph, seeds, 0.15))
    for rank, seed in enumerate(seeds, 1):
        nid = graph.find_by_qname(seed["qualified_name"])
        if nid is not None:
            add(nid, "search_match", 100.0 / rank)
    # Search candidates cannot be displaced by the first seed's neighborhood.
    for rank, seed in enumerate(seeds[:5], 1):
        nid = graph.find_by_qname(seed["qualified_name"])
        if nid is None:
            continue
        for direction, neighbors in (("in", graph.in_neighbors(nid)),
                                     ("out", graph.out_neighbors(nid))):
            accepted = 0
            for other, edge in neighbors:
                if edge.confidence == Confidence.AMBIGUOUS:
                    continue
                if edge.kind not in (EdgeKind.CALLS, EdgeKind.TESTED_BY):
                    continue
                relation = f"{direction}:{edge.kind.value}:{seed['qualified_name']}"
                add(other, relation, 1.0 / rank)
                accepted += 1
                if accepted >= 20:
                    break

    selected = _select_diverse(expanded, query, token_budget, max_items, share_budget=descriptive)
    result: dict[str, Any] = {
        "context_pack": [item.record() for item in selected],
        "total_tokens": sum(item.token_count for item in selected),
        "total_items": len(selected), "budget": token_budget,
        "token_estimator": "Per-record ASCII JSON bytes / 4 rounded up; envelope excluded",
        "token_budget_scope": "context_pack records, including metadata and token_count",
        "source_scope": "indexed snapshot; line ranges identify returned content",
    }
    if not seeds:
        result["note"] = "No relevant symbols found"
    elif not selected:
        result["note"] = "No source excerpts fit the budget"
    return result


def _get_node_content(graph: Graph, nid: NodeId) -> str:
    """Extract content for a node."""
    node = graph.node(nid)
    if node is None:
        return ""

    parts = [f"# {node.kind.value}: {node.qualified_name}"]

    if node.source_text:
        parts.append(node.source_text)
    elif node.source_uri and node.line_start and node.line_end:
        # Would read from file in production
        parts.append(f"[{node.source_uri}:{node.line_start}-{node.line_end}]")

    return "\n".join(parts)


def _select_diverse(
    items: dict[str, ContextItem],
    query: str,
    token_budget: int,
    max_items: int,
    *, share_budget: bool = False,
) -> list[ContextItem]:
    """Select source excerpts, charging metadata and avoiding overlapping ranges."""
    selected: list[ContextItem] = []
    remaining = dict(items)
    used_files: set[str] = set()
    used_kinds: set[str] = set()
    used_tokens = 0
    # Substring matches in the name and qualified name are cheap. Bound
    # content matching by 1 and term coverage by its maximum weight (3+2+1).
    query_lower = query.lower()
    relevance = {
        name: item.priority + 7.0 + 3 * (query_lower in item.name.lower())
        + 2 * (query_lower in item.qualified_name.lower())
        for name, item in remaining.items()
    }
    scored: set[str] = set()
    # Leave room for several distinct candidates on descriptive queries.
    # A single long source line may still use the full remaining allowance.
    slots = min(5, len(items), max_items)
    allowance = max(480, token_budget // slots) if share_budget and slots > 1 else token_budget
    if allowance < token_budget:
        # Avoid shortening any excerpt if all candidates already fit.
        total = 0
        for candidate in items.values():
            total += record_tokens(candidate.record()) + 1
            if total > token_budget:
                break
        else:
            allowance = token_budget
    while remaining and len(selected) < max_items:
        item = max(remaining.values(), key=lambda candidate:
            relevance[candidate.qualified_name]
            * _compute_diversity_penalty(candidate, used_files, used_kinds))
        available = token_budget - used_tokens
        name = item.qualified_name
        if name not in scored:
            if minimum_excerpt_tokens(item.record()) > available:
                del remaining[name]
                continue
            relevance[name] = item.priority + _compute_relevance(item, query)
            scored.add(name)
            # Reconsider the leader against all remaining upper bounds.
            continue
        del remaining[name]
        record = fit_excerpt(item.record(), query, min(allowance, available))
        if record is None and allowance < available:
            record = fit_excerpt(item.record(), query, available)
        if record is None:
            continue
        if any(record["source_uri"] == previous.source_uri
               and record["line_start"] is not None and previous.line_start is not None
               and previous.line_end is not None
               and record["line_start"] <= previous.line_end
               and previous.line_start <= record["line_end"] for previous in selected):
            continue
        fitted = replace(item, **{key: record[key] for key in (
            "content", "line_start", "line_end", "source_truncated", "token_count",
        )})
        selected.append(fitted)
        used_tokens += fitted.token_count
        used_files.add(fitted.source_uri or fitted.qualified_name)
        used_kinds.add(fitted.kind)
    return selected


def _compute_relevance(item: ContextItem, query: str) -> float:
    """Compute relevance score for an item."""
    score = 0.0
    query_lower = query.lower()

    if query_lower in item.name.lower():
        score += 3.0
    if query_lower in item.qualified_name.lower():
        score += 2.0
    if query_lower in item.content.lower():
        score += 1.0

    from .search.vocabulary import _extract_query_identifiers, _normalize_identifier

    terms = set(_extract_query_identifiers(_normalize_identifier(query)))
    if len(terms) > 1:
        for weight, text in ((3, item.name), (2, item.qualified_name), (1, item.content)):
            words = set(_extract_query_identifiers(_normalize_identifier(text)))
            score += weight * len(terms & words) / len(terms)

    return score


def _compute_diversity_penalty(
    item: ContextItem,
    used_files: set[str],
    used_kinds: set[str],
) -> float:
    """Compute diversity penalty (1.0 = no penalty, <1.0 = penalized)."""
    file_key = item.source_uri or item.qualified_name.rsplit("::", 1)[0]
    penalty = 1.0

    if file_key in used_files:
        penalty *= 0.5
    if item.kind in used_kinds:
        penalty *= 0.8

    return penalty


def _count_tokens(text: str) -> int:
    """Rough token count: ~4 chars per token."""
    return max(1, len(text) // 4)
