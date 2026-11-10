"""TypeScript source extraction.

Emits nodes for:
- `Function` (function declarations, arrow functions, async functions)
- `Method` (method definitions in classes)
- `Class` (class declarations)
- `Trait` (interface declarations)
- `Module` (import targets)
- `Type` (type aliases, enums)

Emits edges for:
- `Defines` from parent → child
- `Inherits` from class → superclass
- `Implements` from class → interfaces
- `Imports` from file → module
- `Calls` from function → callee
"""

from __future__ import annotations

from pathlib import Path

import tree_sitter as ts
import tree_sitter_typescript

from graphician.core.edge import Edge, EdgeKind
from graphician.core.graph import Graph
from graphician.core.id import NodeId
from graphician.core.node import Node, NodeKind

# Import shared utilities from base.py
from .base import _children, _parse_quality, _text
from .javascript_bindings import (
    exported_locals,
    exported_names,
    leading_comments,
    scope_bindings,
    statement_import,
)


def _add_node(
    graph: Graph,
    kind: NodeKind,
    qn: str,
    path: Path,
    line_start: int,
    line_end: int,
    source: str | None = None,
    props: dict | None = None,
) -> NodeId:
    existing = graph.find_by_qname(qn)
    if existing is not None:
        previous = graph.node(existing)
        if not (props and props.get("is_declaration") is False and previous is not None
                and previous.properties.get("is_declaration") is True):
            return existing
    node = Node.new(kind, qn)
    node = node.with_source(str(path), line_start + 1, line_end + 1)
    if source is not None:
        node = node.with_source_text(source)
    default_props = {"dialect": "typescript"}
    if props:
        default_props.update(props)
    if default_props:
        for k, v in default_props.items():
            node = node.with_property(k, v)
    graph.add_node(node)
    result = graph.find_by_qname(qn)
    assert result is not None, f"Node not found after add: {qn}"
    return result


def _implicit_exports(node: ts.Node, declaration_only: bool) -> bool:
    return declaration_only and not any(
        child.type == "export_statement" and child.child_by_field_name("declaration") is None
        for child in node.named_children)


def _binding_properties(node: ts.Node, name: str) -> dict:
    return {"leading_comments": leading_comments(node),
            "exported_names": exported_names(node, name, module_scope=False),
            "local_bindings": scope_bindings(node, None),
            "reassigned_bindings": scope_bindings(node, None, assignments_only=True)}


def _extract_decorators(node: ts.Node, source: str) -> list[str]:
    """Extract decorator/annotation names from a node."""
    decorators = []
    for child in _children(node):
        if child.type == "decorator":
            for c in _children(child):
                if c.type != "@":
                    decorators.append(_text(c).strip())
        elif child.type == "decorated":
            for c in _children(child):
                if c.type == "decorator":
                    for cc in _children(c):
                        if cc.type != "@":
                            decorators.append(_text(cc).strip())
    return [d for d in decorators if d]


_CALLABLE_VALUES = {"arrow_function", "function_expression", "generator_function"}


def _immediate_callable(node: ts.Node | None) -> ts.Node | None:
    while node is not None and node.type == "parenthesized_expression":
        if len(node.named_children) != 1:
            return None
        node = node.named_children[0]
    return node if node is not None and node.type in _CALLABLE_VALUES else None


