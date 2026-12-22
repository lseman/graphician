"""Structural extraction for Ruby, PHP, C#, Kotlin, Swift and Lua.

Each grammar supplies declarations, lexical call owners and base types. This
does not perform compiler type inference or resolve dynamic receiver dispatch.
"""

from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

import tree_sitter as ts

from graphician.core.source import source_bytes

from ....core.edge import Edge, EdgeKind
from ....core.graph import Graph
from ....core.id import NodeId
from ....core.node import NodeKind
from .base import _add_node, _is_test_name, _parse_quality, _text

GRAMMARS = {
    "ruby": ("tree_sitter_ruby", (".rb", ".rake")),
    "php": ("tree_sitter_php", (".php",)),
    "csharp": ("tree_sitter_c_sharp", (".cs",)),
    "kotlin": ("tree_sitter_kotlin", (".kt", ".kts")),
    "swift": ("tree_sitter_swift", (".swift",)),
    "lua": ("tree_sitter_lua", (".lua",)),
}
_FUNCTIONS = frozenset({
    "method", "singleton_method", "function_definition", "method_declaration",
    "function_declaration", "local_function_statement", "constructor_declaration",
    "local_function_declaration",
})
_CLASSES = frozenset({
    "class", "module", "class_declaration", "interface_declaration",
    "struct_declaration", "enum_declaration", "record_declaration",
    "object_declaration", "protocol_declaration",
})
_NAMESPACES = frozenset({
    "namespace_declaration", "file_scoped_namespace_declaration", "namespace_definition", "package_header",
})
_IMPORTS = frozenset({"import", "import_declaration", "using_directive", "namespace_use_declaration"})
_CALLS = frozenset({
    "call", "function_call_expression", "member_call_expression", "scoped_call_expression",
    "invocation_expression", "call_expression", "function_call",
})
_CLOSURES = frozenset({
    "lambda", "lambda_literal", "lambda_expression", "anonymous_function",
    "anonymous_function_creation_expression", "arrow_function", "closure_expression",
    "function_definition_expression", "function_definition", "block", "do_block",
})
_BASE_CLAUSES = frozenset({
    "superclass", "base_clause", "base_list", "delegation_specifiers", "inheritance_specifier",
})


def make_parser(language: str) -> ts.Parser:
    module = import_module(GRAMMARS[language][0])
    capsule = module.language_php() if language == "php" else module.language()
    return ts.Parser(ts.Language(capsule))


def _name(node: ts.Node) -> str:
    candidate = node.child_by_field_name("name")
    if candidate is None and node.type == "package_header" and node.named_children:
        candidate = node.named_children[0]
    return _text(candidate) if candidate is not None else ""


def _base_names(clause: ts.Node) -> list[str]:
    # Keep qualified/generic names intact rather than emitting their individual
    # type arguments as additional parents.
    if clause.type in {"delegation_specifier", "constructor_invocation"}:
        return _base_names(clause.named_children[0]) if clause.named_children else []
    if clause.type in {"user_type", "identifier", "constant", "name", "qualified_name",
                       "qualified_identifier", "generic_name"}:
        return [_text(clause)]
    return [name for child in clause.named_children for name in _base_names(child)]


def _call_target(node: ts.Node) -> tuple[str, str | None]:
    function = (node.child_by_field_name("function") or node.child_by_field_name("method")
                or node.child_by_field_name("name"))
    if function is None and node.named_children:
        function = node.named_children[0]
    if function is None:
        return "", None
    receiver = node.child_by_field_name("receiver") or node.child_by_field_name("object")
    # C#/Kotlin/Swift navigation expressions expose the receiver and member
    # inside the function expression instead of on the call itself.
    if function.type in {"member_access_expression", "navigation_expression",
                         "dot_index_expression", "method_index_expression"}:
        receiver = (function.child_by_field_name("expression")
                    or function.child_by_field_name("table") or function.named_children[0])
        member = function.child_by_field_name("name") or function.child_by_field_name("field")
        function = member or function.named_children[-1]
    if function.type not in {"identifier", "simple_identifier", "name", "constant",
                             "member_identifier", "navigation_suffix"}:
        return "", None
    return _text(function).lstrip("."), _text(receiver) if receiver is not None else None


def _parameters(node: ts.Node) -> set[str]:
    """Names bound by a signature, excluding its type annotations."""
    names = set()
    for child in node.named_children:
        if child.type in {"parameter", "simple_parameter", "optional_parameter"}:
            name = child.child_by_field_name("name")
            if name is None and child.named_children:
                name = child.named_children[0]
            if name is not None:
                names.add(_text(name).lstrip("$"))
        elif "parameters" in child.type or child.type in {"parameter_list", "block_parameters"}:
            names.update(_parameters(child))
        elif node.type in {"parameters", "method_parameters", "block_parameters"} and child.type == "identifier":
            names.add(_text(child))
    return names


