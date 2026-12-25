"""Call-placeholder resolution: a 7-tier name-resolution heuristic engine.

Turns ``call::name`` placeholder edges (emitted by AST extractors when a call
target can't be resolved locally) into real ``Calls`` edges pointing at a
specific function/method definition.

Qualified calls first constrain candidates using receiver types, inheritance,
same-file static members, or exact module/class import bindings. The heuristic
tiers cannot override contradictory receiver evidence. Receiver-based rewrites
remain inferred rather than being promoted to extracted structural facts.

Resolution tiers (best first):

    1. **Unique name** — exactly one candidate in the whole graph.
    2. **File-local** — exactly one candidate in the caller's own file.
    3a. **Scoped** — a path-qualified call carried ``call_scope`` on the
        placeholder edge; pick the unique candidate whose qualified name
        contains that scope.
    3b. **Scoped prefix** — multiple candidates match the scope; pick the
        one whose qualified name shares the longest common prefix with the
        caller's qualified name (same module subtree wins).
    4. **Receiver-based** — for method calls like ``self.foo()`` or
       ``graph.add_node()``, the receiver name hints at an impl type.
    5. **Import-scoped** — exactly one candidate lives in a module the
       caller's file imports (matched by file stem against import-path
       tokens).
    6. **Same-directory** — prefer the one whose source file lives in the
       same directory as the caller.
    7. **Frequency prior** — last resort: prefer the candidate that already
       has the most resolved ``Calls`` in-edges.

Python calls leave the language only through an imported compiled module; see
``native_modules``.
"""


import logging
import re
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from os.path import splitext
from pathlib import Path
from typing import Self

from .._extract import plan_call_resolution, receiver_bindings
from ..core.edge import Edge, EdgeKind
from ..core.graph import Graph
from ..core.id import EdgeId, NodeId
from ..core.node import Node, NodeKind
from .import_resolution import ImportVisibility, ModuleResolver
from .module_paths import JS_SUFFIXES
from .python_callbacks import PythonCallbacks
from .python_receivers import PythonReceivers

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Suppression
# ---------------------------------------------------------------------------