def _emit_calls(node: ts.Node, source: str, graph: Graph, caller_id: NodeId,
                file_qn: str, path: Path, scope: list[str],
                declaration_only: bool = False) -> None:
    """Walk one callable scope and emit nested definitions separately."""
    stack = _children(node)
    namespaces = []
    while stack:
        child = stack.pop()
        if child.type == "import_statement":
            _handle_import(child, source, graph, caller_id)
            continue
        if child.type == "export_statement":
            _handle_export(child, source, graph, caller_id)
        if child.type == "ambient_declaration":
            _emit_calls(child, source, graph, caller_id, file_qn, path, scope, True)
            continue
        if child.type == "module":
            continue  # External string-named declarations are not lexical namespaces.
        if child.type == "internal_module":
            namespaces.append(child)
            continue
        if child.type == "function_signature" and declaration_only:
            _handle_function(child, source, graph, file_qn, path, caller_id, scope, False)
            continue
        if child.type == "function_declaration":
            _handle_function(child, source, graph, file_qn, path, caller_id, scope, False)
            continue
        if child.type in {"class_declaration", "abstract_class_declaration"}:
            _handle_class(child, source, graph, file_qn, path, caller_id, scope)
            continue
        if child.type in {"lexical_declaration", "variable_declaration"}:
            _handle_lexical_decl(child, source, graph, file_qn, path, caller_id, scope)
        if child.type == "variable_declarator":
            value = child.child_by_field_name("value")
            if value is not None and value.type in _CALLABLE_VALUES:
                continue  # The owning declaration emitted this callable.
        if child.type in _CALLABLE_VALUES | {"method_definition"}:
            name = f"callback_{child.start_point.row + 1}_{child.start_point.column + 1}"
            _handle_callable_value(child, name, source, graph, file_qn, path, caller_id, scope)
            continue
        if child.type in {"interface_declaration", "type_alias_declaration", "enum_declaration"}:
            handler = {"interface_declaration": _handle_interface,
                       "type_alias_declaration": _handle_type_alias, "enum_declaration": _handle_enum}[child.type]
            handler(child, source, graph, file_qn, path, caller_id, scope)
            continue
        if child.type in {"call_expression", "new_expression"}:
            if declaration_only:
                continue
            function = child.child_by_field_name("function")
            immediate = _immediate_callable(function)
            if immediate is not None:
                name = f"callback_{immediate.start_point.row + 1}_{immediate.start_point.column + 1}"
                target = _handle_callable_value(immediate, name, source, graph, file_qn, path, caller_id, scope)
                graph.add_edge(caller_id, target, Edge.extracted(EdgeKind.CALLS))
                arguments = child.child_by_field_name("arguments")
                if arguments is not None:
                    stack.extend(_children(arguments))
                continue
            _emit_call_expr(child, source, graph, caller_id)
        stack.extend(_children(child))

    # Classes/functions sharing a namespace name retain their runtime kind.
    for namespace in namespaces:
        _handle_namespace(namespace, source, graph, file_qn, path, caller_id, scope, declaration_only)


def _handle_namespace(node: ts.Node, source: str, graph: Graph, file_qn: str,
                      path: Path, parent_id: NodeId, scope: list[str],
                      declaration_only: bool) -> None:
    name = node.child_by_field_name("name")
    body = node.child_by_field_name("body")
    if name is None or body is None or name.type not in {"identifier", "nested_identifier"}:
        return
    child_scope = list(scope)
    parts = _text(name).split(".")
    for index, part in enumerate(parts):
        child_scope.append(part)
        qname = file_qn + "::" + "::".join(child_scope)
        props = _binding_properties(body, part)
        props.update(exported_names=[part] if index else exported_names(node, part, module_scope=False),
                     leading_comments=leading_comments(node))
        props.update(is_namespace=True, is_declaration=declaration_only,
                     implicit_exports=_implicit_exports(body, declaration_only))
        if index + 1 < len(parts):
            props.update(local_bindings=[parts[index + 1]], reassigned_bindings=[],
                         exported_locals={}, implicit_exports=declaration_only)
        namespace = _add_node(graph, NodeKind.MODULE, qname, path, node.start_point.row,
                              node.end_point.row, _text(node), props)
        graph.add_edge(parent_id, namespace, Edge.extracted(EdgeKind.DEFINES))
        parent_id = namespace
    _emit_calls(body, source, graph, parent_id, file_qn, path, child_scope, declaration_only)


def _handle_callable_value(node: ts.Node, name: str, source: str, graph: Graph,
                           file_qn: str, path: Path, parent_id: NodeId, scope: list[str]) -> NodeId:
    child_scope = [*scope, name]
    qname = file_qn + "::" + "::".join(child_scope)
    node_id = _add_node(graph, NodeKind.FUNCTION, qname, path, node.start_point.row,
                        node.end_point.row, _text(node),
                        {**_binding_properties(node, name), "lexical_this": node.type == "arrow_function"})
    graph.add_edge(parent_id, node_id, Edge.extracted(EdgeKind.DEFINES))
    _emit_calls(node, source, graph, node_id, file_qn, path, child_scope)
    return node_id


def _emit_call_expr(
    node: ts.Node,
    source: str,
    graph: Graph,
    caller_id: NodeId,
) -> None:
    """Emit a call edge from a call_expression node."""
    func_node = node.child_by_field_name("function") or node.child_by_field_name("constructor")
    if func_node is None:
        func_node = node.children[0] if node.children else None
    if func_node is None:
        return

    name = None
    receiver = None
    if func_node.type == "identifier" or func_node.type == "property_identifier":
        name = _text(func_node)
    elif func_node.type == "member_expression":
        obj = func_node.child_by_field_name("object")
        if obj:
            receiver = _text(obj)
        prop = func_node.child_by_field_name("property")
        if prop:
            name = _text(prop)
    if name:
        callee_qn = f"call::{name}"
        callee_id = _add_node(graph, NodeKind.FUNCTION, callee_qn, Path(""), 0, 0)
        edge = Edge.ambiguous(EdgeKind.CALLS)
        if receiver:
            edge = edge.with_property("call_receiver", receiver)
        graph.add_edge(caller_id, callee_id, edge)


