"""Record what a Rust file exposes to Python through PyO3.

Only declarations count: ``#[pyfunction]``, ``#[pyclass]``, ``#[pymethods]``
and ``#[pymodule]``, with their ``name = "..."`` options, and what a module
registers. ``native_modules`` joins the files of a crate.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from graphician.core import Graph, NodeKind

_NAME_OPTION = re.compile(r'\bname\s*=\s*"([^"]+)"')
_CONDITIONAL = re.compile(r",\s*(?:pyo3::)?(pyclass|pymethods|pyfunction|pymodule|pyo3|new)\b")
_PATH = re.compile(r"\s*((?:\w+\s*::\s*)*\w+)")
# Methods Python reads or writes as attributes rather than calling.
_NOT_CALLED = frozenset({"getter", "setter", "deleter", "classattr"})


def _text(node) -> str:
    return (node.text or b"").decode(errors="replace") if node is not None else ""


def _attributed(parent) -> Iterator[tuple[dict[str, str], object]]:
    """Pair each item in a body with its attributes, by last path segment."""
    attributes: dict[str, str] = {}
    for child in parent.named_children:
        if child.type == "attribute_item":
            attribute = next(iter(child.named_children), None)
            if attribute is not None and attribute.named_children:
                name = _text(attribute.named_children[0]).rsplit("::", 1)[-1]
                if name == "cfg_attr" and (conditional := _CONDITIONAL.search(_text(attribute))) is not None:
                    name = conditional.group(1)
                attributes[name] = attributes.get(name, "") + _text(attribute)
        elif child.type not in {"line_comment", "block_comment"}:
            yield attributes, child
            attributes = {}


def _python_name(attributes: dict[str, str], kind: str, default: str) -> str:
    for source in (attributes.get(kind, ""), attributes.get("pyo3", "")):
        # Defaults in ``signature = (...)`` may mention names of their own.
        match = _NAME_OPTION.search(re.sub(r"\bsignature\s*=\s*\(.*", "", source, flags=re.DOTALL)
                                    if "signature" in source else source)
        if match is not None:
            return match.group(1)
    return default.removeprefix("r#")


def _type_name(node) -> str:
    if node is not None and node.type == "generic_type":
        node = node.child_by_field_name("type")
    return _text(node).rsplit("::", 1)[-1].strip()


def _registrations(root, skip: set[int]) -> list[str]:
    """List the paths given to ``wrap_pyfunction!`` and ``add_class``."""
    found: dict[str, None] = {}
    pending = [root]
    while pending:
        node = pending.pop()
        if node.id in skip:
            continue
        if node.type == "macro_invocation":
            if _text(node.child_by_field_name("macro")).rsplit("::", 1)[-1] in {"wrap_pyfunction", "wrap_pyfunction_bound"}:
                match = _PATH.match(_text(node.named_children[-1])[1:])
                if match is not None:
                    found[re.sub(r"\s", "", match.group(1))] = None
            continue
        if node.type == "generic_function":
            called = node.child_by_field_name("function")
            if called is not None and _text(called.child_by_field_name("field")) == "add_class":
                for argument in node.child_by_field_name("type_arguments").named_children:
                    path = _text(argument.child_by_field_name("type") if argument.type == "generic_type" else argument)
                    found[re.sub(r"\s", "", path)] = None
        pending.extend(reversed(node.named_children))
    return list(found)


def apply_pyo3_exports(graph: Graph, file_qn: str, source: str) -> None:
    """Attach a ``pyo3`` property to the file node when it exposes anything."""
    if "#[py" not in source and "pyo3" not in source:
        return
    import tree_sitter as ts
    import tree_sitter_rust

    file_id = graph.find_by_qname(file_qn)
    file = graph.node(file_id) if file_id is not None else None
    if file is None:
        return
    root = ts.Parser(ts.Language(tree_sitter_rust.language())).parse(source.encode()).root_node
    named: dict[str, list] = {}
    for _, node in graph.nodes():
        if node.source_uri == file.source_uri and node.kind in {NodeKind.FUNCTION, NodeKind.METHOD, NodeKind.CLASS}:
            named.setdefault(node.name.rsplit("::", 1)[-1], []).append(node)

    def qualified(name: str, item) -> str | None:
        line = item.child_by_field_name("name").start_point[0] + 1
        found = [node for node in named.get(name, ())
                 if (node.line_start or 0) <= line <= (node.line_end or 0)]
        return found[0].qualified_name if len(found) == 1 else None

    functions: dict[str, str] = {}
    classes: dict[str, str] = {}
    methods: dict[str, dict[str, str]] = {}
    modules: dict[str, list[str]] = {}
    module_nodes: set[int] = set()
    pending: list[tuple[object, list[str] | None]] = [(root, None)]
    while pending:
        parent, exported = pending.pop()
        for attributes, item in _attributed(parent):
            name = _text(item.child_by_field_name("name"))  # type: ignore[attr-defined]
            kind = item.type  # type: ignore[attr-defined]
            body = item.child_by_field_name("body")  # type: ignore[attr-defined]
            if kind == "function_item" and "pyfunction" in attributes:
                if (target := qualified(name, item)) is not None:
                    functions[target] = _python_name(attributes, "pyfunction", name)
                    if exported is not None:
                        exported.append(name)
            elif kind in {"struct_item", "enum_item"} and "pyclass" in attributes:
                if (target := qualified(name, item)) is not None:
                    classes[target] = _python_name(attributes, "pyclass", name)
                    if exported is not None:
                        exported.append(name)
            elif kind in {"function_item", "mod_item"} and "pymodule" in attributes and body is not None:
                members = _registrations(body, set())
                modules[_python_name(attributes, "pymodule", name)] = members
                module_nodes.add(item.id)  # type: ignore[attr-defined]
                if kind == "mod_item":
                    pending.append((body, members))
            elif kind == "use_declaration" and exported is not None and "pymodule_export" in attributes:
                path = _text(item.child_by_field_name("argument"))  # type: ignore[attr-defined]
                prefix, brace, group = path.partition("{")
                exported.extend((prefix + part.strip()) for part in (group.rstrip("}").split(",") if brace else [""])
                                if (prefix + part.strip()))
            elif kind == "mod_item" and body is not None:
                pending.append((body, None))
            elif kind == "impl_item" and "pymethods" in attributes and body is not None:
                owner = methods.setdefault(_type_name(item.child_by_field_name("type")), {})  # type: ignore[attr-defined]
                for options, method in _attributed(body):
                    if method.type != "function_item" or _NOT_CALLED & options.keys():  # type: ignore[attr-defined]
                        continue
                    rust = _text(method.child_by_field_name("name"))  # type: ignore[attr-defined]
                    if (target := qualified(rust, method)) is not None:
                        owner["__new__" if "new" in options else _python_name(options, "pyo3", rust)] = target
    exports = {
        "functions": functions, "classes": classes, "methods": methods, "modules": modules,
        # Helpers such as ``fn register(m)`` add to whichever module calls them.
        "registered": _registrations(root, module_nodes),
    }
    exports = {key: value for key, value in exports.items() if value}
    if exports:
        file.properties["pyo3"] = exports
