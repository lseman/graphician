"""Cross-language call resolution for polyglot codebases.

Detects FFI boundaries between languages and resolves call placeholders
that cross language boundaries — e.g. Python calling Rust via PyO3,
TypeScript importing JavaScript, Python calling C via pybind11.

Resolution strategy:
1. FFI boundary detection via manifest parsing and source-level FFI patterns
2. Cross-language type registry mapping types/functions across languages
3. Tier 8 call resolution: when all 7 previous tiers fail, look up FFI targets
"""

from __future__ import annotations

import ast
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from ..core.edge import Edge, EdgeKind
from ..core.graph import Graph
from ..core.id import EdgeId, NodeId
from ..core.node import Node, NodeKind
from .call_resolution import should_suppress_call_placeholder

# ── Data structures ──────────────────────────────────────────────────────


@dataclass
class FFIBoundary:
    """A boundary where one language calls into another."""

    caller_language: str  # e.g. "python", "rust", "typescript"
    callee_language: str  # e.g. "rust", "python", "javascript"
    binding_name: str  # e.g. "pyo3", "pybind11", "ctypes", "esm"
    source_uri: str  # The file declaring the boundary
    module_name: str | None = None  # The importable module name


@dataclass
class CrossLangType:
    """A type/function available across language boundaries."""

    qualified_name: str
    language: str
    kind: NodeKind
    source_dialect: str  # Where this type lives
    exportable: bool = True  # Can it be imported from another language?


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


# ── Cross-Language Type Registry ─────────────────────────────────────────


class CrossLanguageRegistry:
    """Registry of types and functions available across language boundaries.

    Built from FFI boundaries + library stubs, this registry maps
    cross-language type references to their actual definitions.
    """

    def __init__(self) -> None:
        self._types: dict[str, CrossLangType] = {}
        self._boundaries: list[FFIBoundary] = []
        self._callee_index: dict[str, list[str]] = {}  # name -> [qnames]

    def add_boundary(self, boundary: FFIBoundary) -> None:
        """Register an FFI boundary."""
        self._boundaries.append(boundary)

    def register_type(self, qname: str, language: str, kind: NodeKind,
                      source_dialect: str, exportable: bool = True) -> None:
        """Register a cross-language type."""
        self._types[qname] = CrossLangType(
            qualified_name=qname,
            language=language,
            kind=kind,
            source_dialect=source_dialect,
            exportable=exportable,
        )
        names = self._callee_index.setdefault(qname.rsplit("::", 1)[-1], [])
        if qname not in names:
            names.append(qname)

    def lookup_by_name(self, name: str) -> list[CrossLangType]:
        """Look up exact qualified names or indexed type/method names."""
        if name in self._types:
            return [self._types[name]]
        return [self._types[qname] for qname in dict.fromkeys(self._callee_index.get(name, []))
                if qname in self._types]

    def get_boundaries(self) -> list[FFIBoundary]:
        return self._boundaries

    def has_boundary(self, caller_lang: str, callee_lang: str) -> bool:
        """Check if there's an FFI boundary between two languages."""
        return any(
            b.caller_language == caller_lang and b.callee_language == callee_lang
            for b in self._boundaries
        )


# ── Build Cross-Language Registry ───────────────────────────────────────


def build_cross_language_registry(
    graph: Graph,
    boundaries: list[FFIBoundary] | None = None,
) -> CrossLanguageRegistry:
    """Build a cross-language registry from FFI boundaries + stubs.

    This connects stub types to their cross-language availability:
    - Rust PyO3 types → callable from Python
    - Python stubs with FFI → callable from Rust
    - JS stubs → callable from TypeScript
    """
    registry = CrossLanguageRegistry()

    # If no boundaries detected, create a minimal one for TS→JS
    if boundaries is None:
        boundaries = _detect_ffi_boundaries(graph)

    for b in boundaries:
        registry.add_boundary(b)

    # Register cross-language stub types from known stubs
    from .library_stubs._cpp_stubs import _CPP_STUBS
    from .library_stubs._javascript_stubs import _JAVASCRIPT_STUBS
    from .library_stubs._python_stubs import _PYTHON_STUBS
    from .library_stubs._rust_stubs import _RUST_STUBS

    # The same type spelling can belong to several languages (Path, String,
    # Iterator). Keep the implementation dialect in the identity; availability
    # across a binding is checked at resolution time, never by overwriting it.
    for dialect, stubs in (("rust", _RUST_STUBS), ("python", _PYTHON_STUBS),
                           ("javascript", _JAVASCRIPT_STUBS), ("cpp", _CPP_STUBS)):
        for type_name, methods in stubs.items():
            qname = f"stub::{dialect}::{type_name}"
            registry.register_type(qname, dialect, NodeKind.CLASS, dialect)
            for method in methods:
                candidates = registry._callee_index.setdefault(method, [])
                if qname not in candidates:
                    candidates.append(qname)

    return registry