_SUPPRESS_CALLS = frozenset([
    # Python builtins and common constructors.
    "abs", "all", "any", "bool", "bytes", "callable", "dict", "dir",
    "enumerate", "float", "getattr", "hasattr", "hash", "id",
    "int", "isinstance", "iter", "list", "max", "min",
    "next", "open", "print", "range", "repr", "reversed", "round",
    "set", "sorted", "str", "sum", "super", "tuple", "type", "vars",
    "zip",
    # Dunder methods that are too noisy to resolve (appear on almost every object).
    # These lack meaningful stub resolution anyway.
    "__iter__", "__len__", "__getitem__",
    "__setitem__", "__delitem__", "__contains__", "__eq__", "__ne__",
    "__lt__", "__le__", "__gt__", "__ge__", "__hash__", "__bool__",
    "__repr__", "__str__", "__format__", "__enter__", "__exit__",
    "__call__", "__new__", "__init__", "__del__", "__getattr__",
    "__setattr__", "__delattr__", "__dir__", "__reduce__", "__reduce_ex__",
    "__getattribute__", "__sizeof__", "__class__", "__doc__", "__module__",
    "__annotations__", "__dict__", "__weakref__", "__slots__",
    # pop, remove, append, get, add, insert, find, contains, sort,
    # new, clone, collect, extend, clear, replace, count, size, has,
    # push, values, keys, join removed - they have stub coverage
    # Regex / re module methods.
    "match", "search", "fullmatch", "findall", "finditer", "sub",
    "subn", "compile", "escape", "quote", "pattern",
    # split removed - has stub coverage in str/list
    # Math / numeric methods.
    "log2", "log10", "log", "sqrt", "ceil", "floor", "trunc",
    "abs", "round", "pow", "modf", "frexp", "ldexp",
    "isnan", "isinf", "isfinite",
    # Common class method / constructor parameters that leak as unresolved.
    "cls", "self", "kwargs", "key", "default", "factory", "ValueError", "TypeError", "AttributeError", "KeyError", "IndexError", "RuntimeError", "Exception",
    # args removed - duplicate (also in Rust/std section)
    # Common string/collection methods not yet suppressed.
    "splitlines", "translate", "ljust", "rjust", "zfill", "expandtabs",
    # replace removed - has stub coverage in str
    "casefold", "maketrans",
    # Rust/std/common fluent API calls that otherwise dominate
    # unresolved call nodes. Removed methods with stub coverage.
    "as_bytes", "as_deref", "as_ref", "as_str", "chars", "clamp",
    "default", "entry", "err", "expect", "fold", "from",
    "index", "last", "none", "ok", "read", "read_to_string",
    "read_to_end", "remove_dir_all", "remove_file", "create_dir_all",
    "exists", "write", "write_all", "flush", "load", "display", "execute",
    "fg", "temp_dir", "args", "strip_prefix", "to_ascii_lowercase",
    "values_mut", "borrow", "pop_front", "push_back",
    "split_whitespace", "saturating_sub",
    "as_array", "as_u64", "string", "file_name",
    "file_stem", "wrapping_add", "current_dir", "as_bool", "as_f64",
    "as_object", "render_widget", "highlight_style", "attr", "block",
    "border_style", "borders", "checkAvailable", "percentage",
    "strip_suffix", "trim_end_matches", "or_else", "to_vec",
    "to_string_lossy", "ends_with", "to_owned", "from_str",
    "into", "into_iter", "is_some_and", "iter_mut",
    "map_err", "or_default", "rsplit", "some", "trim", "unwrap", "unwrap_or",
    "unwrap_or_default", "unwrap_or_else", "with_capacity",
    "sort_by", "sort_by_key", "sort_unstable", "truncate", "reserve",
    "contains_key", "is_none", "is_some", "or_insert", "or_insert_with"
    # SQLite rusqlite bindings.
    "query_map", "prepare", "commit", "transaction", "select", "selected",
    "query_row", "add_modifier",
    # std::time methods.
    "duration_since", "now", "as_nanos", "saturating_add", "wrapping_mul",
    # std::path.
    "extension",
    # Confidence enum variant leaking as unresolved.
    "inferred",
    # Common graph-library traversal/mutation helpers. Keeping
    # these out of the code graph prevents external petgraph calls
    # from masquerading as unresolved project calls.
    "contains_node", "edge_indices", "edge_references", "edge_weight_mut",
    "edges_directed", "node_indices", "node_weight", "node_weight_mut",
    # std::fs::DirEntry / std::path methods.
    "status", "watch", "to_path_buf", "is_dir", "is_file", "filter_entry",
    # C/C++ and libc-style calls.
    "malloc", "free", "printf", "fprintf", "memcpy", "memset", "strlen",
    "strcmp", "std",
    # tree-sitter Node API — the AST extractors walk these methods
    # and emit call placeholders; they're not project functions.
    "child_by_field_name", "children", "end_position", "is_named", "kind",
    "language", "language_tsx", "parent", "root_node", "node",
    "start_position", "text", "walk", "utf8_text",
    # tree-sitter Parser API.
    "parse", "set_language", "included_ranges",
    # Additional tree-sitter / std methods that leak as unresolved.
    "rev", "nth", "to_str", "last_mut", "trim_start", "from_utf8",
    "windows", "end_byte", "start_byte", "is_ascii_digit",
    "is_lowercase", "is_uppercase", "is_alphanumeric", "new_ext",
    "reverse", "next_back", "as_array_mut",
    # Graphician internal methods — not extractable as project functions.
    "resolve_mentions", "original_nodes", "edges_mut", "qname_index",
    # Project-internal helpers that appear as unresolved from test/utility files.
    "timer", "_extract_query_identifiers", "_is_test_file_path",
])



def should_suppress_call_placeholder(name: str) -> bool:
    """Return True if this call name should be suppressed during resolution."""
    if not name:
        return True
    return name.lower().strip() in _SUPPRESS_CALLS


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def common_prefix_len(a: str, b: str) -> int:
    """Count of ``::`` segments shared between two qualified names."""
    count = 0
    for left, right in zip(a.split("::"), b.split("::"), strict=False):
        if left != right:
            break
        count += 1
    return count


def module_stem(uri: str) -> str | None:
    """Module name a source file answers to in import paths."""
    path = Path(uri)
    stem = path.stem
    if stem is None:
        return None
    stem_str = str(stem)
    if stem_str in ("mod", "index", "__init__", "lib", "main"):
        parent = path.parent
        return parent.name if parent else None
    return stem_str


