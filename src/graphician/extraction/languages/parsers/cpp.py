"""C++ source extraction.

Emits nodes for:
- `Function` (function declarations and definitions)
- `Method` (functions inside class bodies)
- `Class` (class/struct declarations)
- `Module` (namespace declarations, include targets)

Emits edges for:
- `Defines` from parent → child
- `Inherits` from class → base classes
- `Imports` from file → include target
- `Calls` from function → callee
"""

from __future__ import annotations

from pathlib import Path

import tree_sitter as ts
import tree_sitter_cpp

from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.id import NodeId
from graphician.core.node import NodeKind

# Import shared utilities from base.py
from .base import _add_node, _children, _parse_quality, _text


def _emit_calls(
    node: ts.Node,
    source: str,
    graph: Graph,
    caller_id: NodeId,
) -> None:
    """Walk node tree and emit call edges."""
    stack = _children(node)
    while stack:
        child = stack.pop()
        if child.type == "lambda_expression":
            captures = child.child_by_field_name("captures")
            if captures is not None:
                stack.append(captures)
            continue
        if child.type in {"class_specifier", "struct_specifier", "function_definition"}:
            continue
        if child.type == "call_expression" or child.type == "new_expression":
            _emit_call_expr(child, source, graph, caller_id)
        stack.extend(_children(child))


def _emit_call_expr(
    node: ts.Node,
    source: str,
    graph: Graph,
    caller_id: NodeId,
) -> None:
    """Emit a call edge from a call_expression node."""
    func_node = node.child_by_field_name("function")
    if func_node is None:
        func_node = node.children[0] if node.children else None
    if func_node is None:
        return

    qualifiers: list[str] = []
    while func_node is not None:
        if func_node.type == "parenthesized_expression":
            func_node = func_node.named_child(0)
        elif func_node.type in {"template_function", "template_method"}:
            func_node = func_node.child_by_field_name("name")
        elif func_node.type == "qualified_identifier":
            scope_node = func_node.child_by_field_name("scope")
            if scope_node is not None:
                qualifiers.append(_text(scope_node))
            func_node = func_node.child_by_field_name("name")
        else:
            break
    if func_node is None:
        return
    name = None
    receiver = "::".join(qualifiers) or None
    if func_node.type in {"identifier", "field_identifier"}:
        name = _text(func_node)
    elif func_node.type == "field_expression":
        field = func_node.child_by_field_name("field")
        while field is not None and field.type in {"template_method", "template_function"}:
            field = field.child_by_field_name("name")
        if field is not None:
            name = _text(field)
        argument = func_node.child_by_field_name("argument")
        if argument is not None:
            receiver = _text(argument)

    if name:
        callee_qn = f"call::{name}"
        callee_id = _add_node(graph, NodeKind.FUNCTION, callee_qn, None, 0, 0)
        edge = Edge.ambiguous(EdgeKind.CALLS)
        if receiver:
            edge = edge.with_property("call_receiver", receiver)
        graph.add_edge(caller_id, callee_id, edge)


def extract_file(
    path: Path, graph: Graph, *, file_qn: str | None = None, source_path: Path | None = None
) -> None:
    """Parse a C++ source file and emit nodes/edges into the graph."""
    with open(path, "rb") as f:
        raw = f.read()
    source = raw.decode("utf-8", errors="replace")

    language = ts.Language(tree_sitter_cpp.language())
    parser = ts.Parser(language)
    tree = parser.parse(raw)
    root = tree.root_node

    record_path = source_path if source_path is not None else path
    file_qn = file_qn or path.stem
    file_id = _add_node(graph, NodeKind.FILE, file_qn, record_path, 0, raw.count(b"\n"), source, props=_parse_quality(root))

    # Includes remain file dependencies even inside conditional blocks.
    pending = [root]
    while pending:
        child = pending.pop()
        if child.type in {"include", "preproc_include"}:
            _handle_include(child, source, graph, file_id)
        else:
            pending.extend(_children(child))

    # Walk top-level definitions
    _walk_body(root, source, graph, file_qn, record_path, file_id, [])


