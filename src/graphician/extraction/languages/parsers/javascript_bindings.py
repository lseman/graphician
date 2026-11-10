"""Static JavaScript import and lexical-binding evidence from the existing AST."""

import tree_sitter as ts

from .base import _text

CALLABLES = {"function_declaration", "function_expression", "arrow_function",
             "generator_function", "generator_function_declaration", "method_definition",
             "method_signature", "abstract_method_signature"}


def literal(node: ts.Node | None, source: bytes | None) -> str | None:
    if node is None or node.type != "string":
        return None
    value = _text(node, source)
    if len(value) < 2 or "\\" in value:
        return None
    return value[1:-1]


def bound_names(node: ts.Node | None, source: bytes | None) -> list[str]:
    if node is None:
        return []
    if node.type in {"identifier", "type_identifier", "shorthand_property_identifier_pattern"}:
        return [_text(node, source)]
    field = {"assignment_pattern": "left", "pair_pattern": "value",
             "required_parameter": "pattern", "optional_parameter": "pattern"}.get(node.type)
    if field:
        return bound_names(node.child_by_field_name(field), source)
    if node.type in {"formal_parameters", "object_pattern", "array_pattern", "rest_pattern"}:
        return [name for child in node.named_children for name in bound_names(child, source)]
    return []


def statement_import(node: ts.Node, source: bytes | None, *, include_types: bool = False) -> tuple[str, dict[str, str]] | None:
    module = literal(node.child_by_field_name("source"), source)
    if module is None:
        return None
    bindings: dict[str, str] = {}
    if not include_types and any(child.type == "type" for child in node.children):
        return module, bindings
    stack = list(node.named_children)
    while stack:
        child = stack.pop()
        if child.type in {"import_specifier", "export_specifier"}:
            if not include_types and any(part.type == "type" for part in child.children):
                continue
            name = child.child_by_field_name("name")
            alias = child.child_by_field_name("alias") or name
            if name is not None and alias is not None:
                bindings[_text(alias, source)] = literal(name, source) or _text(name, source)
        elif child.type in {"namespace_import", "namespace_export"}:
            if child.named_children:
                bindings[_text(child.named_children[-1], source)] = "*"
        elif child.type == "identifier" and child.parent and child.parent.type == "import_clause":
            bindings[_text(child, source)] = "default"
        else:
            stack.extend(child.named_children)
    return module, bindings


def declaration_import(node: ts.Node, source: bytes | None) -> tuple[str, dict[str, str]] | None:
    pattern = node.child_by_field_name("name")
    value = node.child_by_field_name("value")
    original = "*"
    if value is not None and value.type == "member_expression":
        prop = value.child_by_field_name("property")
        if prop is None or prop.type != "property_identifier":
            return None
        original = _text(prop, source)
        value = value.child_by_field_name("object")
    if value is None or value.type != "call_expression":
        return None
    function = value.child_by_field_name("function")
    arguments = value.child_by_field_name("arguments")
    if (function is None or function.type != "identifier" or _text(function, source) != "require"
            or arguments is None or len(arguments.named_children) != 1):
        return None
    module = literal(arguments.named_children[0], source)
    if module is None or pattern is None:
        return None
    if pattern.type == "identifier":
        return module, {_text(pattern, source): original}
    bindings = {}
    if original == "*" and pattern.type == "object_pattern":
        for child in pattern.named_children:
            if child.type == "shorthand_property_identifier_pattern":
                bindings[_text(child, source)] = _text(child, source)
            elif child.type == "pair_pattern":
                key, local = child.child_by_field_name("key"), child.child_by_field_name("value")
                if key is not None and local is not None and local.type == "identifier":
                    bindings[_text(local, source)] = literal(key, source) or _text(key, source)
    return module, bindings


def scope_bindings(node: ts.Node, source: bytes | None, *, assignments_only: bool = False) -> list[str]:
    names = set() if assignments_only else set(bound_names(node.child_by_field_name("parameters"), source))
    if not assignments_only:
        names.update(bound_names(node.child_by_field_name("parameter"), source))
    stack = list(node.named_children)
    while stack:
        child = stack.pop()
        if child.type == "import_statement" and not assignments_only:
            imported = statement_import(child, source, include_types=True)
            if imported:
                names.update(imported[1])
            continue
        if child.type in {"internal_module", "module"}:
            name = child.child_by_field_name("name")
            if not assignments_only and name is not None and name.type in {"identifier", "nested_identifier"}:
                names.add(_text(name, source).split(".")[0])
            continue
        if child.type in CALLABLES | {"class_declaration", "abstract_class_declaration", "class"}:
            if not assignments_only and child.type in {"function_declaration", "generator_function_declaration", "class_declaration", "abstract_class_declaration"}:
                names.update(bound_names(child.child_by_field_name("name"), source))
            continue
        if child.type == "variable_declarator" and not assignments_only:
            names.update(bound_names(child.child_by_field_name("name"), source))
        if child.type == "assignment_expression":
            left = child.child_by_field_name("left")
            if left is not None and left.type == "identifier":
                names.add(_text(left, source))
        stack.extend(child.named_children)
    return sorted(names)


def exported_names(node: ts.Node, name: str, *, module_scope: bool) -> list[str]:
    parent = node.parent
    if parent and parent.type == "variable_declarator":
        parent = parent.parent
        if parent and parent.type in {"lexical_declaration", "variable_declaration"}:
            parent = parent.parent
    while parent and parent.type == "ambient_declaration":
        parent = parent.parent
    if parent and parent.type == "export_statement":
        return ["default"] if any(child.type == "default" for child in parent.children) else [name]
    if module_scope:
        if name == "module::exports":
            return ["default"]
        if name.startswith(("exports::", "module::exports::")):
            return [name.rsplit("::", 1)[-1]]
    return []


def exported_locals(node: ts.Node, source: bytes | None, *, include_types: bool = False) -> dict[str, str]:
    """Public names forwarded from bindings in this module's own scope."""
    if node.child_by_field_name("source") is not None or (not include_types and any(part.type == "type" for part in node.children)):
        return {}
    value = node.child_by_field_name("value")
    if value is not None and value.type == "identifier":
        return {"default": _text(value, source)}
    names = {}
    for clause in node.named_children:
        if clause.type == "export_clause":
            for specifier in clause.named_children:
                if not include_types and any(part.type == "type" for part in specifier.children):
                    continue
                name = specifier.child_by_field_name("name")
                alias = specifier.child_by_field_name("alias") or name
                if name is not None and alias is not None:
                    names[literal(alias, source) or _text(alias, source)] = _text(name, source)
    return names


def leading_comments(node: ts.Node) -> str:
    """Attach only adjacent standalone AST comments to a declaration."""
    while node.parent is not None and node.parent.type in {
        "variable_declarator", "lexical_declaration", "variable_declaration", "export_statement",
        "assignment_expression", "expression_statement", "parenthesized_expression",
    }:
        node = node.parent
    previous = node.prev_named_sibling
    boundary = node.start_point.row
    comments: list[str] = []
    while previous is not None and previous.type == "comment" and len(comments) < 16:
        if boundary - previous.end_point.row > 1:
            break
        before = previous.prev_named_sibling
        if before is not None and before.end_point.row == previous.start_point.row:
            break  # A trailing comment belongs to the previous statement.
        comments.append(_text(previous))
        boundary = previous.start_point.row
        previous = before
    return "\n".join(reversed(comments))[:4096]