def _build_by_name(graph: Graph) -> dict[str, list[NodeId]]:
    """Map name → every non-placeholder function/method/class/type."""
    by_name: dict[str, list[NodeId]] = {}
    for nid, node in graph.nodes():
        if (
            node.kind in (NodeKind.FUNCTION, NodeKind.METHOD, NodeKind.CLASS, NodeKind.TYPE)
            and not node.qualified_name.startswith(("call::", "stub::", "type::"))
            and not node.properties.get("_stub")
            and not node.properties.get("overload_signature")
            and not node.properties.get("declaration_variant")
            and node.properties.get("role") != "macro"
        ):
            by_name.setdefault(node.name, []).append(nid)
            for exported in node.properties.get("exported_names", []):
                if isinstance(exported, str):
                    by_name.setdefault(exported, []).append(nid)
    return by_name


def _build_caller_impl_context(graph: Graph) -> dict[NodeId, str]:
    """Map caller NodeId → impl type string for method resolution."""
    context: dict[NodeId, str] = {}
    for nid, node in graph.nodes():
        if node.kind != NodeKind.METHOD or node.properties.get("lexical_this") is True:
            continue
        qn = node.qualified_name
        parts = qn.split("::")
        if len(parts) < 2:
            continue
        # Extracted method names are always the final qname component and
        # their owning class/impl is immediately before it.  Walking backward
        # used to select the method name itself, which made ``self.foo()``
        # impossible to disambiguate when several classes defined ``foo``.
        if len(parts) >= 2 and parts[-2]:
            context[nid] = parts[-2]
    for nid, node in graph.nodes():
        if node.properties.get("lexical_this") is not True:
            continue
        scope = node.qualified_name.rsplit("::", 1)[0]
        while scope:
            owner_id = graph.find_by_qname(scope)
            owner = graph.node(owner_id) if owner_id is not None else None
            if owner is not None and owner.properties.get("lexical_this") is not True:
                if owner.kind is NodeKind.METHOD and owner_id in context:
                    context[nid] = context[owner_id]
                    break
                if owner.kind is NodeKind.CLASS:
                    context[nid] = owner.name
                    break
                if owner.kind in {NodeKind.FUNCTION, NodeKind.FILE}:
                    break  # Regular functions have their own dynamic this.
            scope = scope.rsplit("::", 1)[0] if "::" in scope else ""
    return context


_RE_IMPL_HEADER = re.compile(r"\bimpl(?:\s*<[^{}>]*>)?\s+([^{}]+?)\s*\{")
_RE_ANNOTATION_SEPARATOR = re.compile(r"\s*:\s*")

_NAME_TYPE_MAP: dict[str, str] = {
    "graph": "Graph", "main_graph": "Graph", "app_graph": "Graph",
    "g": "Graph",
    "motif": "MotifBuilder", "mb": "MotifBuilder", "motif_builder": "MotifBuilder",
    "store": "Store", "db": "Store", "database": "Store",
    "parser": "Parser", "ts_parser": "Parser",
    "config": "Config", "cfg": "Config",
    "ctx": "Context", "context": "Context",
    "options": "Options", "opts": "Options",
    "logger": "Logger", "log": "Logger",
    "server": "Server", "app": "App", "client": "Client",
    "writer": "Writer", "reader": "Reader",
    "builder": "Builder", "factory": "Factory",
    "handler": "Handler", "middleware": "Middleware",
    "router": "Router", "controller": "Controller",
    "repository": "Repository", "service": "Service",
    "manager": "Manager", "driver": "Driver",
    "executor": "Executor", "scheduler": "Scheduler",
    "provider": "Provider", "observer": "Observer",
    "listener": "Listener", "subscriber": "Subscriber",
    "cache": "Cache", "pool": "Pool",
    "connection": "Connection", "session": "Session",
    "request": "Request", "response": "Response",
    "event": "Event", "task": "Task", "job": "Job",
    "thread": "Thread", "process": "Process",
}


def _infer_type_from_let_bindings(source: str, var_name: str) -> str | None:
    return receiver_bindings(source).get(var_name)


def _leading_type_name(type_expr: str) -> str | None:
    """Return the main named type from a Rust-style type expression."""
    rest = type_expr.lstrip()
    while True:
        rest = rest.lstrip("&").lstrip()
        before = rest
        for qualifier in ("mut", "dyn", "impl"):
            tail = rest.removeprefix(qualifier)
            if tail != rest and tail[:1].isspace():
                rest = tail.lstrip()
                break
        if rest == before:
            break

    path_match = re.match(r"[A-Za-z_][\w]*(?:::[A-Za-z_][\w]*)*", rest)
    if path_match is None:
        return None
    type_name = path_match.group(0).rsplit("::", 1)[-1]
    return type_name if type_name[:1].isupper() else None