def _walk_body(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Walk a body and emit definitions."""
    for child in _children(node):
        if child.type in {"preproc_if", "preproc_ifdef", "preproc_elif", "preproc_else",
                          "template_declaration", "field_declaration"}:
            _walk_body(child, source, graph, file_qn, path, parent_id, scope)
        elif child.type == "namespace_definition":
            _handle_namespace(child, source, graph, file_qn, path, parent_id, scope)
        elif child.type == "class_specifier":
            _handle_class(child, source, graph, file_qn, path, parent_id, scope)
        elif child.type == "struct_specifier":
            _handle_struct(child, source, graph, file_qn, path, parent_id, scope)
        elif child.type == "function_definition":
            owner = graph.node(parent_id)
            _handle_function(child, source, graph, file_qn, path, parent_id, scope,
                             owner is not None and owner.kind is NodeKind.CLASS)
        elif child.type == "declaration":
            _handle_declaration(child, source, graph, file_qn, path, parent_id, scope)


def _handle_include(node: ts.Node, source: str, graph: Graph, file_id: NodeId) -> None:
    """Handle #include directives."""
    for child in _children(node):
        if child.type in {"string_literal", "system_lib_string"}:
            include_path = _text(child).strip('"<>')
            mod_qn = f"include::{include_path}"
            mod_id = _add_node(graph, NodeKind.MODULE, mod_qn, None, 0, 0)
            graph.add_edge(file_id, mod_id, Edge.extracted(EdgeKind.IMPORTS))


def _handle_namespace(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle namespace definitions."""
    name_node = node.child_by_field_name("name")
    # Anonymous namespace if there's no name node.
    name = "__anon" if not name_node else _text(name_node)

    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"
    mod_qn = qn

    mod_id = _add_node(graph, NodeKind.MODULE, mod_qn, path,
                       node.start_point.row, node.end_point.row,
                       _text(node))
    graph.add_edge(parent_id, mod_id, Edge.extracted(EdgeKind.DEFINES))

    # Walk namespace body
    body = node.child_by_field_name("body")
    if body:
        _walk_body(body, source, graph, file_qn, path, mod_id, child_scope)


def _handle_class(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle a class declaration."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    class_id = _add_node(graph, NodeKind.CLASS, qn, path,
                         node.start_point.row, node.end_point.row,
                         _text(node))
    graph.add_edge(parent_id, class_id, Edge.extracted(EdgeKind.DEFINES))

    # Handle inheritance (base classes)
    _handle_bases(node, source, graph, class_id)

    # Walk class body
    body = node.child_by_field_name("body")
    if body:
        _walk_class_body(body, source, graph, file_qn, path, class_id, child_scope)


def _handle_struct(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle a struct declaration (same as class for our purposes)."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    struct_id = _add_node(graph, NodeKind.CLASS, qn, path,
                          node.start_point.row, node.end_point.row,
                          _text(node))
    graph.add_edge(parent_id, struct_id, Edge.extracted(EdgeKind.DEFINES))

    # Handle inheritance
    _handle_bases(node, source, graph, struct_id)

    # Walk struct body
    body = node.child_by_field_name("body")
    if body:
        _walk_class_body(body, source, graph, file_qn, path, struct_id, child_scope)


def _handle_bases(
    node: ts.Node,
    source: str,
    graph: Graph,
    class_id: NodeId,
) -> None:
    """Handle base class inheritance."""
    for child in _children(node):
        if child.type == "base_class_clause":
            for base in _children(child):
                if base.type == "base_specifier":
                    type_node = base.child_by_field_name("type")
                    if type_node:
                        base_name = _text(type_node)
                        base_qn = f"type::{base_name}"
                        base_id = _add_node(graph, NodeKind.CLASS, base_qn, Path(""), 0, 0)
                        graph.add_edge(class_id, base_id, Edge.extracted(EdgeKind.INHERITS))
                    # Handle access specifier (public/protected/private)
                    for c in _children(base):
                        if c.type in ("public", "protected", "private"):
                            pass  # Access specifier — just note it


def _walk_class_body(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Walk a class body and emit methods and fields."""
    _walk_body(node, source, graph, file_qn, path, parent_id, scope)


def _handle_function(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
    is_method: bool,
) -> None:
    """Handle a function definition."""
    name_node = node.child_by_field_name("declarator")
    while name_node is not None and name_node.type in {
        "function_declarator", "pointer_declarator", "reference_declarator",
        "parenthesized_declarator", "attributed_declarator",
    }:
        nested = name_node.child_by_field_name("declarator")
        if nested is None and name_node.type in {"reference_declarator", "parenthesized_declarator"}:
            nested = name_node.named_child(0)
        if nested is None:
            break
        name_node = nested
    if name_node is None:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    kind = NodeKind.METHOD if is_method else NodeKind.FUNCTION
    fn_id = _add_node(graph, kind, qn, path,
                      node.start_point.row, node.end_point.row,
                      _text(node))
    graph.add_edge(parent_id, fn_id, Edge.extracted(EdgeKind.DEFINES))

    # Walk function body for calls
    body = node.child_by_field_name("body")
    if body:
        _emit_calls(body, source, graph, fn_id)
        _walk_body(body, source, graph, file_qn, path, fn_id, child_scope)


def _handle_declaration(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle a declaration — could be a variable, type alias, or function decl."""
    for child in _children(node):
        if child.type == "init_declarator":
            name_node = child.child_by_field_name("name")
            if name_node:
                name = _text(name_node)
                child_scope = [*scope, name]
                qn = f"{file_qn}::{'::'.join(child_scope)}"
                var_id = _add_node(graph, NodeKind.VARIABLE, qn, path,
                          node.start_point.row, node.end_point.row)
                graph.add_edge(parent_id, var_id, Edge.extracted(EdgeKind.DEFINES))
        elif child.type == "function_definition":
            _handle_function(child, source, graph, file_qn, path, parent_id, scope, False)
