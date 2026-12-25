"""Detect where one language binds to another.

Recognizes PyO3, pybind11, ctypes, cffi, Cython and TypeScript imports of
JavaScript from syntax. Incremental updates use this to notice edits that can
affect files in another language. It creates no links: calls into Rust are
resolved from import evidence, in ``native_modules``.
"""

from __future__ import annotations

import ast
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from ..core.graph import Graph

# ── Data structures ──────────────────────────────────────────────────────


@dataclass
class FFIBoundary:
    """A boundary where one language calls into another."""

    caller_language: str  # e.g. "python", "rust", "typescript"
    callee_language: str  # e.g. "rust", "python", "javascript"
    binding_name: str  # e.g. "pyo3", "pybind11", "ctypes", "esm"
    source_uri: str  # The file declaring the boundary
    module_name: str | None = None  # The importable module name


# ── FFI Detection ────────────────────────────────────────────────────────

def _rust_pyo3_modules(source: str) -> set[str | None]:
    """Recognize syntax-level PyO3 declarations/imports, not example text."""
    import tree_sitter as ts
    import tree_sitter_rust

    root = ts.Parser(ts.Language(tree_sitter_rust.language())).parse(source.encode()).root_node
    modules: set[str | None] = set()
    pending = [root]
    while pending:
        node = pending.pop()
        if node.type in {"token_tree", "string_literal", "raw_string_literal",
                         "line_comment", "block_comment"}:
            continue
        if node.type == "use_declaration" and not node.has_error:
            argument = node.child_by_field_name("argument")
            if argument is not None and re.match(rb"^(?:::)?pyo3(?:::|$)", argument.text or b""):
                modules.add(None)
            continue
        if node.type == "attribute_item" and not node.has_error:
            attribute = next(iter(node.named_children), None)
            if attribute is None or not attribute.named_children:
                continue
            name = (attribute.named_children[0].text or b"").decode()
            declaration = node.next_named_sibling
            while declaration is not None and declaration.type in {
                "attribute_item", "line_comment", "block_comment"
            }:
                declaration = declaration.next_named_sibling
            expected = {"pyfunction": {"function_item"}, "pymodule": {"function_item", "mod_item"},
                        "pyclass": {"struct_item", "enum_item"}}
            bare = name.removeprefix("pyo3::")
            if (bare in expected and name in {bare, "pyo3::" + bare}
                    and declaration is not None and declaration.type in expected[bare]):
                module_name = declaration.child_by_field_name("name") if bare == "pymodule" else None
                modules.add((module_name.text or b"").decode() if module_name is not None else None)
            continue
        pending.extend(reversed(node.named_children))
    return modules


def _cpp_pybind11_modules(source: str) -> set[str]:
    """Recognize PYBIND11_MODULE definitions without interpreting macro expansion."""
    import tree_sitter as ts
    import tree_sitter_cpp

    root = ts.Parser(ts.Language(tree_sitter_cpp.language())).parse(source.encode()).root_node
    modules = set()
    pending = [root]
    while pending:
        node = pending.pop()
        pending.extend(reversed(node.named_children))
        if node.type != "function_definition" or node.child_by_field_name("type") is not None:
            continue
        declarator = node.child_by_field_name("declarator")
        if declarator is None or declarator.type != "function_declarator" or declarator.has_error:
            continue
        name = declarator.child_by_field_name("declarator")
        parameters = declarator.child_by_field_name("parameters")
        if name is None or name.text != b"PYBIND11_MODULE" or parameters is None:
            continue
        arguments = [child for child in parameters.named_children if child.type != "comment"]
        if len(arguments) < 2:
            continue
        module = (arguments[0].text or b"").decode()
        handle = (arguments[1].text or b"").decode()
        if module.isidentifier() and handle.isidentifier():
            modules.add(module)
    return modules

_PYTHON_FFI_ROOTS = ("ctypes", "cffi", "cython")


def _python_ffi_bindings(source: str) -> set[str]:
    """Find syntactic native-binding imports without treating strings as code.

    Snippets may be incomplete; invalid fragments provide no import evidence.
    An import indicates a possible binding, not execution of the native call.
    """
    if not any(root in source for root in _PYTHON_FFI_ROOTS):
        return set()
    try:
        tree = ast.parse(textwrap.dedent(source))
    except (SyntaxError, ValueError):
        return set()
    bindings = set()
    for node in ast.walk(tree):
        modules = []
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules = [node.module]
        for module in modules:
            root = module.split(".", 1)[0]
            if root in _PYTHON_FFI_ROOTS:
                bindings.add(root)
    return bindings


