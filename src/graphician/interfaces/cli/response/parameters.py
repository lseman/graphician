"""Shared parameter readers for structured tool responses."""

from typing import Any

from ....core.graph import Graph
from ....core.id import NodeId


def integer_param(
    params: dict[str, Any],
    name: str,
    default: int,
    *,
    minimum: int = 0,
    maximum: int = 32000,
) -> int:
    value = params.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer in {minimum}..{maximum}")
    return value


def _limit_param(params: dict[str, Any], default: int = 50) -> int:
    return max(0, int(params.get("limit", default)))


def _required_str(params: dict[str, Any], key: str) -> str:
    val = params.get(key)
    if not isinstance(val, str):
        raise ValueError(f"missing string param '{key}'")
    return val


def _base_param(params: dict[str, Any]) -> str:
    return params.get("base", "HEAD~1")


def resolve_target(graph: Graph, target: str, *, unique: bool = False) -> NodeId | None:
    """Resolve an exact qname, integer ID, or symbol name in graph order."""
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
    return matches[0] if matches and (not unique or len(matches) == 1) else None