def extract_file(
    path: Path, graph: Graph, *, file_qn: str | None = None, source_path: Path | None = None,
) -> None:
    language = next(name for name, (_, extensions) in GRAMMARS.items()
                    if path.suffix.lower() in extensions)
    raw = source_bytes(path)
    root = make_parser(language).parse(raw).root_node
    record_path = source_path if source_path is not None else path
    file_qn = file_qn or f"file::{record_path}"
    file_id = _add_node(graph, NodeKind.FILE, file_qn, record_path, 0, raw.count(b"\n"),
                        raw.decode("utf-8", errors="replace"),
                        props={"dialect": language, **_parse_quality(root)})
    calls: list[tuple[NodeId, str, str | None]] = []
    bindings: dict[NodeId, set[str]] = {}

    def add_import(module: str) -> None:
        target = _add_node(graph, NodeKind.MODULE, f"module::{module}", None, 0, 0,
                           props={"dialect": language})
        graph.add_edge(file_id, target, Edge.extracted(EdgeKind.IMPORTS)
                       .with_property("module_path", module))

    def walk(node: ts.Node, owner: NodeId, scope: str, shadowed: set[str]) -> None:
        if node.type in _CLASSES | _FUNCTIONS | _NAMESPACES and _name(node):
            name = _name(node)
            if name:
                parent = graph.node(owner)
                kind = (NodeKind.MODULE if node.type in _NAMESPACES or node.type == "module"
                        else NodeKind.CLASS if node.type in _CLASSES
                        else NodeKind.METHOD if parent and parent.kind is NodeKind.CLASS
                        else NodeKind.FUNCTION)
                qname = f"{scope}::{name}"
                props: dict[str, Any] = {"dialect": language}
                if any(part in record_path.stem.lower() for part in ("test", "spec")) or _is_test_name(name):
                    props["is_test"] = True
                definition = _add_node(graph, kind, qname, record_path,
                                       node.start_point.row, node.end_point.row,
                                       _text(node), props=props)
                graph.add_edge(owner, definition, Edge.extracted(EdgeKind.DEFINES))
                owner, scope = definition, qname
                shadowed = shadowed | _parameters(node)
                bindings[owner] = shadowed
                for child in node.named_children:
                    if child.type in _BASE_CLAUSES:
                        for base in _base_names(child):
                            target = _add_node(graph, NodeKind.CLASS, f"type::{base}", None, 0, 0)
                            graph.add_edge(owner, target, Edge.extracted(EdgeKind.INHERITS))
        elif node.type in _CLOSURES and not (
            # C#/Lua ordinary statement blocks are not closures.
            node.type == "block" and language != "ruby"
        ):
            qname = f"{scope}::<lambda@{node.start_point.row + 1}:{node.start_point.column}>"
            closure = _add_node(graph, NodeKind.FUNCTION, qname, record_path,
                                node.start_point.row, node.end_point.row, _text(node),
                                props={"dialect": language, "anonymous": True})
            graph.add_edge(owner, closure, Edge.extracted(EdgeKind.DEFINES))
            owner, scope = closure, qname
            shadowed = shadowed | _parameters(node)
            bindings[owner] = shadowed
        if node.type in _CALLS:
            name, receiver = _call_target(node)
            if name:
                calls.append((owner, name, receiver))
            if name in {"require", "require_relative"} and receiver is None:
                arguments = node.child_by_field_name("arguments")
                if arguments and arguments.named_children:
                    literal = arguments.named_children[0]
                    if literal.type == "string" and all(
                        child.type in {"string_content", "escape_sequence"}
                        for child in literal.named_children
                    ):
                        add_import(_text(literal).strip("\"'"))
        elif node.type in _IMPORTS and node.named_children:
            module = _text(node.named_children[0]).strip(" ;")
            if module:
                add_import(module)
        for child in node.named_children:
            walk(child, owner, scope, shadowed)
            if child.type in _NAMESPACES and child.child_by_field_name("body") is None:
                # Semicolon namespace/package headers apply to following
                # siblings, while braced namespaces retain their own scope.
                name = _name(child)
                next_scope = f"{scope}::{name}"
                namespace_id = graph.find_by_qname(next_scope)
                if namespace_id is not None:
                    owner, scope = namespace_id, next_scope

    walk(root, file_id, file_qn, set())
    for owner, name, receiver in calls:
        # Resolve bare lexical names in this file, nearest scope first. Keep
        # receiver dispatch as explicit evidence for the later resolver.
        node = graph.node(owner)
        assert node is not None
        scope = node.qualified_name
        target = None
        shadowed = bindings.get(owner, set())
        if receiver is None and name not in shadowed:
            while scope.startswith(file_qn):
                target = graph.find_by_qname(f"{scope}::{name}")
                if target is not None or scope == file_qn:
                    break
                scope = scope.rsplit("::", 1)[0]
        if target is not None:
            graph.add_edge(owner, target, Edge.extracted(EdgeKind.CALLS))
        else:
            target = _add_node(graph, NodeKind.FUNCTION, f"call::{name}", None, 0, 0,
                               props={"dialect": language})
            edge = Edge.ambiguous(EdgeKind.CALLS)
            if receiver:
                edge.properties["call_receiver"] = receiver
            if shadowed:
                edge.properties["call_shadowed_bindings"] = sorted(shadowed)
            graph.add_edge(owner, target, edge)