def extract_file(
    path: Path, graph: Graph, *, file_qn: str | None = None, source_path: Path | None = None
) -> None:
    """Parse a TypeScript source file and emit nodes/edges into the graph."""
    with open(path, "rb") as f:
        raw = f.read()
    source = raw.decode("utf-8", errors="replace")

    record_path = source_path if source_path is not None else path
    lang_ptr = (tree_sitter_typescript.language_tsx()
                if str(record_path).endswith((".tsx", ".jsx"))
                else tree_sitter_typescript.language_typescript())
    language = ts.Language(lang_ptr)
    parser = ts.Parser(language)
    tree = parser.parse(raw)
    root = tree.root_node

    file_qn = file_qn or path.stem
    declaration_only = str(record_path).endswith((".d.ts", ".d.mts", ".d.cts"))
    file_props = _binding_properties(root, record_path.stem)
    file_props.update(_parse_quality(root))
    file_props["implicit_exports"] = _implicit_exports(root, declaration_only) and any(
        child.type in {"import_statement", "export_statement"} for child in root.named_children)
    file_id = _add_node(graph, NodeKind.FILE, file_qn, record_path, 0, raw.count(b"\n"), source, file_props)

    # Walk top-level definitions (includes imports/exports)
    _emit_calls(root, source, graph, file_id, file_qn, record_path, [], declaration_only)


def _handle_import(node: ts.Node, source: str, graph: Graph, file_id: NodeId) -> None:
    """Record value imports separately from type-only bindings."""
    binding = statement_import(node, None)
    if binding is None:
        return
    module, names = binding
    module_id = _add_node(graph, NodeKind.MODULE, "module::" + module, Path(""), 0, 0)
    edge = Edge.extracted(EdgeKind.IMPORTS).with_property("module_path", module)
    edge.properties["imported_symbols"] = names
    type_binding = statement_import(node, None, include_types=True)
    if type_binding is not None and type_binding[1] != names:
        edge.properties["type_imported_symbols"] = type_binding[1]
    graph.add_edge(file_id, module_id, edge)


def _handle_export(node: ts.Node, source: str, graph: Graph, file_id: NodeId) -> None:
    owner = graph.node(file_id)
    if owner is not None:
        owner.properties.setdefault("exported_locals", {}).update(exported_locals(node, None))
        owner.properties.setdefault("type_exported_locals", {}).update(exported_locals(node, None, include_types=True))
    binding = statement_import(node, None)
    if binding is None:
        return
    module, names = binding
    module_id = _add_node(graph, NodeKind.MODULE, "module::" + module, Path(""), 0, 0)
    edge = Edge.extracted(EdgeKind.IMPORTS).with_property("module_path", module)
    edge.properties.update(reexported_symbols=names,
                           reexport_all=any(part.type == "*" for part in node.children)
                           and not any(part.type == "type" for part in node.children))
    type_binding = statement_import(node, None, include_types=True)
    if type_binding is not None and type_binding[1] != names:
        edge.properties["type_reexported_symbols"] = type_binding[1]
    if any(part.type == "*" for part in node.children) and not edge.properties["reexport_all"]:
        edge.properties["type_reexport_all"] = True
    graph.add_edge(file_id, module_id, edge)


