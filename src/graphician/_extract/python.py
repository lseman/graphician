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
from graphician.core.graph import Graph, scope_key
from graphician.core.id import NodeId
from graphician.core.node import Node, NodeKind

# Import the Rust extension
from . import HAS_RUST
from .extractors import _parse_properties

if HAS_RUST:
    from . import extract_data_flow as _rust_extract_data_flow
    from . import extract_python_file as _rust_extract_single
    from . import extract_python_files as _rust_extract_parallel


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

    Uses the Rust-accelerated extraction if available, falling back to
    the Python implementation otherwise.

    Args:
        path: Path to the Python source file.
        graph: The graph to add nodes and edges to.
        file_qn: Optional qualified name for the file node.
        source_path: Optional path to use for source_uri.
    """
    if not HAS_RUST:
        # Fallback to Python implementation
        from graphician.extraction.languages.parsers.python import (
            extract_file as _python_extract,
        )
        _python_extract(path, graph, file_qn=file_qn, source_path=source_path)
        return

    with open(path, "rb") as f:
        raw = f.read()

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
        _add_node(
            graph, kind_map.get(node["kind"], NodeKind.FUNCTION), node["qualified_name"],
            Path(uri) if uri else None, max(0, node["line_start"] - 1),
            max(0, node["line_end"] - 1), node.get("source_text"),
            _parse_properties(node.get("properties", {})),
        )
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

    Uses the Rust-accelerated parallel extraction if available, falling back to
    sequential Python extraction otherwise.

    Args:
        paths: List of paths to Python source files.
        graph: The graph to add nodes and edges to.
        file_qns: Optional mapping of path to qualified name for each file.
        source_paths: Optional mapping of path to source path for source_uri.
    """
    if not HAS_RUST or len(paths) < 2:
        # Fallback: use single-file extraction for 0-1 files or no Rust
        for path in paths:
            extract_python_file(
                path,
                graph,
                file_qn=file_qns.get(path) if file_qns else None,
                source_path=source_paths.get(path) if source_paths else None,
            )
        return

    file_data = []
    for path in paths:
        record_path = source_paths.get(path, path) if source_paths else path
        qname = file_qns.get(path) if file_qns else None
        file_data.append({"path": str(record_path), "source": path.read_bytes(),
                          "file_qn": qname or f"file::{record_path}"})
    result = _rust_extract_parallel(file_data)
    expected = {(record["path"], record["file_qn"]) for record in file_data}
    actual = {(node.get("source_uri"), node["qualified_name"])
              for node in result.get("nodes", []) if node["kind"] == "file"}
    if actual != expected:
        # Older extensions ignore the optional file_qn field. Preserve the
        # requested identities through the single-file API before mutating.
        for path, record in zip(paths, file_data, strict=True):
            extract_python_file(path, graph, file_qn=str(record["file_qn"]),
                                source_path=Path(str(record["path"])))
        return
    _apply_python_result(result, graph)


def extract_data_flow(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str] | None = None,
    source_path: str = "",
) -> int:
    """Extract data flow edges using the dialect-appropriate analyzer.

    Python source uses the shared syntax-aware entity-flow analyzer, including
    in native-enabled builds. Other dialects retain the native implementation
    when available.

    Args:
        graph: The graph to add data flow edges to.
        function_id: The ID of the function/method node.
        source_text: The source code of the function body.
        params: Optional list of parameter names. If None, auto-extracted.
        source_path: Logical source path; its extension selects Python semantics.

    Returns:
        Number of data flow edges added.
    """
    if not HAS_RUST or Path(source_path).suffix.lower() == ".py":
        # Keep Python binding, branch, and scope semantics identical across
        # build backends; the older native routine is a textual heuristic.
        from graphician.extraction.data_flow import (
            extract_data_flow as _python_extract,
        )
        edges = _python_extract(graph, function_id, source_text, params, source_path=source_path)
        return len(edges)

    # Call the Rust data flow extraction
    result = _rust_extract_data_flow(
        source_text=source_text,
        function_id=function_id.value,
        params=params,
    )

    # Create variable nodes and emit DataFlow edges
    count = 0
    for edge_data in result.get("edges", []):
        flow_type = edge_data.get("flow_type", "")
        source_kind = edge_data.get("source_kind", "")
        source_name = edge_data.get("source_name", "")
        target_name = edge_data.get("target_name", "")
        source_text_line = edge_data.get("source_text", "")

        # Determine source and target QNs
        if flow_type in ("param_flow", "return_flow"):
            # Return edges may originate directly from the function when the
            # returned expression is not one of its parameters.
            source_id = (
                function_id
                if source_kind == "function"
                else _ensure_param_node(graph, function_id, source_name, source_text_line)
            )
            if flow_type == "return_flow":
                target_id = _ensure_return_node(graph, function_id, source_text_line)
            else:
                target_id = _ensure_var_node(
                    graph, function_id, target_name, source_text_line
                )
        elif flow_type == "assignment":
            # For assignment flow, function -> var
            source_id = function_id
            target_id = _ensure_var_node(
                graph, function_id, target_name, source_text_line
            )
        else:
            continue

        if (
            source_id is not None
            and target_id is not None
            and not any(
                neighbor == target_id and edge.kind == EdgeKind.DATA_FLOW
                for neighbor, edge in graph.out_neighbors(source_id)
            )
        ):
            graph.add_edge(source_id, target_id, Edge.extracted(EdgeKind.DATA_FLOW))
            count += 1

    return count


def _ensure_param_node(
    graph: Graph,
    function_id: NodeId,
    param_name: str,
    source_line: str,
) -> NodeId | None:
    """Ensure a parameter variable node exists."""
    qn = f"param::{scope_key(graph, function_id)}::{param_name}"
    existing = graph.find_by_qname(qn)
    if existing is not None:
        return existing
    node = Node(
        kind=NodeKind.VARIABLE,
        name=param_name,
        qualified_name=qn,
    ).with_property("function_id", scope_key(graph, function_id))
    if source_line:
        node = node.with_source_text(source_line)
    graph.add_node(node)
    return graph.find_by_qname(qn)


def _ensure_return_node(
    graph: Graph,
    function_id: NodeId,
    source_line: str,
) -> NodeId | None:
    """Ensure a return value node exists."""
    qn = f"return::{scope_key(graph, function_id)}"
    existing = graph.find_by_qname(qn)
    if existing is not None:
        return existing
    node = Node(
        kind=NodeKind.VARIABLE,
        name="return_value",
        qualified_name=qn,
    ).with_property("function_id", scope_key(graph, function_id))
    if source_line:
        node = node.with_source_text(source_line)
    graph.add_node(node)
    return graph.find_by_qname(qn)


def _ensure_var_node(
    graph: Graph,
    function_id: NodeId,
    var_name: str,
    source_line: str,
) -> NodeId | None:
    """Ensure a variable node exists."""
    qn = f"var::{scope_key(graph, function_id)}::{var_name}"
    existing = graph.find_by_qname(qn)
    if existing is not None:
        return existing
    node = Node(
        kind=NodeKind.VARIABLE,
        name=var_name,
        qualified_name=qn,
    ).with_property("function_id", scope_key(graph, function_id))
    if source_line:
        node = node.with_source_text(source_line)
    graph.add_node(node)
    return graph.find_by_qname(qn)