def _infer_type_from_annotations(source: str, var_name: str) -> str | None:
    """Infer a receiver type from a parameter or closure annotation."""
    # Receivers can be arbitrary expressions. Search literally without
    # compiling and retaining a regular expression for each distinct name.
    offset = 0
    while (start := source.find(var_name, offset)) != -1:
        offset = start + 1
        if start and (source[start - 1].isalnum() or source[start - 1] == "_"):
            continue
        match = _RE_ANNOTATION_SEPARATOR.match(source, start + len(var_name))
        if match is None:
            continue
        inferred = _leading_type_name(source[match.end():])
        if inferred is not None:
            return inferred
    return None


def _infer_impl_type_from_source(source: str, line_start: int | None) -> str | None:
    """Infer the surrounding Rust ``impl`` type for a caller line."""
    if line_start is None:
        return None

    # Header offsets increase, so newline counts accumulate instead of
    # rescanning from the start of the file for every header.
    line_before = 0
    previous = 0
    for match in _RE_IMPL_HEADER.finditer(source):
        line_before += source.count("\n", previous, match.start())
        previous = match.start()
        header = match.group(1).strip()
        target_expr = header.rsplit(" for ", 1)[-1]
        impl_type = _leading_type_name(target_expr)
        if impl_type is None:
            continue

        depth = 1
        position = match.end()
        length = len(source)
        while position < length and depth:
            next_open = source.find("{", position)
            next_close = source.find("}", position)
            if next_close == -1:
                break
            if next_open != -1 and next_open < next_close:
                depth += 1
                position = next_open + 1
            else:
                depth -= 1
                position = next_close + 1
        if depth:
            continue

        start_line = line_before
        end_line = line_before + source.count("\n", match.start(), position)
        # Extractors differ on zero- versus one-based line locations, so
        # accept either representation at this internal compatibility layer.
        if start_line <= line_start <= end_line or start_line <= line_start - 1 <= end_line:
            return impl_type
    return None


def _infer_type_from_var_name(name: str) -> str | None:
    """Map common variable names to their likely types."""
    return _NAME_TYPE_MAP.get(name.lower().strip())


def _infer_type_from_receiver_expression(expression: str) -> str | None:
    """Recognize fluent receivers such as ``Node.new(...).with_source(...)``."""
    match = re.match(r"\s*([A-Z]\w+)(?:\.\w+)*\s*\(", expression)
    return match.group(1) if match is not None else None


def _build_import_tokens(graph: Graph) -> dict[str, set[str]]:
    """Map caller file URI → set of import-path tokens (lowercased)."""
    tokens: dict[str, set[str]] = {}
    for _, src, dst, _edge in graph.edges_of_kind(EdgeKind.IMPORTS):
        src_node = graph.node(src)
        dst_node = graph.node(dst)
        if src_node is None or dst_node is None:
            continue
        uri = src_node.source_uri
        if uri is None:
            continue
        qn = dst_node.qualified_name
        if not qn.startswith("module::"):
            continue
        path = qn[len("module::"):]
        token_set = tokens.setdefault(uri, set())
        for tok in _split_tokens(path):
            if tok:
                token_set.add(tok.lower())
    return tokens


def _build_imported_symbol_modules(
    graph: Graph,
    *, include_types: bool = False,
) -> dict[tuple[str, str], list[tuple[str, str]]]:
    """Map file/scoped import names to ``(module, original name)`` bindings."""
    imported: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for _, source, _target, edge in graph.edges_of_kind(EdgeKind.IMPORTS):
        source_node = graph.node(source)
        if source_node is None or source_node.source_uri is None:
            continue
        module_path = edge.properties.get("module_path")
        symbols = edge.properties.get("imported_symbols")
        if include_types and isinstance(type_symbols := edge.properties.get("type_imported_symbols"), dict):
            symbols = {**(symbols if isinstance(symbols, dict) else {}), **type_symbols}
        if not isinstance(module_path, str) or not isinstance(symbols, dict):
            continue
        for local_name, original_name in symbols.items():
            if isinstance(local_name, str) and isinstance(original_name, str):
                owner = (source_node.source_uri if source_node.kind is NodeKind.FILE
                         else source_node.qualified_name)
                imported.setdefault((owner, local_name), []).append(
                    (module_path, original_name)
                )
    return imported


