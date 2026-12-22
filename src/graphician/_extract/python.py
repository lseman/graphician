"""Python wrapper for Rust-accelerated extraction.

This module provides a drop-in replacement for the Python AST walker
that uses the Rust tree-sitter bindings for significantly faster parsing.

Usage:
    from graphician._extract.python import extract_python_file
    # Same signature as graphician.extraction.languages.parsers.python.extract_file
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.id import NodeId
from graphician.core.node import Node, NodeKind
from graphician.core.source import source_bytes

# Import the Rust extension
from . import extract_python_file as _rust_extract_single
from . import extract_python_files as _rust_extract_parallel
from .extractors import _parse_properties


def _add_node(
    graph: Graph,
    kind: NodeKind,
    qn: str,
    path: Path | None,
    line_start: int,
    line_end: int,
    source_text: str | None = None,
    props: dict[str, Any] | None = None,
) -> NodeId:
    """Add a node to the graph, deduplicating by qualified_name."""
    existing = graph.find_by_qname(qn)
    if existing is not None:
        previous = graph.node(existing)
        if not (previous is not None and props and props.get("is_declaration") is False
                and previous.properties.get("is_declaration") is True):
            return existing
    node = Node.new(kind, qn)
    if path is not None:
        node = node.with_source(str(path), line_start + 1, line_end + 1)
    if source_text is not None:
        node = node.with_source_text(source_text)
    if props:
        for k, v in props.items():
            node = node.with_property(k, v)
    graph.add_node(node)
    result = graph.find_by_qname(qn)
    assert result is not None, f"Node not found after add: {qn}"
    return result


def extract_python_file(
    path: Path,
    graph: Graph,
    *,
    file_qn: str | None = None,
    source_path: Path | None = None,
) -> None:
    """Parse a Python source file and emit nodes/edges into the graph.

    Uses the required bundled Rust extractor.

    Args:
        path: Path to the Python source file.
        graph: The graph to add nodes and edges to.
        file_qn: Optional qualified name for the file node.
        source_path: Optional path to use for source_uri.
    """

    raw = source_bytes(path)

    record_path = source_path if source_path is not None else path
    qname = file_qn or f"file::{record_path.stem}"
    result = _rust_extract_single(raw, file_path=str(record_path), file_qn=qname)
    _apply_python_result(result, graph)


def _apply_python_result(result: dict[str, Any], graph: Graph) -> None:
    """Normalize single and parallel native results through one adapter."""
    kind_map = {kind.value: kind for kind in (
        NodeKind.FILE, NodeKind.FUNCTION, NodeKind.CLASS, NodeKind.METHOD,
        NodeKind.TRAIT, NodeKind.TYPE, NodeKind.MODULE,
    )}
    for node in result.get("nodes", []):
        uri = node.get("source_uri")
        node_id = _add_node(graph, kind_map.get(node["kind"], NodeKind.FUNCTION), node["qualified_name"],
                           Path(uri) if uri else None, max(0, node["line_start"] - 1),
                           max(0, node["line_end"] - 1), node.get("source_text"),
                           _parse_properties(node.get("properties", {})))
        record = graph.node(node_id)
        assert record is not None
        record.name = node["name"]
    for record in result.get("edges", []):
        source = graph.find_by_qname(record["src_qn"])
        target = graph.find_by_qname(record["dst_qn"])
        if source is None or target is None:
            continue
        if record["kind"] in {"defines", "imports", "inherits", "member_of"}:
            edge = Edge.extracted(EdgeKind(record["kind"]))
            edge.properties.update(_parse_properties(record.get("properties", {})))
            graph.add_edge(source, target, edge)
    for call in result.get("calls", []):
        caller = graph.find_by_qname(call["caller_qn"])
        if caller is None:
            continue
        callee = _add_node(graph, NodeKind.FUNCTION, call["callee_qn"], None, 0, 0,
                           props={"dialect": "python", "role": "call_placeholder"})
        edge = Edge.ambiguous(EdgeKind.CALLS)
        if call.get("receiver"):
            edge.properties["call_receiver"] = call["receiver"]
        if call.get("shadowed_bindings"):
            edge.properties["call_shadowed_bindings"] = call["shadowed_bindings"]
        graph.add_edge(caller, callee, edge)
    from graphician.extraction.languages.parsers.python_bindings import apply_python_bindings
    for node in result.get("nodes", []):
        if node["kind"] == "file" and node.get("source_uri"):
            apply_python_bindings(graph, node["qualified_name"], node.get("source_text") or "", node["source_uri"])


def extract_python_files(
    paths: list[Path],
    graph: Graph,
    *,
    file_qns: dict[Path, str] | None = None,
    source_paths: dict[Path, Path] | None = None,
) -> None:
    """Parse multiple Python source files in parallel and emit nodes/edges into the graph.

    Uses the required bundled parallel Rust extractor.

    Args:
        paths: List of paths to Python source files.
        graph: The graph to add nodes and edges to.
        file_qns: Optional mapping of path to qualified name for each file.
        source_paths: Optional mapping of path to source path for source_uri.
    """

    file_data = []
    for path in paths:
        record_path = source_paths.get(path, path) if source_paths else path
        qname = file_qns.get(path) if file_qns else None
        file_data.append({"path": str(record_path), "source": source_bytes(path),
                          "file_qn": qname or f"file::{record_path}"})
    result = _rust_extract_parallel(file_data)
    expected = {(record["path"], record["file_qn"]) for record in file_data}
    actual = {(node.get("source_uri"), node["qualified_name"])
              for node in result.get("nodes", []) if node["kind"] == "file"}
    if actual != expected:
        raise RuntimeError("Native extension returned incorrect file identities; rebuild the extension")
    _apply_python_result(result, graph)


def extract_data_flow(graph: Graph, function_id: NodeId, source_text: str,
                      params: list[str] | None = None, *, source_path: str = "") -> int:
    """Extract structured entity flow for supported Python/Rust/JS/TS/Java dialects."""
    from graphician.extraction.data_flow import extract_data_flow as extract_structured
    if Path(source_path).suffix.lower() not in {".py", ".rs", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".java"}:
        raise ValueError("Structured data-flow extraction requires a supported source_path")
    return len(extract_structured(graph, function_id, source_text, params, source_path=source_path))
