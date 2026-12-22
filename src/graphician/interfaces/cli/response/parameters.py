"""Shared parameter readers for structured tool responses."""

from typing import Any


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
    return int(params.get("limit", default))


def _required_str(params: dict[str, Any], key: str) -> str:
    val = params.get(key)
    if not isinstance(val, str):
        raise ValueError(f"missing string param '{key}'")
    return val


def _base_param(params: dict[str, Any]) -> str:
    return params.get("base", "HEAD~1")