def _split_tokens(path: str) -> list[str]:
    """Split a module path on non-alphanumeric separators."""
    result: list[str] = []
    current = ""
    for c in path:
        if c.isalnum() or c == "_":
            current += c
        else:
            if current:
                result.append(current)
                current = ""
    if current:
        result.append(current)
    return result


# ---------------------------------------------------------------------------
def _receiver_type_for_edge(
    graph: Graph,
    src_id: NodeId,
    edge: Edge,
    caller_impl_ctx: dict[NodeId, str],
    cache: dict[tuple[int, str], str | None],
    let_maps: dict[int, dict[str, str]],
) -> str | None:
    """Cache receiver evidence per caller for the current resolution pass."""
    receiver_name = edge.properties.get("call_receiver")
    if not isinstance(receiver_name, str):
        return None
    key = (src_id.value, receiver_name)
    if key in cache:
        return cache[key]

    src_node = graph.node(src_id)
    source = (src_node.source_text if src_node else "") or ""
    if receiver_name in {"self", "this"}:
        result = caller_impl_ctx.get(src_id) or _infer_impl_type_from_source(
            source,
            src_node.line_start if src_node else None,
        )
    else:
        result = (
            _infer_type_from_receiver_expression(receiver_name)
            or _infer_type_from_annotations(source, receiver_name)
        )
        if result is None:
            if src_id.value not in let_maps:
                let_maps[src_id.value] = receiver_bindings(source)
            result = (
                let_maps[src_id.value].get(receiver_name)
                or (receiver_name if re.fullmatch(r"[A-Z]\w*", receiver_name) else None)
                or _infer_type_from_var_name(receiver_name)
            )
    cache[key] = result
    return result


def _enclosing_scopes(caller: Node) -> Iterator[str]:
    """Yield the scope keys under which an import is visible to ``caller``.

    These are its file, its qualified name, and every ``::`` prefix of that
    name, so import bindings can be looked up instead of scanned.
    """
    if caller.source_uri is not None:
        yield caller.source_uri
    qualified = caller.qualified_name
    yield qualified
    end = qualified.find("::")
    while end != -1:
        yield qualified[:end]
        end = qualified.find("::", end + 1)


def _import_candidates(
    graph: Graph, source: NodeId, name: str, modules: ModuleResolver, edge: Edge,
) -> list[NodeId] | None:
    if name in edge.properties.get("call_shadowed_bindings", []):
        return []
    bindings, shadowed = modules.visibility.lookup(source, name)
    if shadowed is not None:
        local = graph.find_by_qname(shadowed + "::" + name)
        owner_id = graph.find_by_qname(shadowed)
        owner = graph.node(owner_id) if owner_id is not None else None
        caller = graph.node(source)
        if (owner is not None and caller is not None
                and name in owner.properties.get("reassigned_bindings", [])
                and any((scope, name) in modules.imports for scope in _enclosing_scopes(caller))):
            return []
        if owner is not None and owner.name == name:
            return [owner_id] if owner_id is not None else []
        return [local] if local is not None else []
    if not bindings:
        return None
    caller = graph.node(source)
    if caller is None or not caller.source_uri:
        return []
    allowed = []
    javascript = splitext(caller.source_uri)[1] in JS_SUFFIXES
    alternatives = []
    for module, original in bindings:
        public = "default" if original == "*" and javascript else original
        targets = modules.resolve(caller.source_uri, module, public)
        alternatives.append(set(targets))
        allowed.extend(targets)
    if len(alternatives) > 1 and any(targets != alternatives[0] for targets in alternatives[1:]):
        return []
    return list(dict.fromkeys(allowed))


