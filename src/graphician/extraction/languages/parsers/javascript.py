"""JavaScript source extraction.

Emits: Function, Method, Class, Module, Type, File
Edges: Defines, Inherits, Imports, Calls
"""

from __future__ import annotations

from pathlib import Path

import tree_sitter as ts
import tree_sitter_javascript

from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.id import NodeId
from graphician.core.node import NodeKind

# Import shared utilities from base.py
from .base import _add_node, _child_by_name, _children, _parse_quality, _text
from .javascript_bindings import (
    declaration_import,
    exported_locals,
    exported_names,
    leading_comments,
    literal,
    scope_bindings,
    statement_import,
)


def _emit_call(
    graph: Graph,
    caller_id: NodeId,
    name: str,
    scope: str | None = None,
    receiver: str | None = None,
) -> None:
    callee_qn = f"call::{name}"
    callee_id = _add_node(graph, NodeKind.FUNCTION, callee_qn, Path(""), 0, 0)
    edge = Edge.ambiguous(EdgeKind.CALLS)
    if scope:
        edge.properties["call_scope"] = scope
    if receiver:
        edge.properties["call_receiver"] = receiver
    graph.add_edge(caller_id, callee_id, edge)


def _call_target_name(node: ts.Node, source: bytes) -> tuple[str, str | None] | None:
    if node.type == "identifier":
        return (_text(node, source), None)
    if node.type in ("property_identifier", "field_identifier"):
        return (_text(node, source), None)
    if node.type in ("scoped_identifier", "scoped_type_identifier"):
        text = _text(node, source)
        parts = text.split("::")
        return (parts[-1], "::".join(parts[:-1]) if len(parts) > 1 else None)
    if node.type == "member_expression":
        prop = _child_by_name(node, "property")
        if prop:
            return (_text(prop, source), None)
    if node.type == "field_expression":
        field = _child_by_name(node, "field")
        if field:
            return (_text(field, source), None)
    return None


def _extract_receiver(func_node: ts.Node, source: bytes) -> str | None:
    if func_node.type == "member_expression":
        obj = _child_by_name(func_node, "object")
        if obj:
            return _text(obj, source)
    if func_node.type in ("scoped_identifier", "scoped_type_identifier"):
        text = _text(func_node, source)
        return text.split("::")[0] if "::" in text else None
    return None


def _assignment_name(node: ts.Node, source: bytes) -> str | None:
    """Return a stable name for a statically known assignment target."""
    if node.type in {"identifier", "this", "property_identifier"}:
        return _text(node, source)
    if node.type == "member_expression":
        obj = _child_by_name(node, "object")
        prop = _child_by_name(node, "property")
        owner = _assignment_name(obj, source) if obj is not None else None
        if owner and prop is not None and prop.type == "property_identifier":
            return f"{owner}::{_text(prop, source)}"
    return None


def _immediate_callable(node: ts.Node) -> ts.Node | None:
    while node.type == "parenthesized_expression":
        if len(node.named_children) != 1:
            return None
        node = node.named_children[0]
    return node if node.type in {"function_expression", "arrow_function", "generator_function"} else None


def _emit_assigned_function(
    value: ts.Node, name: str, source: bytes, graph: Graph, file_qn: str,
    path: Path, parent_id: NodeId,
) -> None:
    qname = f"{file_qn}::{name}"
    kind = NodeKind.METHOD if "::" in name else NodeKind.FUNCTION
    fn_id = _add_node(graph, kind, qname, path, value.start_point.row,
                      value.end_point.row, _text(value, source),
                      {"leading_comments": leading_comments(value),
                       "lexical_this": value.type == "arrow_function",
                       "exported_names": exported_names(value, name, module_scope=bool(
                          (parent := graph.node(parent_id)) and parent.kind is NodeKind.FILE))})
    graph.add_edge(parent_id, fn_id, Edge.extracted(EdgeKind.DEFINES))
    declared = _child_by_name(value, "name")
    if declared is not None:
        fn_node = graph.node(fn_id)
        assert fn_node is not None
        graph.add_node(fn_node.with_property("declared_name", _text(declared, source)))
    _walk(value, source, graph, qname, path, fn_id, False, False)


