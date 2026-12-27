"""Convert between stored rows and graph edges."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

from ..core.edge import Confidence, Edge, EdgeKind
from .utils import edge_properties

# Property text that marks results of explicit enrichment commands (jedi,
# spring-di, and rust-analyzer or other compiler evidence).
ENRICHMENTS = ("jedi_enrichment", "spring_di", "compiler_evidence")


@dataclass(frozen=True)
class EdgeIdentity:
    """Unique identity string for an edge (src_qname, dst_qname, kind)."""
    src_qname: str
    dst_qname: str
    kind: EdgeKind

    def to_string(self) -> str:
        return f"{self.src_qname}\x1f{self.dst_qname}\x1f{self.kind.value}"


def edge_identity(src_qname: str, dst_qname: str, kind: EdgeKind) -> EdgeIdentity:
    """Create a unique edge identity string (src_qname, dst_qname, kind)."""
    return EdgeIdentity(src_qname, dst_qname, kind)


def parse_confidence(conf_class: str, confidence: float) -> Confidence:
    """Parse confidence class from DB string to Confidence enum."""
    if conf_class == "extracted":
        return Confidence.EXTRACTED
    elif conf_class == "ambiguous":
        return Confidence.AMBIGUOUS
    else:
        return Confidence.INFERRED


def restored_edges(rows: Iterable[tuple]) -> Iterator[tuple[int, int, Edge]]:
    """Decode edge rows, parsing each distinct flat evidence record once.

    Most edges share a small set of kinds and property strings.
    """
    kinds: dict[str, EdgeKind] = {}
    revisions: dict[str | None, str | None] = {}
    evidence: dict[tuple[str, float, str], tuple[Confidence, dict[str, Any] | None]] = {}
    for source, target, kind_name, conf_class, score, text, valid_from, valid_to in rows:
        kind = kinds.get(kind_name)
        if kind is None:
            kind = kinds[kind_name] = EdgeKind(kind_name)
        key = conf_class, score, text
        known = evidence.get(key)
        if known is None:
            confidence = parse_confidence(conf_class or "extracted", score)
            properties = edge_properties(text, confidence, score)
            nested = any(isinstance(value, (dict, list)) for value in properties.values())
            # Nested evidence is decoded per edge to prevent shared mutable values.
            template = None if nested else properties
            evidence[key] = confidence, template
        else:
            confidence, template = known
            if template is None:
                properties = edge_properties(text, confidence, score)
        if template is not None:
            # Edge.restored wraps inferred properties in its own score dictionary.
            properties = template if confidence is Confidence.INFERRED else template.copy()
        yield source, target, Edge.restored(
            kind, confidence, properties,
            revisions.setdefault(valid_from, valid_from), revisions.setdefault(valid_to, valid_to),
        )
