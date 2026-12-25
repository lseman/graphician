"""Infer what a Python call's receiver is, and so which method it reaches.

``languages.parsers.python_types`` records how each scope's names get their
values. This module evaluates those expressions against the whole graph:
through imports, constructors, annotations, return values, attributes, context
managers, iteration and pytest fixtures. It never guesses from a name. When
evidence is missing or contradictory the answer is ``None`` and the caller
falls back to its other rules.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import PurePosixPath

from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind
from .import_resolution import ModuleResolver
from .languages.parsers.python_types import ARGUMENT_CALLS

_MAX_DEPTH = 24
_MAPPINGS = frozenset({"dict", "Dict", "Mapping", "MutableMapping", "defaultdict", "DefaultDict", "OrderedDict"})
_GENERATORS = frozenset({"Iterator", "Generator", "Iterable", "AsyncIterator", "AsyncGenerator", "AsyncIterable"})
_CONTAINERS = _MAPPINGS | _GENERATORS | {
    "list", "List", "set", "Set", "frozenset", "FrozenSet", "tuple", "Tuple", "deque", "Deque",
    "Sequence", "MutableSequence", "Collection", "AbstractSet", "MutableSet", "Reversible",
    "KeysView", "ValuesView",
}
_BUILTIN_TYPES = frozenset({
    "bool", "bytearray", "bytes", "complex", "float", "int", "memoryview", "object", "open", "range", "slice", "str",
})
_TRANSPARENT = frozenset({"Annotated", "ClassVar", "Final", "InitVar", "NotRequired", "ReadOnly", "Required"})
_MANAGERS = frozenset({"contextmanager", "asynccontextmanager"})


@dataclass(frozen=True, slots=True)
class _Type:
    """An abstract value.

    ``kind`` is one of: ``instance``, ``class``, ``super`` (of project class
    ``node``); ``function`` (project callable ``node``, bound to ``items``);
    ``module`` (``name`` as seen from file ``uri``); ``container`` (builtin
    ``name`` holding ``items``); ``bound`` (method ``name`` of a container);
    ``manager`` (a context manager entering ``items``); ``union``; ``none``;
    ``external`` (an object no project class describes); and
    ``external_class``.
    """

    kind: str
    node: NodeId | None = None
    name: str = ""
    uri: str = ""
    items: tuple[_Type | None, ...] = ()


_NONE = _Type("none")
_EXTERNAL = _Type("external")
_EXTERNAL_CLASS = _Type("external_class")


@lru_cache(maxsize=16384)
def _parsed(expression: str) -> ast.expr | None:
    try:
        return ast.parse("(" + expression + "\n)", mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return None


def _join(types: Iterable[_Type | None]) -> _Type | None:
    """Combine alternatives. One unknown alternative makes the result unknown."""
    members: dict[_Type, None] = {}
    empty = True
    for item in types:
        empty = False
        if item is None:
            return None
        for member in (item.items if item.kind == "union" else (item,)):
            if member is not None and member is not _NONE:
                members[member] = None
    if not members:
        return None if empty else _NONE
    return next(iter(members)) if len(members) == 1 else _Type("union", items=tuple(members))


class PythonReceivers:
    """Evaluate receivers for one immutable graph snapshot."""

    def __init__(self, graph: Graph, modules: ModuleResolver, by_name: dict[str, list[NodeId]]) -> None:
        self.graph = graph
        self.modules = modules
        self.by_name = by_name
        self.names: dict[tuple[NodeId, str], _Type | None] = {}
        self.results: dict[tuple[NodeId, _Type | None], _Type | None] = {}
        self.attributes: dict[tuple[NodeId, str], _Type | None] = {}
        self.receivers: dict[tuple[NodeId, str], _Type | None] = {}
        self.active: set[tuple] = set()

    def targets(self, caller: NodeId, receiver: str, method: str) -> list[NodeId] | None:
        """Return the project methods ``receiver.method()`` can reach.

        ``[]`` means the receiver is known not to be a project object, and
        ``None`` that nothing reliable is known about it.
        """
        key = caller, receiver
        if key not in self.receivers:
            tree = _parsed(receiver)
            self.receivers[key] = self._evaluate(tree, caller, None, 0) if tree is not None else None
        found = self.receivers[key]
        if found is not None and found.kind == "module":
            return self._callable(self._member(found, method, 0))
        if found is None or found.kind in { "none", "bound", "function", "manager"}:
            return None
        members = found.items if found.kind == "union" else (found,)
        if all(item is not None and item.kind in {"external", "container"} for item in members):
            return []
        reached: dict[NodeId, None] = {}
        for item in members:
            if item is not None and item.kind in {"instance", "class", "super"}:
                target = self._method(item, method)
                if target is not None:
                    reached[target] = None
        # Several overriding methods are a choice the evidence cannot make.
        return list(reached) if len(reached) == 1 else None

    def is_python(self, caller: NodeId) -> bool:
        node = self.graph.node(caller)
        return node is not None and (node.source_uri or "").endswith((".py", ".pyi"))

    def function(self, caller: NodeId, name: str) -> list[NodeId] | None:
        """Return what calling a variable such as ``run = module.start`` reaches."""
        return self._callable(self._name(caller, name, 0))

    def parent(self, scope: NodeId) -> NodeId | None:
        return self._parent(scope)

    def callable_value(self, scope: NodeId, expression: str) -> NodeId | None:
        """Return the one project function or class an expression names."""
        tree = _parsed(expression)
        found = self._callable(self._evaluate(tree, scope, None, 0)) if tree is not None else None
        return found[0] if found else None

    def called(self, scope: NodeId, expression: str) -> tuple[NodeId, bool] | None:
        """Return the function a call runs, and whether ``self`` is passed explicitly."""
        tree = _parsed(expression)
        found = self._evaluate(tree, scope, None, 0) if tree is not None else None
        if found is None or found.node is None:
            return None
        if found.kind in {"class", "instance"}:
            method = self._method(found, "__init__" if found.kind == "class" else "__call__")
            return (method, False) if method is not None else None
        if found.kind != "function":
            return None
        node = self.graph.node(found.node)
        decorators = str(node.properties.get("decorators", "")) if node is not None else ""
        through_class = bool(found.items) and found.items[0] is not None and found.items[0].kind == "class"
        return found.node, through_class and "classmethod" not in decorators and "staticmethod" not in decorators

    @staticmethod
    def _callable(found: _Type | None) -> list[NodeId] | None:
        return ([found.node] if found is not None and found.kind in {"function", "class"}
                and found.node is not None else None)

    # ── Graph access ─────────────────────────────────────────────────

    def _method(self, owner: _Type, name: str) -> NodeId | None:
        assert owner.node is not None
        found = (self.modules.methods(owner.node, name) if owner.kind != "super"
                 else self.modules.methods(owner.node, name, inherited=True))
        node = self.graph.node(found[0]) if found else None
        return found[0] if node is not None and node.kind in {NodeKind.METHOD, NodeKind.FUNCTION} else None

    def _parent(self, scope: NodeId) -> NodeId | None:
        node = self.graph.node(scope)
        return self.graph.find_by_qname(node.qualified_name.rpartition("::")[0]) if node is not None else None

    def _enclosing_class(self, scope: NodeId) -> NodeId | None:
        current: NodeId | None = scope
        while current is not None:
            node = self.graph.node(current)
            if node is None:
                return None
            if node.kind is NodeKind.CLASS:
                return current
            current = self._parent(current)
        return None

    def _definition(self, target: NodeId) -> _Type | None:
        node = self.graph.node(target)
        if node is None:
            return None
        if node.kind is NodeKind.CLASS:
            return _Type("class", target)
        return _Type("function", target) if node.kind in {NodeKind.FUNCTION, NodeKind.METHOD} else None

    # ── Names ────────────────────────────────────────────────────────

    def _name(self, scope: NodeId, name: str, depth: int) -> _Type | None:
        key = scope, name
        if key in self.names:
            return self.names[key]
        marker = ("name", *key)
        if marker in self.active or depth > _MAX_DEPTH:
            return None
        self.active.add(marker)
        try:
            result = self._find_name(scope, name, depth)
        finally:
            self.active.discard(marker)
        # Results cut short by recursion depend on where evaluation started.
        if result is not None or not self.active:
            self.names[key] = result
        return result

    def _find_name(self, scope: NodeId, name: str, depth: int) -> _Type | None:
        node = self.graph.node(scope)
        if node is None or not node.source_uri:
            return None
        bindings, owner_name = self.modules.visibility.lookup(scope, name)
        if bindings:
            return _join([self._imported(node.source_uri, module, original, depth + 1)
                          for module, original in bindings])
        if owner_name is None:
            if name in _CONTAINERS:
                return _Type("container_class", name=name)
            return _EXTERNAL_CLASS if name in _BUILTIN_TYPES else None
        owner_id = self.graph.find_by_qname(owner_name)
        owner = self.graph.node(owner_id) if owner_id is not None else None
        if owner is None or owner_id is None:
            return None
        evidence = owner.properties.get("attribute_types" if owner.kind is NodeKind.CLASS else "value_types", {}).get(name)
        definition = self.graph.find_by_qname(owner_name + "::" + name)
        if evidence:
            return self._all(evidence, owner_id, None, depth + 1) if definition is None else None
        return self._definition(definition) if definition is not None else None

    def _imported(self, uri: str, module: str, original: str, depth: int) -> _Type | None:
        if original == "*":
            return _Type("module", name=module, uri=uri)
        return self._module_member(uri, module, original, depth)

    def _module_member(self, uri: str, module: str, name: str, depth: int) -> _Type | None:
        """Find a module's class, function, variable, re-export or submodule."""
        if depth > _MAX_DEPTH:
            return None
        found = self.modules.resolve(uri, module, name)
        if found:
            return self._definition(found[0])
        files = self.modules.path_index.candidates(module, uri)
        submodule = module.rstrip(".") + "." + name if module.strip(".") else module + name
        for candidate in files:
            for file in self.modules.files_by_uri.get(candidate, ()):
                file_id = self.graph.find_by_qname(file.qualified_name)
                if file_id is None:
                    continue
                evidence = file.properties.get("value_types", {}).get(name)
                if evidence:
                    return self._all(evidence, file_id, None, depth + 1)
                for target, original in self.modules.imports.get((candidate, name), ()):
                    if (target, original) != (module, name):
                        return self._imported(candidate, target, original, depth + 1)
        if self.modules.path_index.candidates(submodule, uri) or (
                files and submodule.rpartition(".")[2] in self.modules.native.exports):
            return _Type("module", name=submodule, uri=uri)
        if files or module.startswith("."):
            return None
        if name in _CONTAINERS:
            return _Type("container_class", name=name)
        return _EXTERNAL_CLASS if name[:1].isupper() and name not in {"Any", "Self", "TypeVar"} else None

    def _fixture(self, scope: NodeId, name: str, depth: int) -> _Type | None:
        """Find the closest pytest fixture: the file, then outer conftests."""
        node = self.graph.node(scope)
        if node is None or not node.source_uri:
            return None
        folder = PurePosixPath(node.source_uri).parent
        best: tuple[int, NodeId] | None = None
        for candidate in self.by_name.get(name, ()):
            found = self.graph.node(candidate)
            if candidate == scope or found is None or not found.source_uri or "fixture" not in str(found.properties.get("decorators", "")):
                continue
            path = PurePosixPath(found.source_uri)
            if found.source_uri == node.source_uri:
                rank = 1_000_000 + len(found.qualified_name)
            elif path.name == "conftest.py" and folder.is_relative_to(path.parent):
                rank = len(path.parent.parts)
            else:
                continue
            if best is None or rank > best[0]:
                best = rank, candidate
        if best is None:
            return None
        result = self._returned(best[1], None, depth + 1)
        if result is not None and result.kind == "container" and result.name in _GENERATORS:
            return result.items[0] if result.items else None
        return result

    # ── Expressions ──────────────────────────────────────────────────

    def _all(self, evidence: list[str], scope: NodeId, owner: _Type | None, depth: int) -> _Type | None:
        return _join([self._evaluate(tree, scope, owner, depth) if (tree := _parsed(item)) is not None else None
                      for item in evidence])

    def _self(self, scope: NodeId, owner: _Type | None, kind: str) -> _Type | None:
        if owner is not None and owner.kind in {"instance", "class"}:
            return _Type(kind, owner.node)
        enclosing = self._enclosing_class(scope)
        return _Type(kind, enclosing) if enclosing is not None else None

    def _evaluate(self, node: ast.expr, scope: NodeId, owner: _Type | None, depth: int) -> _Type | None:
        """Evaluate a value expression as seen from ``scope``."""
        if depth > _MAX_DEPTH:
            return None
        depth += 1
        match node:
            case ast.Name(id="__self"):
                return self._self(scope, owner, "instance")
            case ast.Name(id="__cls"):
                return self._self(scope, owner, "class")
            case ast.Name(id=name):
                return self._name(scope, name, depth)
            case ast.Constant(value=None):
                return _NONE
            case ast.Constant(value=value):
                return None if value is ... else _EXTERNAL
            case ast.JoinedStr() | ast.List() | ast.Dict() | ast.Set() | ast.ListComp() | ast.SetComp() | ast.DictComp():
                return _EXTERNAL
            case ast.Tuple(elts=items):
                return _Type("container", name="tuple", items=tuple(self._evaluate(item, scope, owner, depth) for item in items))
            case ast.Attribute(value=base, attr=attr):
                return self._member(self._evaluate(base, scope, owner, depth), attr, depth)
            case ast.Subscript(value=base, slice=index):
                position = index.value if isinstance(index, ast.Constant) and type(index.value) is int else None
                return self._item(self._evaluate(base, scope, owner, depth), position)
            case ast.BoolOp(values=values):
                return _join([self._evaluate(item, scope, owner, depth) for item in values])
            case ast.IfExp(body=body, orelse=orelse):
                return _join([self._evaluate(item, scope, owner, depth) for item in (body, orelse)])
            case ast.Await(value=inner) | ast.NamedExpr(value=inner):
                return self._evaluate(inner, scope, owner, depth)
            case ast.Call(func=ast.Name(id=name), args=[first, *rest]) if name.startswith("__"):
                return self._special(name, first, rest, scope, owner, depth)
            case ast.Call(func=ast.Name(id="super")):
                enclosing = self._enclosing_class(scope)
                return _Type("super", enclosing) if enclosing is not None else None
            case ast.Call(func=ast.Name(id=name), args=[first, *_]) if (
                    name in ARGUMENT_CALLS and self.modules.visibility.lookup(scope, name) == ([], None)):
                element = self._element(self._evaluate(first, scope, owner, depth), depth)
                if name == "next":
                    return element
                if name == "enumerate":
                    element = _Type("container", name="tuple", items=(_EXTERNAL, element))
                return _Type("container", name="Iterable", items=(element,))
            case ast.Call(func=func):
                return self._call(self._evaluate(func, scope, owner, depth), depth)
        return None

    def _special(self, name: str, first: ast.expr, rest: list[ast.expr], scope: NodeId,
                 owner: _Type | None, depth: int) -> _Type | None:
        if name == "__type":
            return self._annotated(first, scope, owner, depth)
        if name == "__fixture" and isinstance(first, ast.Name):
            return self._fixture(scope, first.id, depth)
        if name == "__module":
            return self._dynamic_import(first, rest, scope)
        value = self._evaluate(first, scope, owner, depth)
        if name == "__generator":
            return _Type("container", name="Iterator", items=(value,))
        if name == "__iter":
            return self._element(value, depth)
        if name == "__item":
            position = rest[0].value if rest and isinstance(rest[0], ast.Constant) else None
            return self._item(value, position) if isinstance(position, int) else None
        if name in {"__enter", "__aenter"} and value is not None:
            if value.kind == "manager":
                return value.items[0]
            if value.kind == "instance":
                return self._call_method(value, name + "__", depth)
        return None

    def _dynamic_import(self, function: ast.expr, rest: list[ast.expr], scope: NodeId) -> _Type | None:
        root = function.value if isinstance(function, ast.Attribute) else function
        node = self.graph.node(scope)
        if not isinstance(root, ast.Name) or node is None or not rest or not isinstance(rest[0], ast.Constant):
            return None
        origin = ("importlib", "*" if isinstance(function, ast.Attribute) else "import_module")
        if self.modules.visibility.lookup(scope, root.id)[0] != [origin]:
            return None
        return _Type("module", name=str(rest[0].value), uri=node.source_uri or "")

    def _call_method(self, owner: _Type, name: str, depth: int) -> _Type | None:
        method = self._method(owner, name)
        return self._returned(method, owner, depth) if method is not None else None

    def _call(self, called: _Type | None, depth: int) -> _Type | None:
        if called is None:
            return None
        match called.kind:
            case "class":
                return _Type("instance", called.node)
            case "external_class":
                return _EXTERNAL
            case "container_class":
                return _Type("container", name=called.name)
            case "function" if called.node is not None:
                return self._returned(called.node, called.items[0] if called.items else None, depth)
            case "instance":
                return self._call_method(called, "__call__", depth)
            case "bound":
                return self._container_result(called)
            case "union":
                return _join([self._call(item, depth) for item in called.items])
        return None

    def _returned(self, function: NodeId, owner: _Type | None, depth: int) -> _Type | None:
        key = function, owner
        if key in self.results:
            return self.results[key]
        node = self.graph.node(function)
        marker = ("result", *key)
        if node is None or marker in self.active or depth > _MAX_DEPTH:
            return None
        self.active.add(marker)
        try:
            result = self._all(node.properties.get("returns", []), function, owner, depth + 1)
        finally:
            self.active.discard(marker)
        if result is not None and any(name in str(node.properties.get("decorators", "")) for name in _MANAGERS):
            result = _Type("manager", items=result.items[:1]) if result.kind == "container" and result.items else None
        if result is not None or not self.active:
            self.results[key] = result
        return result

    def _member(self, base: _Type | None, name: str, depth: int) -> _Type | None:
        if base is None:
            return None
        match base.kind:
            case "module":
                return self._module_member(base.uri, base.name, name, depth)
            case "container":
                return _Type("bound", name=name, items=(base,))
            case "instance" | "class" | "super" if base.node is not None:
                found = self._attribute(base.node, name, depth) if base.kind != "super" else None
                if found is not None:
                    return found
                method = self._method(base, name)
                if method is not None:
                    receiver = _Type("instance", base.node) if base.kind == "super" else base
                    return _Type("function", method, items=(receiver,))
                nested = self.modules.methods(base.node, name) if base.kind != "super" else []
                return self._definition(nested[0]) if nested else None
            case "union":
                return _join([self._member(item, name, depth) for item in base.items])
        return None

    def _attribute(self, owner: NodeId, name: str, depth: int) -> _Type | None:
        """Evaluate an attribute in the nearest class that declares it."""
        key = owner, name
        if key in self.attributes:
            return self.attributes[key]
        marker = ("attribute", *key)
        if marker in self.active:
            return None
        self.active.add(marker)
        try:
            result = None
            for current in self.modules.ancestry(owner):
                node = self.graph.node(current)
                evidence = node.properties.get("attribute_types", {}).get(name) if node is not None else None
                if evidence:
                    result = self._all(evidence, current, _Type("instance", owner), depth + 1)
                    break
                if node is not None and self.graph.find_by_qname(node.qualified_name + "::" + name) is not None:
                    break
        finally:
            self.active.discard(marker)
        if result is not None or not self.active:
            self.attributes[key] = result
        return result

    # ── Containers ───────────────────────────────────────────────────

    def _element(self, value: _Type | None, depth: int) -> _Type | None:
        if value is None or depth > _MAX_DEPTH:
            return None
        if value.kind == "container":
            if value.name in {"tuple", "Tuple"}:
                return _join(value.items) if value.items else None
            return value.items[0] if value.items else None
        if value.kind == "instance":
            return self._element(self._call_method(value, "__iter__", depth + 1), depth + 1)
        return None

    @staticmethod
    def _item(value: _Type | None, position: int | None) -> _Type | None:
        if value is None:
            return None
        if value.kind in {"class", "container_class", "external_class"}:
            return value  # ``Stack[int]`` is still the class.
        if value.kind != "container" or not value.items:
            return None
        if value.name in {"tuple", "Tuple"}:
            if position is None:
                return _join(value.items)
            return value.items[position] if -len(value.items) <= position < len(value.items) else None
        if value.name in _MAPPINGS:
            return value.items[1] if len(value.items) > 1 else None
        return value.items[0] if value.name not in _GENERATORS else None

    @staticmethod
    def _container_result(bound: _Type) -> _Type | None:
        container = bound.items[0]
        if container is None or not container.items:
            return None
        items = container.items
        if container.name in _MAPPINGS and len(items) > 1:
            match bound.name:
                case "values":
                    return _Type("container", name="Iterable", items=(items[1],))
                case "keys":
                    return _Type("container", name="Iterable", items=(items[0],))
                case "items":
                    pair = _Type("container", name="tuple", items=items[:2])
                    return _Type("container", name="Iterable", items=(pair,))
                case "get" | "pop" | "setdefault":
                    return items[1]
                case "copy":
                    return container
        elif container.name not in {"tuple", "Tuple"}:
            if bound.name in {"pop", "popleft", "__next__"}:
                return items[0]
            if bound.name in {"copy", "union", "intersection", "difference"}:
                return container
        return None

    # ── Annotations ──────────────────────────────────────────────────

    def _annotated(self, node: ast.expr, scope: NodeId, owner: _Type | None, depth: int) -> _Type | None:
        """Evaluate an annotation to the value it describes."""
        if depth > _MAX_DEPTH:
            return None
        depth += 1
        match node:
            case ast.Constant(value=None):
                return _NONE
            case ast.Name(id="Self"):
                return self._self(scope, owner, "instance")
            case ast.Name() | ast.Attribute():
                # Parameters and results are annotated in the enclosing scope,
                # where the function's own names are not visible.
                outer = scope
                current = self.graph.node(scope)
                if current is not None and current.kind in {NodeKind.FUNCTION, NodeKind.METHOD}:
                    outer = self._parent(scope) or scope
                found = self._evaluate(node, outer, owner, depth)
                if found is None and outer != scope:
                    found = self._evaluate(node, scope, owner, depth)
                return self._call(found, depth) if found is not None and found.kind in {
                    "class", "external_class", "container_class"} else None
            case ast.BinOp(op=ast.BitOr(), left=left, right=right):
                return _join([self._annotated(item, scope, owner, depth) for item in (left, right)])
            case ast.Subscript(value=base, slice=index):
                name = base.attr if isinstance(base, ast.Attribute) else base.id if isinstance(base, ast.Name) else ""
                parts = index.elts if isinstance(index, ast.Tuple) else [index]
                if name == "Optional":
                    return self._annotated(index, scope, owner, depth)
                if name == "Union":
                    return _join([self._annotated(item, scope, owner, depth) for item in parts])
                if name in _TRANSPARENT:
                    return self._annotated(parts[0], scope, owner, depth)
                if name in {"Callable", "Literal"}:
                    return _EXTERNAL
                if name in {"type", "Type"}:
                    held = self._annotated(index, scope, owner, depth)
                    return _Type("class", held.node) if held is not None and held.kind == "instance" else None
                outer_type = self._annotated(base, scope, owner, depth)
                if outer_type is not None and outer_type.kind == "container":
                    items = [None if isinstance(item, ast.Constant) and item.value is ... else
                             self._annotated(item, scope, owner, depth) for item in parts]
                    if name in {"tuple", "Tuple"} and len(parts) == 2 and isinstance(parts[1], ast.Constant) and parts[1].value is ...:
                        return _Type("container", name="Sequence", items=(items[0],))
                    return _Type("container", name=outer_type.name, items=tuple(items))
                return outer_type
        return None