_JS_SPECIFIER = re.compile(r"""\.[cm]?js["']""")


def _typescript_js_modules(source: str, *, tsx: bool = False) -> set[str]:
    """Find runtime static imports/re-exports; ordinary require calls need binding analysis."""
    # Parsing every node's source dominated this pass, and only a quoted
    # relative path with a JavaScript suffix can produce a result.
    if not _JS_SPECIFIER.search(source):
        return set()
    import tree_sitter as ts
    import tree_sitter_typescript

    language = (tree_sitter_typescript.language_tsx() if tsx
                else tree_sitter_typescript.language_typescript())
    root = ts.Parser(ts.Language(language)).parse(source.encode()).root_node
    modules = set()
    pending = [root]
    while pending:
        node = pending.pop()
        if node.type not in {"import_statement", "export_statement"}:
            pending.extend(reversed(node.named_children))
            continue
        if node.has_error or any(child.type == "type" for child in node.children):
            continue
        specifiers = []
        parts = list(node.named_children)
        while parts:
            child = parts.pop()
            if child.type in {"import_specifier", "export_specifier"}:
                specifiers.append(child)
            else:
                parts.extend(child.named_children)
        if specifiers and all(any(c.type == "type" for c in item.children) for item in specifiers):
            # A default or namespace import alongside named type imports still
            # supplies a runtime binding.
            clause = next((c for c in node.named_children if c.type == "import_clause"), None)
            if clause is None or all(c.type == "named_imports" for c in clause.named_children):
                continue
        literal = node.child_by_field_name("source")
        if literal is None:
            require_clause = next((c for c in node.named_children if c.type == "import_require_clause"), None)
            literal = require_clause.child_by_field_name("source") if require_clause else None
        if literal is None or literal.type != "string":
            continue
        text = (literal.text or b"").decode()[1:-1]
        if "\\" not in text and text.startswith(("./", "../")) and text.endswith((".js", ".cjs", ".mjs")):
            modules.add(text)
    return modules


def _detect_ffi_boundaries(graph: Graph) -> list[FFIBoundary]:
    """Detect FFI boundaries in the graph by analyzing source patterns.

    Scans all files for FFI-related patterns and returns detected boundaries.
    """
    boundaries: list[FFIBoundary] = []
    seen: set[tuple[str, str, str]] = set()  # (caller_lang, callee_lang, module)

    for _nid, node in graph.nodes():
        if not node.source_text or not node.source_uri:
            continue

        source = node.source_text
        uri = node.source_uri
        ext = Path(uri).suffix.lower()

        # Determine caller language
        if ext == ".py":
            caller_lang = "python"
        elif ext == ".rs":
            caller_lang = "rust"
        elif ext in (".ts", ".tsx"):
            caller_lang = "typescript"
        elif ext in (".js", ".jsx"):
            caller_lang = "javascript"
        elif ext in (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"):
            caller_lang = "cpp"
        else:
            continue

        if caller_lang == "rust":
            for module_name in sorted(_rust_pyo3_modules(source), key=lambda value: value or ""):
                key = ("rust", "python", f"{uri}:{module_name}")
                if key not in seen:
                    seen.add(key)
                    boundaries.append(FFIBoundary(
                        caller_language="rust", callee_language="python",
                        binding_name="pyo3", source_uri=uri, module_name=module_name,
                    ))

        if caller_lang == "cpp":
            for module_name in sorted(_cpp_pybind11_modules(source)):
                key = ("cpp", "python", f"{uri}:{module_name}")
                if key not in seen:
                    seen.add(key)
                    boundaries.append(FFIBoundary(
                        caller_language="cpp", callee_language="python",
                        binding_name="pybind11", source_uri=uri, module_name=module_name,
                    ))

        # Detect actual Python imports, including imports after headers and
        # inside functions, without matching examples in strings or comments.
        if caller_lang == "python":
            for binding in sorted(_python_ffi_bindings(source)):
                key = ("python", "cpp", f"{uri}:{binding}")
                if key not in seen:
                    seen.add(key)
                    boundaries.append(FFIBoundary(
                        caller_language="python", callee_language="cpp",
                        binding_name=binding, source_uri=uri,
                    ))

        if caller_lang == "typescript":
            for module_name in sorted(_typescript_js_modules(source, tsx=ext == ".tsx")):
                key = ("typescript", "javascript", f"{uri}:{module_name}")
                if key not in seen:
                    seen.add(key)
                    boundaries.append(FFIBoundary(
                        caller_language="typescript", callee_language="javascript",
                        binding_name="esm", source_uri=uri, module_name=module_name,
                    ))

    return boundaries
