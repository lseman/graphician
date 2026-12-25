"""Edge kinds, confidence, and Edge dataclass.

Edge kinds split into:
- Structural: defines, calls, imports, inherits, implements, data_flow,
  reads_writes, tested_by, member_of, entry_of, depends_on
- Semantic: mentions, describes, similar_to, rationale_for
- Cross-modal: illustrates, documented_by
"""

from __future__ import annotations

import enum
import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, SupportsIndex
from weakref import ref

if TYPE_CHECKING:
    from .graph import Graph


class EdgeKind(enum.StrEnum):
    """Type of relationship between two nodes."""
    # Structural
    DEFINES = "defines"
    CALLS = "calls"
    IMPORTS = "imports"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    DATA_FLOW = "data_flow"
    READS_WRITES = "reads_writes"
    TESTED_BY = "tested_by"
    MEMBER_OF = "member_of"
    ENTRY_OF = "entry_of"
    DEPENDS_ON = "depends_on"
    # Semantic
    MENTIONS = "mentions"
    DESCRIBES = "describes"
    SIMILAR_TO = "similar_to"
    RATIONALE_FOR = "rationale_for"
    # Cross-modal
    ILLUSTRATES = "illustrates"
    DOCUMENTED_BY = "documented_by"


class Confidence(enum.StrEnum):
    """Confidence level for an edge."""
    EXTRACTED = "extracted"
    INFERRED = "inferred"
    AMBIGUOUS = "ambiguous"

    def score(self) -> float:
        if self == Confidence.EXTRACTED:
            return 1.0
        return 0.0


class _ScoreProperties(dict[str, Any]):
    """Notify the owning edge when a dictionary edit changes its score."""
    __slots__ = ("_owner_ref",)

    def __init__(self, values=(), owner: Edge | None = None):
        super().__init__(values)
        self._owner_ref = ref(owner) if owner is not None else None

    def _before(self) -> float:
        owner = self._owner_ref() if self._owner_ref is not None else None
        return owner.score() if owner is not None else 0.0

    def _changed(self, before: float) -> None:
        owner = self._owner_ref() if self._owner_ref is not None else None
        if owner is not None and owner.score() != before:
            owner._invalidate_native_snapshots()

    def __setitem__(self, key: str, value: Any) -> None:
        before = self._before()
        super().__setitem__(key, value)
        self._changed(before)

    def __delitem__(self, key: str) -> None:
        before = self._before()
        super().__delitem__(key)
        self._changed(before)

    def update(self, *args: Any, **kwargs: Any) -> None:
        before = self._before()
        try:
            super().update(*args, **kwargs)
        finally:
            self._changed(before)

    def clear(self) -> None:
        before = self._before()
        super().clear()
        self._changed(before)

    def pop(self, key: str, *default: Any) -> Any:
        before = self._before()
        result = super().pop(key, *default)
        self._changed(before)
        return result

    def popitem(self) -> tuple[str, Any]:
        before = self._before()
        result = super().popitem()
        self._changed(before)
        return result

    def setdefault(self, key: str, default: Any = None) -> Any:
        before = self._before()
        result = super().setdefault(key, default)
        self._changed(before)
        return result

    def __or__(self, other: Any) -> Any:
        return super().__or__(other)

    def __ior__(self, other: Any) -> Any:
        self.update(other)
        return self

    def __reduce_ex__(self, protocol: SupportsIndex):
        return dict, (dict(self),)


@dataclass
class Edge:
    """A typed relationship between two nodes."""
    kind: EdgeKind
    confidence: Confidence = Confidence.EXTRACTED
    properties: dict[str, Any] = field(default_factory=dict)
    valid_from: str | None = None
    valid_to: str | None = None

    def score(self) -> float:
        """Effective evidence confidence; malformed or unscored inference is zero."""
        if self.confidence == Confidence.EXTRACTED:
            return 1.0
        if self.confidence != Confidence.INFERRED:
            return 0.0
        score = self.properties.get("score", 0.0)
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            return 0.0
        return float(score) if 0 <= score <= 1 and math.isfinite(score) else 0.0

    def _wrap_properties(self) -> None:
        properties = self.__dict__.get("properties")
        if self.confidence == Confidence.INFERRED and isinstance(properties, dict):
            owned = isinstance(properties, _ScoreProperties) and properties._owner_ref is not None and properties._owner_ref() is self
            if not owned:
                self.__dict__["properties"] = _ScoreProperties(properties, self)

    def __setattr__(self, name: str, value: Any) -> None:
        if name not in self.__dict__:
            # First assignment, during construction: nothing to invalidate.
            object.__setattr__(self, name, value)
            if name in {"properties", "confidence"}:
                self._wrap_properties()
            return
        previous = self.__dict__.get(name)
        previous_score = self.score() if name == "properties" and previous is not None else None
        object.__setattr__(self, name, value)
        if name in {"properties", "confidence"}:
            self._wrap_properties()
        changed_score = previous_score is not None and previous_score != self.score()
        changed_class = name in {"kind", "confidence"} and previous is not None and previous != value
        if changed_score or changed_class:
            self._invalidate_native_snapshots()

    def _invalidate_native_snapshots(self) -> None:
        # Bookkeeping stays outside dataclass fields and serialized evidence.
        for owner_ref, edge_id in self.__dict__.get("_native_watchers", ()):
            owner = owner_ref()
            if owner is None:
                continue
            record = owner._edges.get(edge_id)
            if record is not None and record[2] is self:
                owner._invalidate_native_snapshot()

    def _watch_native_snapshot(self, graph: Graph, edge_id: int) -> None:
        watchers = self.__dict__.setdefault("_native_watchers", [])
        # One representative ID per graph suffices: a structural edit already
        # invalidates its snapshot, and the next build refreshes this ID.
        for index, (owner_ref, _) in enumerate(watchers):
            if owner_ref() is graph:
                watchers[index] = (owner_ref, edge_id)
                return
        watchers[:] = [(owner_ref, eid) for owner_ref, eid in watchers if owner_ref() is not None]
        watchers.append((ref(graph), edge_id))

    def __getstate__(self) -> dict[str, Any]:
        # Copies and persisted edges must not retain another graph's observers.
        state = {key: value for key, value in self.__dict__.items() if key != "_native_watchers"}
        state["properties"] = dict(self.properties)
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        self._wrap_properties()

    @staticmethod
    def restored(kind: EdgeKind, confidence: Confidence, properties: dict[str, Any],
                 valid_from: str | None, valid_to: str | None) -> Edge:
        """Build a stored edge without the change tracking of attribute assignment."""
        edge = object.__new__(Edge)
        edge.__dict__.update(kind=kind, confidence=confidence, properties=properties,
                             valid_from=valid_from, valid_to=valid_to)
        if confidence is Confidence.INFERRED:
            edge.__dict__["properties"] = _ScoreProperties(properties, edge)
        return edge

    @staticmethod
    def extracted(kind: EdgeKind) -> Edge:
        return Edge(kind=kind, confidence=Confidence.EXTRACTED)

    @staticmethod
    def inferred(kind: EdgeKind, score: float) -> Edge:
        return Edge(kind=kind, confidence=Confidence.INFERRED, properties={"score": score})

    @staticmethod
    def ambiguous(kind: EdgeKind) -> Edge:
        return Edge(kind=kind, confidence=Confidence.AMBIGUOUS)

    def with_property(self, key: str, value: Any) -> Edge:
        self.properties[key] = value
        return self
