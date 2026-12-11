"""Persistence utilities for the Graphician code graph.

Shared helper functions for SQLite persistence operations including
time formatting, confidence class names, and graph serialization.
"""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from typing import Any

from ..core.edge import Confidence, Edge, EdgeKind
from ..core.graph import Graph
from ..core.node import Node, NodeKind


def now_iso() -> str:
    """Get current time as ISO string."""
    return datetime.now(UTC).isoformat()


def now_unix() -> int:
    """Get current time as Unix timestamp."""
    return int(datetime.now(UTC).timestamp())


def confidence_class_name(confidence: Confidence) -> str:
    """Get the confidence class string for an Edge."""
    if hasattr(confidence, 'value'):
        return confidence.value
    return str(confidence)


def edge_properties(properties: str | None, confidence: Confidence | str, score: float) -> dict[str, Any]:
    """Recover numeric confidence from canonical rows that predate score properties."""
    parsed = json.loads(properties) if properties else {}
    result = parsed if isinstance(parsed, dict) else {}
    if (confidence not in {Confidence.EXTRACTED, Confidence.AMBIGUOUS} and "score" not in result
            and isinstance(score, (int, float)) and not isinstance(score, bool)
            and 0 < score <= 1 and math.isfinite(score)):
        result["score"] = float(score)
    return result


def graph_to_payload(graph: Graph) -> dict[str, Any]:
    """Serialize a Graph to a JSON-compatible payload dict."""
    nodes = []
    for _, node in graph.nodes():
        nodes.append({
            "kind": node.kind.value,
            "name": node.name,
            "qualified_name": node.qualified_name,
            "source_uri": node.source_uri,
            "line_start": node.line_start,
            "line_end": node.line_end,
            "properties": node.properties,
            "source_text": node.source_text,
            "valid_from": node.valid_from,
            "valid_to": node.valid_to,
        })
    edges = []
    for _, source, target, edge in graph.edges():
        source_node = graph.node(source)
        target_node = graph.node(target)
        if source_node is None or target_node is None:
            continue
        edges.append({
            "source": source_node.qualified_name,
            "target": target_node.qualified_name,
            "kind": edge.kind.value,
            "confidence": edge.confidence.value,
            "properties": edge.properties,
            "valid_from": edge.valid_from,
            "valid_to": edge.valid_to,
        })
    return {"nodes": nodes, "edges": edges}


def graph_from_payload(payload: dict[str, Any], *, search_names: bool = True) -> Graph:
    """Deserialize a JSON-compatible payload dict to a Graph."""
    graph = Graph(search_names=search_names)
    for item in payload.get("nodes", []):
        graph.add_node(Node(
            kind=NodeKind(item["kind"]),
            name=item["name"],
            qualified_name=item["qualified_name"],
            source_uri=item.get("source_uri"),
            line_start=item.get("line_start"),
            line_end=item.get("line_end"),
            properties=item.get("properties", {}),
            source_text=item.get("source_text"),
            valid_from=item.get("valid_from"),
            valid_to=item.get("valid_to"),
        ))
    for item in payload.get("edges", []):
        source = graph.find_by_qname(item["source"])
        target = graph.find_by_qname(item["target"])
        if source is None or target is None:
            continue
        graph.add_edge(source, target, Edge(
            kind=EdgeKind(item["kind"]),
            confidence=Confidence(item["confidence"]),
            properties=item.get("properties", {}),
            valid_from=item.get("valid_from"),
            valid_to=item.get("valid_to"),
        ))
    return graph