def _receiver_parents(graph: Graph) -> dict[str, set[str]]:
    parents: dict[str, set[str]] = {}
    for _, source, target, _edge in graph.edges_of_kind(EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
        child, parent = graph.node(source), graph.node(target)
        if child is not None and parent is not None:
            parents.setdefault(child.name, set()).add(parent.name)
    return parents


class _ReceiverCandidateIndex:
    """Narrow same-name candidates by receiver type and caller file.

    Built lazily per method name for one immutable resolution snapshot. The
    original candidate order is retained so resolution tie-breaking is unchanged.
    """

    def __init__(self, graph: Graph, definitions: dict[str, list[NodeId]]) -> None:
        self.graph = graph
        self.definitions = definitions
        self.indexes: dict[str, tuple[dict[str, list[NodeId]], dict[str, list[NodeId]], dict[NodeId, int]]] = {}

    def narrow(
        self, name: str, candidates: list[NodeId], types: dict[str, int], source: str | None,
    ) -> list[NodeId]:
        # Native resolution supplies the fixed by-name list. Other candidate
        # sequences retain the general path rather than being silently widened.
        if candidates is not self.definitions.get(name):
            return candidates
        if name not in self.indexes:
            by_type: dict[str, list[NodeId]] = {}
            by_file: dict[str, list[NodeId]] = {}
            rank: dict[NodeId, int] = {}
            for position, candidate in enumerate(candidates):
                node = self.graph.node(candidate)
                if node is None:
                    continue
                owner = node.qualified_name.rsplit("::", 1)[0].rsplit("::", 1)[-1]
                by_type.setdefault(owner, []).append(candidate)
                if node.source_uri not in (None, "."):
                    by_file.setdefault(node.source_uri, []).append(candidate)
                rank.setdefault(candidate, position)
            self.indexes[name] = by_type, by_file, rank
        by_type, by_file, rank = self.indexes[name]
        selected = {candidate for owner in types for candidate in by_type.get(owner, ())}
        if source not in (None, "."):
            selected.update(by_file.get(source, ()))
        return sorted(selected, key=rank.__getitem__)


def _receiver_candidates(
    graph: Graph, source: NodeId, edge: Edge, candidates: list[NodeId], name: str,
    receiver_type: str | None,
    parents: dict[str, set[str]],
    modules: ModuleResolver,
    candidate_index: _ReceiverCandidateIndex | None = None,
) -> list[NodeId] | None:
    """Constrain qualified calls before applying name and popularity heuristics.

    A matching method name does not establish ownership. Retain a candidate
    only when its owner agrees with receiver type evidence, or a static
    member assignment in the caller's source file names that receiver.
    ``None`` means the call has no receiver constraint; an empty list means
    the receiver supplies no support for any project candidate.
    """
    receiver = edge.properties.get("call_receiver")
    if not isinstance(receiver, str) or not receiver.strip():
        return None
    caller = graph.node(source)
    if caller is None:
        return []
    allowed: list[NodeId] = []
    root, _, suffix = receiver.partition(".")
    if root in edge.properties.get("call_shadowed_bindings", []):
        return []
    bindings, shadowed = modules.visibility.lookup(source, root)
    root_types = {receiver_type} if receiver_type is not None and not bindings else set()
    javascript = splitext(caller.source_uri or "")[1] in JS_SUFFIXES
    if javascript and shadowed is not None:
        root_id = graph.find_by_qname(shadowed + "::" + root)
        namespace = graph.node(root_id) if root_id is not None else None
        if (namespace is not None and root_id is not None and namespace.kind is NodeKind.MODULE
                and namespace.properties.get("is_namespace")):
            return modules.namespace_members(root_id, ".".join(part for part in (suffix, name) if part))
    method = name
    alternatives = []
    for module, original in bindings:
        start = len(allowed)
        if not caller.source_uri:
            continue
        public = ".".join(part for part in (suffix, method) if part)
        if original not in {"*", "default"} or (original == "default" and not javascript):
            public = original + "." + public
        allowed.extend(modules.resolve(caller.source_uri, module, public))
        class_name = (suffix if original == "*" else original + "." + suffix) if suffix else (
            "default" if original == "*" and javascript else original)
        if class_name != "*":
            # Partial graphs may carry methods without their class node.
            for candidate in candidates:
                node = graph.node(candidate)
                namespace_id = graph.find_by_qname(node.qualified_name.rsplit("::", 1)[0]) if node else None
                namespace = graph.node(namespace_id) if namespace_id is not None else None
                if namespace is not None and namespace.kind is NodeKind.MODULE and namespace.properties.get("is_namespace"):
                    continue  # Namespace exports must pass the visibility checks above.
                if (node is not None and node.source_uri
                        and node.qualified_name.rsplit("::", 1)[0].endswith("::" + class_name.replace(".", "::"))
                        and modules.selects_source(caller.source_uri, module, node.source_uri)):
                    allowed.append(candidate)
            for target in modules.resolve(caller.source_uri, module, class_name):
                node = graph.node(target)
                if node is not None and node.kind is NodeKind.CLASS:
                    allowed.extend(modules.methods(target, method))
        alternatives.append(set(allowed[start:]))
    if len(alternatives) > 1 and any(targets != alternatives[0] for targets in alternatives[1:]):
        return []
    typed_candidates: list[tuple[NodeId, int]] = []
    distances = {name: 0 for name in root_types}
    pending = deque(distances)
    while pending:
        current = pending.popleft()
        for parent in parents.get(current, ()):
            if parent not in distances:
                distances[parent] = distances[current] + 1
                pending.append(parent)
    static_owner = receiver.replace(".", "::")
    receiver_candidates = (candidate_index.narrow(name, candidates, distances, caller.source_uri)
                           if candidate_index is not None else candidates)
    for candidate in receiver_candidates:
        node = graph.node(candidate)
        if node is None:
            continue
        owner = node.qualified_name.rsplit("::", 1)[0]
        distance = distances.get(owner.rsplit("::", 1)[-1])
        static = (node.source_uri == caller.source_uri and caller.source_uri not in (None, ".")
                  and (owner == shadowed + "::" + static_owner if shadowed is not None
                       else owner.endswith("::" + static_owner)))
        # Ownership lookup is only needed for an otherwise eligible candidate.
        # Most same-name methods belong to unrelated types or other files.
        if distance is None and not static:
            continue
        owner_id = graph.find_by_qname(owner)
        namespace = graph.node(owner_id) if owner_id is not None else None
        if namespace is not None and namespace.kind is NodeKind.MODULE and namespace.properties.get("is_namespace"):
            continue  # Type-name heuristics cannot override namespace binding/visibility.
        if distance is not None:
            typed_candidates.append((candidate, distance))
        if static:
            allowed.append(candidate)
    nearest = min((distance for _, distance in typed_candidates), default=None)
    allowed.extend(candidate for candidate, distance in typed_candidates if distance == nearest)
    return list(dict.fromkeys(allowed))


def _inferred_python_targets(
    graph: Graph, caller_id: NodeId, edge: Edge, name: str, receivers: PythonReceivers,
) -> list[NodeId] | None:
    """Prefer inferred receiver types to the name-based rules for Python."""
    receiver = edge.properties.get("call_receiver")
    caller = graph.node(caller_id)
    if (not isinstance(receiver, str) or caller is None
            or not (caller.source_uri or "").endswith((".py", ".pyi"))
            or edge.properties.get("call_shadowed_bindings")):
        return None
    return receivers.targets(caller_id, receiver, name)


@dataclass(slots=True)
class ResolutionIndexes:
    """Only string-based evidence can be shared across graph generations."""

    tokens: dict[str, set[str]]
    imports: dict[tuple[str, str], list[tuple[str, str]]]
    parents: dict[str, set[str]]

    @classmethod
    def build(cls, graph: Graph) -> Self:
        return cls(_build_import_tokens(graph), _build_imported_symbol_modules(graph), _receiver_parents(graph))


def resolve_call_placeholders(
    graph: Graph, indexes: ResolutionIndexes | None = None, visibility: ImportVisibility | None = None,
) -> int:
    """Run native graph-wide selection and apply its mutation plan."""
    caller_impl_ctx = _build_caller_impl_context(graph)
    by_name = _build_by_name(graph)
    candidate_index = _ReceiverCandidateIndex(graph, by_name)
    indexes = indexes or ResolutionIndexes.build(graph)
    visibility = visibility or ImportVisibility(graph, indexes.imports)
    modules = ModuleResolver(visibility, by_name)
    python_receivers = PythonReceivers(graph, modules, by_name)
    callbacks = PythonCallbacks(graph, python_receivers)
    callback_calls: list[tuple[int, int, list[NodeId]]] = []
    node_records = [
        (
            node_id.value,
            ("declaration" if node.properties.get("overload_signature") or node.properties.get("declaration_variant") else
             "macro" if node.properties.get("role") == "macro" else
             "stub" if node.properties.get("_stub") else node.kind.value),
            node.name,
            node.qualified_name,
            node.source_uri,
        )
        for node_id, node in graph.nodes()
    ]
    edge_records = []
    receiver_cache: dict[tuple[int, str], str | None] = {}
    let_maps: dict[int, dict[str, str]] = {}
    constraints = []
    native_calls = set()
    for edge_id, source, target, edge in graph.edge_records():
        # The planner reads CALLS only, including resolved calls for fan-in.
        # Structural/import evidence already travels in the dedicated indexes.
        if edge.kind != EdgeKind.CALLS:
            continue
        target_node = graph.node_by_value(target)
        bare = (
            target_node.qualified_name[6:]
            if target_node is not None
            and target_node.qualified_name.startswith("call::")
            else ""
        )
        scope = edge.properties.get("call_scope")
        receiver_type = None
        allowed = None
        if bare:
            caller = NodeId(source)
            if not edge.properties.get("call_receiver") and (passed := callbacks.targets(caller, bare)):
                callback_calls.append((edge_id, source, passed))
                continue
            allowed = _inferred_python_targets(graph, caller, edge, bare, python_receivers)
            if allowed is None:
                receiver_type = _receiver_type_for_edge(
                    graph, caller, edge, caller_impl_ctx, receiver_cache, let_maps
                )
                allowed = _receiver_candidates(
                    graph, caller, edge, by_name.get(bare, []), bare, receiver_type,
                    indexes.parents, modules, candidate_index,
                )
            if allowed is None:
                allowed = _import_candidates(graph, caller, bare, modules, edge)
            if python_receivers.is_python(caller):
                if (not allowed and not edge.properties.get("call_receiver")
                        and bare not in edge.properties.get("call_shadowed_bindings", [])):
                    allowed = python_receivers.function(caller, bare) or allowed
                if allowed and modules.native.exports:
                    allowed = list(dict.fromkeys(map(modules.native.called, allowed)))
                    # Only import evidence can lead out of Python; a type
                    # guessed from a variable's name cannot.
                    if receiver_type is None and any(map(modules.native.is_native, allowed)):
                        native_calls.add(edge_id)
            if allowed is not None:
                constraints.append((edge_id, [candidate.value for candidate in allowed]))
        edge_records.append(
            (
                edge_id,
                source,
                target,
                edge.kind.value,
                edge.confidence.value,
                scope if isinstance(scope, str) else None,
                receiver_type,
                (should_suppress_call_placeholder(bare)
                 and not edge.properties.get("call_receiver") and allowed is None) if bare else False,
            )
        )
    binding_records = [
        (uri, local, module, original)
        for (uri, local), bindings in indexes.imports.items()
        for module, original in bindings
    ]
    resolutions, stale_edge_ids = plan_call_resolution(
        node_records,
        edge_records,
        [(uri, sorted(tokens)) for uri, tokens in indexes.tokens.items()],
        binding_records,
        constraints,
    )

    for edge_id, source, target, tag, structural in resolutions:
        resolved = (
            Edge.extracted(EdgeKind.CALLS)
            if structural
            else Edge.inferred(EdgeKind.CALLS, 0.7)
        )
        resolved.properties["resolved_from"] = f"call_placeholder::{tag}"
        if edge_id in native_calls:
            resolved.properties["cross_language"] = True
        graph.add_edge(NodeId(source), NodeId(target), resolved)
    for _, source, passed in callback_calls:
        for function in dict.fromkeys(map(modules.native.called, passed)):
            resolved = Edge.inferred(EdgeKind.CALLS, 0.6)
            resolved.properties["resolved_from"] = "call_placeholder::passed_function"
            if modules.native.is_native(function):
                resolved.properties["cross_language"] = True
            graph.add_edge(NodeId(source), function, resolved)
    stale_edge_ids = [*stale_edge_ids, *(edge_id for edge_id, _, _ in callback_calls)]
    if stale_edge_ids:
        graph.remove_edges_by_id([EdgeId(edge_id) for edge_id in stale_edge_ids])
        orphaned = [
            node_id
            for node_id, node in graph.nodes()
            if node.qualified_name.startswith("call::")
            and not any(graph.out_neighbors(node_id))
            and not any(graph.in_neighbors(node_id))
        ]
        graph.remove_nodes(orphaned)
    return len(resolutions) + len(callback_calls)


def shared_resolution_indexes(old: Graph, new: Graph) -> ResolutionIndexes | None:
    """Reuse immutable import/type evidence only when both snapshots agree."""
    kinds = (EdgeKind.IMPORTS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS)

    def signature(graph: Graph) -> list[tuple]:
        records = []
        for _, src, dst, edge in graph.edges_of_kind(*kinds):
            source, target = graph.node(src), graph.node(dst)
            if source is None or target is None:
                continue
            records.append((
                source.qualified_name, source.name, source.source_uri, source.kind,
                target.qualified_name, target.name, edge.kind, edge.properties,
            ))
        return records

    return ResolutionIndexes.build(old) if signature(old) == signature(new) else None
