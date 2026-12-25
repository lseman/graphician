"""Select exact, query-relevant source lines under a serialized record budget."""

from __future__ import annotations

import json
import math
from collections import Counter
from typing import Any

from .search.vocabulary import _extract_query_identifiers, _normalize_identifier


def record_tokens(record: dict[str, Any]) -> int:
    """Count the actual default-JSON representation, including escaped newlines."""
    return math.ceil(len(json.dumps(record, ensure_ascii=True)) / 4)


def _charged(record: dict[str, Any]) -> dict[str, Any]:
    result = {**record, "token_count": 0}
    while (count := record_tokens(result)) != result["token_count"]:
        result["token_count"] = count
    return result


def _best_window(matches: list[set[str]], width: int) -> int:
    """Prefer distinct query terms, then denser matches, then the earliest window."""
    frequencies = Counter(term for terms in matches for term in terms)
    weights = {term: 1 / (1 + math.log1p(count)) for term, count in frequencies.items()}
    active = Counter(term for terms in matches[:width] for term in terms)
    coverage = sum(weights[term] for term in active)
    density = sum(active.values())
    best_score = (round(coverage, 12), density)
    best_start = 0
    for start in range(1, len(matches) - width + 1):
        for term in matches[start - 1]:
            active[term] -= 1
            density -= 1
            if not active[term]:
                coverage -= weights[term]
        for term in matches[start + width - 1]:
            if not active[term]:
                coverage += weights[term]
            active[term] += 1
            density += 1
        score = (round(coverage, 12), density)
        if score > best_score:
            best_score, best_start = score, start
    return best_start


def minimum_excerpt_tokens(record: dict[str, Any]) -> int:
    """Lower bound with empty content and the shortest possible offsets."""
    return record_tokens({**record, "content": "", "token_count": 0, "line_start": 0,
                          "line_end": 0, "source_truncated": True})


def fit_excerpt(record: dict[str, Any], query: str, budget: int) -> dict[str, Any] | None:
    """Return a complete record or a whole-line window; never chop a long line.

    Oversized items use windows of at most 80 lines, shrinking by halves. A
    single line that cannot fit is omitted rather than misrepresented as complete.
    Line offsets refer to the indexed source, and truncation is always explicit.
    """
    if budget <= 0 or not record.get("content"):
        return None
    if minimum_excerpt_tokens(record) > budget:
        return None
    full = _charged(record)
    if full["token_count"] <= budget:
        return full
    lines = record["content"].splitlines(keepends=True)
    terms = set(_extract_query_identifiers(_normalize_identifier(query)))
    matches = [terms.intersection(_extract_query_identifiers(_normalize_identifier(line)))
               for line in lines]
    width = min(80, len(lines))
    while width:
        start = _best_window(matches, width)
        first = record.get("line_start")
        excerpt = _charged({
            **record, "content": "".join(lines[start:start + width]),
            "line_start": first + start if first is not None else None,
            "line_end": first + start + width - 1 if first is not None else None,
            "source_truncated": True,
        })
        if excerpt["token_count"] <= budget:
            return excerpt
        width //= 2
    return None