def _handle_function(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
    parent_is_class: bool,
) -> None:
    """Handle a function declaration."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    decorators = _extract_decorators(node, source)
    props: dict = _binding_properties(node, name)
    if node.type == "function_signature":
        props["is_declaration"] = True
    if decorators:
        props["decorators"] = decorators

    kind = NodeKind.METHOD if parent_is_class else NodeKind.FUNCTION
    fn_id = _add_node(graph, kind, qn, path,
                      node.start_point.row, node.end_point.row,
                      _text(node), props)
    graph.add_edge(parent_id, fn_id, Edge.extracted(EdgeKind.DEFINES))

    # Walk function body
    body = node.child_by_field_name("body")
    if body:
        _emit_calls(node, source, graph, fn_id, file_qn, path, child_scope)


def _heritage_reference(node: ts.Node | None) -> str | None:
    if node is None:
        return None
    if node.type == "generic_type":
        return _heritage_reference(node.child_by_field_name("name"))
    if node.type in {"identifier", "type_identifier", "nested_type_identifier"}:
        return _text(node)
    if node.type == "member_expression":
        owner = _heritage_reference(node.child_by_field_name("object"))
        member = node.child_by_field_name("property")
        if owner and member is not None and member.type == "property_identifier":
            return owner + "." + _text(member)
    return None


def _emit_heritage(node: ts.Node, graph: Graph, owner: NodeId) -> None:
    for heritage in node.named_children:
        clauses = heritage.named_children if heritage.type == "class_heritage" else [heritage]
        for clause in clauses:
            if clause.type == "extends_clause":
                bases = [clause.child_by_field_name("value")]
                kind = EdgeKind.INHERITS
            elif clause.type in {"implements_clause", "extends_type_clause"}:
                bases = list(clause.named_children)
                kind = EdgeKind.IMPLEMENTS if clause.type == "implements_clause" else EdgeKind.INHERITS
            else:
                continue
            for base in bases:
                name = _heritage_reference(base)
                if name:
                    target = _add_node(graph, NodeKind.CLASS, "type::" + name, Path(""), 0, 0,
                                       props={"dialect": "typescript", "role": "base_class"})
                    graph.add_edge(owner, target, Edge.extracted(kind))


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

    decorators = _extract_decorators(node, source)
    props: dict = _binding_properties(node, name)
    props["is_abstract"] = node.type == "abstract_class_declaration"
    if decorators:
        props["decorators"] = decorators

    class_id = _add_node(graph, NodeKind.CLASS, qn, path,
                         node.start_point.row, node.end_point.row,
                         _text(node), props)
    graph.add_edge(parent_id, class_id, Edge.extracted(EdgeKind.DEFINES))

    _emit_heritage(node, graph, class_id)

    # Walk class body
    body = node.child_by_field_name("body")
    if body:
        _walk_class_body(body, source, graph, file_qn, path, class_id, child_scope)


def _walk_class_body(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Walk a class body and emit methods."""
    for child in _children(node):
        if child.type in {"method_definition", "method_signature", "abstract_method_signature"}:
            _handle_method(child, source, graph, file_qn, path, parent_id, scope)
        elif child.type in {"class_declaration", "abstract_class_declaration"}:
            _handle_class(child, source, graph, file_qn, path, parent_id, scope)


def _handle_method(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle a method definition."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    decorators = _extract_decorators(node, source)
    props: dict = _binding_properties(node, name)
    props["is_declaration"] = node.type in {"method_signature", "abstract_method_signature"}
    props["is_abstract"] = node.type == "abstract_method_signature"
    if decorators:
        props["decorators"] = decorators

    method_id = _add_node(graph, NodeKind.METHOD, qn, path,
                          node.start_point.row, node.end_point.row,
                          _text(node), props)
    graph.add_edge(parent_id, method_id, Edge.extracted(EdgeKind.DEFINES))

    # Walk method body
    body = node.child_by_field_name("body")
    if body:
        _emit_calls(node, source, graph, method_id, file_qn, path, child_scope)


def _handle_interface(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle an interface declaration."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    iface_id = _add_node(graph, NodeKind.TRAIT, qn, path,
                         node.start_point.row, node.end_point.row,
                         _text(node), _binding_properties(node, name))
    graph.add_edge(parent_id, iface_id, Edge.extracted(EdgeKind.DEFINES))

    _emit_heritage(node, graph, iface_id)


def _handle_type_alias(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle a type alias declaration."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    alias_id = _add_node(graph, NodeKind.TYPE, qn, path,
              node.start_point.row, node.end_point.row,
              _text(node), {**_binding_properties(node, name), "role": "type_alias"})
    graph.add_edge(parent_id, alias_id, Edge.extracted(EdgeKind.DEFINES))


def _handle_enum(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle an enum declaration."""
    name_node = node.child_by_field_name("name")
    if not name_node:
        return

    name = _text(name_node)
    child_scope = [*scope, name]
    qn = f"{file_qn}::{'::'.join(child_scope)}"

    enum_id = _add_node(graph, NodeKind.TYPE, qn, path,
                        node.start_point.row, node.end_point.row,
                        _text(node))
    graph.add_edge(parent_id, enum_id, Edge.extracted(EdgeKind.DEFINES))

    # Emit enum members as Variable nodes
    body = node.child_by_field_name("body")
    if body:
        for member in _children(body):
            if member.type == "enum_member":
                member_name = member.child_by_field_name("name")
                if member_name:
                    member_qn = f"{qn}::{_text(member_name)}"
                    member_id = _add_node(graph, NodeKind.VARIABLE, member_qn, path,
                              member.start_point.row, member.end_point.row)
                    graph.add_edge(enum_id, member_id, Edge.extracted(EdgeKind.DEFINES))


def _handle_lexical_decl(
    node: ts.Node,
    source: str,
    graph: Graph,
    file_qn: str,
    path: Path,
    parent_id: NodeId,
    scope: list[str],
) -> None:
    """Handle var/let/const declarations — check for arrow functions."""
    for child in _children(node):
        if child.type == "variable_declarator":
            name_node = child.child_by_field_name("name")
            init = child.child_by_field_name("value")
            if not name_node:
                continue
            name = _text(name_node)
            if init and init.type in _CALLABLE_VALUES:
                _handle_callable_value(init, name, source, graph, file_qn, path, parent_id, scope)
