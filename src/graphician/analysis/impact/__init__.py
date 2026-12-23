"""Bounded impact analysis: reverse graph walk from a seed symbol."""

from __future__ import annotations

from .engine import find_impact
from .types import ImpactHit, ImpactQuery, ImpactResult

__all__ = [
    "ImpactHit",
    "ImpactQuery",
    "ImpactResult",
    "find_impact",
]