def _walk(
    node: ts.Node, source: bytes, graph: Graph, file_qn: str, path: Path,
    parent_id: NodeId, parent_is_class: bool, parent_is_method: bool,
) -> None:
    """Walk one lexical scope, recursing into separately owned callable scopes."""
    stack = _children(node)
    owner_node = graph.node(parent_id)
    if owner_node is not None:
        graph.add_node(owner_node.with_property("local_bindings", scope_bindings(node, source)))
        graph.add_node(owner_node.with_property("reassigned_bindings", scope_bindings(node, source, assignments_only=True)))
    callable_types = {"arrow_function", "function_expression", "generator_function"}
    immediate_calls = []
    while stack:
        child = stack.pop()
        if child.type in {"function_declaration", "generator_function_declaration", "method_definition"}:
            name_node = _child_by_name(child, "name")
            if name_node is None:
                continue
            name = _text(name_node, source)
            qname = f"{file_qn}::{name}"
            kind = NodeKind.METHOD if child.type == "method_definition" else NodeKind.FUNCTION
            fn_id = _add_node(graph, kind, qname, path, child.start_point.row,
                              child.end_point.row, _text(child, source),
                              {"leading_comments": leading_comments(child),
                               "exported_names": exported_names(child, name, module_scope=False)})
            graph.add_edge(parent_id, fn_id, Edge.extracted(EdgeKind.DEFINES))
            _walk(child, source, graph, qname, path, fn_id, False, False)
            continue
        if child.type in callable_types:
            position = child.start_point
            _emit_assigned_function(child, f"callback_{position.row + 1}_{position.column + 1}",
                                    source, graph, file_qn, path, parent_id)
            continue
        if child.type in {"class_declaration", "class", "class_expression"}:
            name_node = _child_by_name(child, "name")
            name = (_text(name_node, source) if name_node is not None
                    else f"class_{child.start_point.row + 1}_{child.start_point.column + 1}")
            qname = f"{file_qn}::{name}"
            class_id = _add_node(graph, NodeKind.CLASS, qname, path, child.start_point.row,
                                 child.end_point.row, _text(child, source),
                                 {"leading_comments": leading_comments(child),
                               "exported_names": exported_names(child, name, module_scope=False)})
            graph.add_edge(parent_id, class_id, Edge.extracted(EdgeKind.DEFINES))
            superclass = _child_by_name(child, "superclass")
            if superclass is None:
                heritage = next((item for item in _children(child)
                                 if item.type == "class_heritage"), None)
                if heritage is not None:
                    named = _children(heritage)
                    superclass = named[-1] if named else None
            if superclass is not None:
                super_id = _add_node(graph, NodeKind.CLASS,
                                     f"type::{_text(superclass, source)}", Path(""), 0, 0)
                graph.add_edge(class_id, super_id, Edge.extracted(EdgeKind.INHERITS))
            body = _child_by_name(child, "body")
            if body is not None:
                _walk(body, source, graph, qname, path, class_id, True, False)
            continue
        if child.type == "variable_declarator":
            binding = declaration_import(child, source)
            if binding is not None and owner_node is not None and "require" not in owner_node.properties.get("local_bindings", []):
                module, import_names = binding
                module_id = _add_node(graph, NodeKind.MODULE, f"module::{module}", Path(""), 0, 0)
                edge = Edge.extracted(EdgeKind.IMPORTS)
                edge.properties.update(module_path=module, imported_symbols=import_names)
                graph.add_edge(parent_id, module_id, edge)
            name_node = _child_by_name(child, "name")
            value = _child_by_name(child, "value")
            if (name_node is not None and name_node.type == "identifier"
                    and value is not None and value.type in callable_types):
                _emit_assigned_function(value, _text(name_node, source), source,
                                        graph, file_qn, path, parent_id)
                continue
        if child.type == "assignment_expression":
            value = child
            names: list[str] = []
            while value is not None and value.type == "assignment_expression":
                left = _child_by_name(value, "left")
                assigned_name = _assignment_name(left, source) if left is not None else None
                if assigned_name is not None:
                    names.append(assigned_name)
                value = _child_by_name(value, "right")
            if names and value is not None and value.type in callable_types:
                for name in names:
                    _emit_assigned_function(value, name, source, graph, file_qn, path, parent_id)
                continue
        if child.type in {"import_statement", "export_statement"}:
            if child.type == "export_statement" and owner_node is not None:
                owner_node.properties.setdefault("exported_locals", {}).update(exported_locals(child, source))
            source_node = _child_by_name(child, "source")
            if source_node is not None:
                module = _text(source_node, source).strip().strip('"').strip("'")
                module_id = _add_node(graph, NodeKind.MODULE, f"module::{module}", Path(""), 0, 0)
                edge = Edge.extracted(EdgeKind.IMPORTS)
                binding = statement_import(child, source)
                if binding is not None:
                    if child.type == "export_statement":
                        edge.properties.update(module_path=binding[0], reexported_symbols=binding[1],
                                               reexport_all=any(part.type == "*" for part in child.children))
                    else:
                        edge.properties.update(module_path=binding[0], imported_symbols=binding[1])
                graph.add_edge(parent_id, module_id, edge)
        if child.type == "call_expression":
            function = _child_by_name(child, "function")
            if function is not None:
                if (function.type == "identifier" and _text(function, source) == "require"
                        and owner_node is not None and "require" not in owner_node.properties.get("local_bindings", [])):
                    arguments = child.child_by_field_name("arguments")
                    required_module = (literal(arguments.named_children[0], source)
                              if arguments is not None and len(arguments.named_children) == 1 else None)
                    if required_module is not None:
                        module_id = _add_node(graph, NodeKind.MODULE, f"module::{required_module}", Path(""), 0, 0)
                        if not any(dst == module_id and edge.kind is EdgeKind.IMPORTS
                                   for dst, edge in graph.out_neighbors(parent_id)):
                            edge = Edge.extracted(EdgeKind.IMPORTS)
                            edge.properties.update(module_path=required_module, imported_symbols={})
                            graph.add_edge(parent_id, module_id, edge)
                    stack.extend(_children(child))
                    continue
                immediate = _immediate_callable(function)
                if immediate is not None:
                    position = immediate.start_point
                    immediate_calls.append(f"{file_qn}::callback_{position.row + 1}_{position.column + 1}")
                elif target := _call_target_name(function, source):
                    name, scope = target
                    _emit_call(graph, parent_id, name, scope, _extract_receiver(function, source))
        stack.extend(_children(child))
    for qname in immediate_calls:
        callee = graph.find_by_qname(qname)
        if callee is not None:
            graph.add_edge(parent_id, callee, Edge.extracted(EdgeKind.CALLS))


def extract_file(
    path: Path, graph: Graph, *, file_qn: str | None = None, source_path: Path | None = None
) -> None:
    with open(path, "rb") as f:
        raw = f.read()
    source = raw

    lang_ptr = tree_sitter_javascript.language()
    language = ts.Language(lang_ptr)
    parser = ts.Parser(language)
    tree = parser.parse(raw)
    root = tree.root_node

    record_path = source_path if source_path is not None else path
    file_qn = file_qn or path.stem
    file_id = _add_node(graph, NodeKind.FILE, file_qn, record_path, 0, source.count(b"\n"), source, _parse_quality(root))
    _walk(root, source, graph, file_qn, record_path, file_id, False, False)