# ── Tier 8: Cross-Language Call Resolution ─────────────────────────────


def resolve_cross_language_calls(
    graph: Graph,
    registry: CrossLanguageRegistry | None = None,
) -> int:
    """Tier 8: resolve remaining call:: placeholders via cross-language resolution.

    After all 7 previous tiers fail, this resolver checks if the unresolved
    call target is available via an FFI boundary.

    Resolution rules:
    1. If caller is Python and target method exists in Rust stubs + PyO3 detected:
       resolve to the Rust stub node
    2. If caller is TypeScript and target exists in JS stubs: resolve to JS stub
    3. If caller is Rust and target method exists in Python stubs + PyO3 detected:
       resolve to Python stub node

    Returns:
        Number of new cross-language edges added.
    """
    if registry is None:
        boundaries = _detect_ffi_boundaries(graph)
        registry = build_cross_language_registry(graph, boundaries)

    # Gather unresolved call edges
    edge_data = []
    for eid, src, dst, edge in graph.edges():
        if edge.kind != EdgeKind.CALLS:
            continue
        dst_node = graph.node(dst)
        if dst_node is None:
            continue
        qn = dst_node.qualified_name
        if not qn.startswith("call::"):
            continue
        if should_suppress_call_placeholder(qn[6:]):
            continue
        edge_data.append((eid, src, dst, edge, qn))

    if not edge_data:
        return 0

    # Build source dialect map
    source_dialects: dict[int, str] = {}
    for _eid, src, _dst, _edge, _qn in edge_data:
        src_node = graph.node(src)
        if src_node is not None:
            suffix = Path(src_node.source_uri).suffix.lower() if src_node.source_uri else ""
            if suffix == ".py":
                source_dialects[src.value] = "python"
            elif suffix == ".rs":
                source_dialects[src.value] = "rust"
            elif suffix in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"):
                source_dialects[src.value] = "javascript"
            elif suffix in (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"):
                source_dialects[src.value] = "cpp"

    additions: list[tuple[int, int, str, bool]] = []  # (src, dst, tag, structural)
    stale_edges: list[EdgeId] = []

    for _eid, src, _dst, _edge, callee_qn in edge_data:
        method_name = callee_qn[6:]
        src_dialect = source_dialects.get(src.value)
        if src_dialect is None:
            continue

        # Check if this method exists in cross-language targets
        candidates = [target.qualified_name for target in registry.lookup_by_name(method_name)]
        if not candidates:
            continue

        # Resolve based on caller's language context
        resolved_qname = _resolve_cross_language_candidate(
            method_name, candidates, src_dialect, registry
        )

        if resolved_qname is None:
            continue

        # Find the target node
        target_node = graph.find_by_qname(resolved_qname)
        if target_node is None:
            # Create stub node
            target_node = _create_stub_node(
                graph, resolved_qname, registry._types[resolved_qname].source_dialect
            )
            if target_node is None:
                continue

        target_id = target_node
        additions.append((src.value, target_id.value, "cross_language", False))
        stale_edges.append(_eid)

    # Apply additions once per caller/target even when several placeholders
    # map to the same library type, or an incremental pass revisits the graph.
    existing_calls = {(src.value, dst.value) for _, src, dst, edge in graph.edges()
                      if edge.kind is EdgeKind.CALLS}
    added = 0
    for src_val, dst_val, tag, _structural in additions:
        if (src_val, dst_val) in existing_calls:
            continue
        existing_calls.add((src_val, dst_val))
        added += 1
        edge = Edge.inferred(EdgeKind.CALLS, 0.5)
        edge.properties["resolved_from"] = f"call_placeholder::{tag}"
        edge.properties["cross_language"] = True
        graph.add_edge(NodeId(src_val), NodeId(dst_val), edge)

    # Remove stale placeholder edges and orphaned call:: nodes
    if stale_edges:
        graph.remove_edges_by_id(stale_edges)
        to_remove: list[NodeId] = []
        for nid, node in graph.nodes():
            if node.qualified_name.startswith("call::"):
                has_edges = any(
                    True for _ in graph.out_neighbors(nid)
                ) or any(True for _ in graph.in_neighbors(nid))
                if not has_edges:
                    to_remove.append(nid)
        for nid in to_remove:
            graph.remove_node(nid)

    return added


def _resolve_cross_language_candidate(
    method_name: str,
    candidates: list[str],
    caller_dialect: str,
    registry: CrossLanguageRegistry,
) -> str | None:
    """Resolve only one exported candidate across an evidenced language boundary.

    Detector records include binding declarations (Rust -> Python) as well as
    consumer imports (Python -> C++), so either boundary orientation establishes
    interoperability. A project boundary remains heuristic evidence, not proof
    of the receiver's runtime type.
    """
    eligible = set()
    for candidate in candidates:
        target = registry._types.get(candidate)
        if target is None or not target.exportable:
            continue
        language = target.source_dialect
        js_family = {"typescript", "javascript"}
        compatible_js = caller_dialect in js_family and language in js_family
        crosses_boundary = language != caller_dialect and (
            registry.has_boundary(caller_dialect, language)
            or registry.has_boundary(language, caller_dialect)
        )
        if compatible_js or crosses_boundary:
            eligible.add(candidate)
    return next(iter(eligible)) if len(eligible) == 1 else None


def _create_stub_node(graph: Graph, qname: str, dialect: str | None = None) -> NodeId | None:
    """Create or return a stub node for a cross-language type."""
    type_name = qname[len("stub::"):] if qname.startswith("stub::") else qname

    existing = graph.find_by_qname(qname)
    if existing is not None:
        return existing

    # Registered targets carry authoritative dialect metadata. The inference
    # fallback remains available for callers constructing legacy stub names.
    if dialect is None:
        dialect = _infer_stub_dialect(type_name)
    if type_name.startswith(dialect + "::"):
        type_name = type_name[len(dialect) + 2:]
    source_uri = f"<{dialect}-stdlib:{type_name}>"

    node = Node.new(NodeKind.CLASS, qname)
    node = node.with_source(source_uri, 0, 0)
    node = node.with_source_text(f"Cross-language stub for {type_name} ({dialect})")
    node = node.with_property("dialect", dialect)
    node = node.with_property("is_stub", True)
    node = node.with_property("cross_language", True)

    return graph.add_node(node)


def _infer_stub_dialect(type_name: str) -> str:
    """Infer the dialect of a stub type from its name."""
    # Rust stdlib types often start with uppercase and have Rust naming
    rust_indicators = {"Vec", "HashMap", "HashSet", "String", "Option", "Result",
                       "Box", "Arc", "Mutex", "RwLock", "Path", "PathBuf", "Cow"}
    if type_name in rust_indicators:
        return "rust"

    # C++ STL types
    cpp_indicators = {"vector", "string", "map", "unordered_map", "set",
                      "unordered_set", "shared_ptr", "unique_ptr", "iostream"}
    if type_name.lower() in cpp_indicators:
        return "cpp"

    # JavaScript/Node types
    js_indicators = {"Promise", "Map", "Set", "ArrayBuffer", "Error",
                     "process", "console", "Buffer", "URL", "URLSearchParams"}
    if type_name in js_indicators:
        return "javascript"

    # Default to Python for common types
    return "python"


# ── Integration helpers ──────────────────────────────────────────────────


def enrich_with_cross_language_data(
    graph: Graph,
) -> dict[str, int]:
    """Run full cross-language enrichment: detect FFI + build registry + resolve.

    Returns statistics about what was found and resolved.
    """
    boundaries = _detect_ffi_boundaries(graph)
    registry = build_cross_language_registry(graph, boundaries)

    unresolved_before = sum(
        1
        for _, _, target, edge in graph.edges()
        if edge.kind == EdgeKind.CALLS
        and (node := graph.node(target)) is not None
        and node.qualified_name.startswith("call::")
        and not should_suppress_call_placeholder(node.qualified_name[6:])
    )

    resolved = resolve_cross_language_calls(graph, registry)

    return {
        "boundaries_detected": len(boundaries),
        "registry_types": len(registry._types),
        "resolved": resolved,
        "unresolved_remaining": unresolved_before - resolved,
    }
