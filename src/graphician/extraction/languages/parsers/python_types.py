"""File-local Python type evidence, recorded as short expressions.

Call resolution needs to know what ``store`` is in ``store.load_graph()``.
Each scope records how its names get their values, without looking at other
files, so that fragments stay cacheable. ``extraction.python_receivers``
evaluates the expressions once the whole graph is known.

Expressions are valid Python that keeps only what decides a type: arguments
are dropped and literals become ``0``. Reserved calls express the rest:

- ``__type(X)``: an instance described by annotation ``X``
- ``__enter(x)``, ``__aenter(x)``: what ``with x as name`` binds
- ``__iter(x)``, ``__item(x, 1)``: an element of ``x``, and an unpacked one
- ``__generator(x)``: a generator that yields ``x``
- ``__fixture(name)``: the value of a pytest fixture
- ``__self``, ``__cls``: the instance or class a method belongs to
- ``...``: a binding whose type is not known
"""

from __future__ import annotations

import ast

from graphician.core import Graph, Node

from .python_passing import may_hold_function, parameter_positions, passed_functions

UNKNOWN = "..."
LITERAL = "0"
_MAX_EVIDENCE = 4
_MAX_LENGTH = 160
# Calls whose result depends on the type of their first argument.
ARGUMENT_CALLS = frozenset({"enumerate", "iter", "list", "next", "reversed", "set", "sorted", "tuple"})
_PROPERTY_DECORATORS = frozenset({"property", "cached_property"})
# Expressions that bind nothing and contain nothing that could.
_LEAVES = (ast.Name, ast.Constant, ast.expr_context, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.alias)
# Everything else is only searched for the constructs handled by ``_Scope``.
_PLAIN = (ast.Attribute, ast.Call, ast.Expr, ast.If, ast.Compare, ast.BinOp, ast.BoolOp, ast.Subscript, ast.Tuple,
          ast.keyword, ast.Dict, ast.List, ast.JoinedStr, ast.FormattedValue, ast.UnaryOp, ast.IfExp, ast.arguments)
_Function = ast.FunctionDef | ast.AsyncFunctionDef
_Evidence = dict[str, list[str]]


def _dotted_tail(node: ast.expr) -> str:
    if isinstance(node, ast.Call):
        node = node.func
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def _imported_module(call: ast.Call) -> str | None:
    """Read ``import_module("a.b")`` and ``import_module(".b", __name__)``."""
    match call.args:
        case [ast.Constant(value=str(name))] if name and not name.startswith("."):
            return name
        case [ast.Constant(value=str(name)), ast.Name(id="__name__" | "__package__")] if name:
            return name
    return None


def _value(node: ast.expr | None) -> str:
    """Reduce an expression to what decides its type."""
    match node:
        case ast.Constant(value=None):
            return "None"
        case (ast.Constant() | ast.JoinedStr() | ast.List() | ast.Dict() | ast.Set() | ast.ListComp()
              | ast.SetComp() | ast.DictComp() | ast.Compare()):
            return UNKNOWN if isinstance(node, ast.Constant) and node.value is ... else LITERAL
        case ast.Name(id=name):
            return name
        case ast.Attribute(value=base, attr=attr):
            root = _value(base)
            return UNKNOWN if root == UNKNOWN else f"({root}).{attr}" if root == LITERAL else f"{root}.{attr}"
        case ast.Call(func=func, args=args):
            callee = _value(func)
            if callee.rpartition(".")[2] == "import_module" and (module := _imported_module(node)):
                return f"__module({callee}, {module!r})"
            argument = _value(args[0]) if callee in ARGUMENT_CALLS and args else ""
            return UNKNOWN if callee == UNKNOWN else f"{callee}({argument})"
        case ast.Subscript(value=base, slice=index):
            root = _value(base)
            position = index.value if isinstance(index, ast.Constant) and type(index.value) is int else "..."
            return UNKNOWN if root == UNKNOWN else f"{root}[{position}]"
        case ast.Tuple(elts=items) if items and len(items) <= 6:
            return "(" + ", ".join(map(_value, items)) + ",)"
        case ast.Await(value=inner) | ast.NamedExpr(value=inner):
            return _value(inner)
        case ast.BoolOp(values=values):
            return "(" + " or ".join(map(_value, values)) + ")"
        case ast.IfExp(body=body, orelse=orelse):
            return f"({_value(body)} or {_value(orelse)})"
    return UNKNOWN


def _annotation(node: ast.expr) -> str:
    """Render an annotation, reading quoted parts as the types they name."""
    if any(isinstance(part, ast.Constant) and isinstance(part.value, str) for part in ast.walk(node)):
        class Unquote(ast.NodeTransformer):
            def visit_Subscript(self, part: ast.Subscript) -> ast.expr:
                return part if _dotted_tail(part.value) == "Literal" else self.generic_visit(part)  # type: ignore[return-value]

            def visit_Constant(self, part: ast.Constant) -> ast.expr:
                if not isinstance(part.value, str):
                    return part
                try:
                    return ast.parse(part.value.strip(), mode="eval").body
                except (SyntaxError, ValueError):
                    return ast.Constant(...)

        node = Unquote().visit(ast.parse(ast.unparse(node), mode="eval").body)
    return f"__type({ast.unparse(node)})"


class _Scope:
    """Collect the bindings, returns and yields of one lexical scope."""

    def __init__(self, body: list[ast.stmt]) -> None:
        self.names: _Evidence = {}
        self.annotated: _Evidence = {}
        self.returns: list[str] = []
        self.yields: list[str] = []
        self.attributes: list[tuple[str, str, bool]] = []  # ``self.name`` assignments
        self.functions: list[_Function] = []
        self.classes: list[ast.ClassDef] = []
        self.outer: set[str] = set()
        self.imported: set[str] = set()
        self.calls: list[ast.Call] = []
        for statement in body:
            self._visit(statement)

    def bind(self, name: str, value: str) -> None:
        known = self.names.setdefault(name, [])
        value = value if len(value) <= _MAX_LENGTH else UNKNOWN
        if value != "None" and value not in known:
            known.append(value)

    def _target(self, target: ast.expr, value: str) -> None:
        match target:
            case ast.Name(id=name):
                self.bind(name, value)
            case ast.Attribute(value=ast.Name(id="self"), attr=attr):
                self.attributes.append((attr, value, False))
            case ast.Tuple(elts=items) | ast.List(elts=items):
                starred = any(isinstance(item, ast.Starred) for item in items)
                for position, item in enumerate(items):
                    unknown = starred or value == UNKNOWN
                    self._target(item, UNKNOWN if unknown else f"__item({value}, {position})")
            case ast.Starred(value=inner):
                self._target(inner, UNKNOWN)

    def _visit(self, node: ast.AST) -> None:
        if type(node) is ast.Call:
            self.calls.append(node)
        elif not isinstance(node, _PLAIN) and not self._record(node):
            return
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, ast.AST) and not isinstance(item, _LEAVES):
                        self._visit(item)
            elif isinstance(value, ast.AST) and not isinstance(value, _LEAVES):
                self._visit(value)

    def _record(self, node: ast.AST) -> bool:
        """Record what a node binds; return whether to look inside it."""
        match node:
            case ast.FunctionDef() | ast.AsyncFunctionDef():
                self.functions.append(node)
                if node.name in self.names:
                    self.bind(node.name, UNKNOWN)
                return False
            case ast.ClassDef():
                self.classes.append(node)
                if node.name in self.names:
                    self.bind(node.name, UNKNOWN)
                return False
            case ast.Lambda() | ast.ListComp() | ast.SetComp() | ast.DictComp() | ast.GeneratorExp():
                return False
            case ast.Assign(targets=targets, value=value):
                for target in targets:
                    self._target(target, _value(value))
            case ast.AnnAssign(target=ast.Name(id=name), annotation=annotation):
                self.annotated[name] = [_annotation(annotation)]
            case ast.AnnAssign(target=ast.Attribute(value=ast.Name(id="self"), attr=attr), annotation=annotation):
                self.attributes.append((attr, _annotation(annotation), True))
            case ast.NamedExpr(target=target, value=value):
                self._target(target, _value(value))
            case ast.For(target=target, iter=iterable) | ast.AsyncFor(target=target, iter=iterable):
                self._target(target, f"__iter({_value(iterable)})")
            case ast.With(items=items) | ast.AsyncWith(items=items):
                enter = "__enter" if isinstance(node, ast.With) else "__aenter"
                for item in items:
                    if item.optional_vars is not None:
                        self._target(item.optional_vars, f"{enter}({_value(item.context_expr)})")
            case ast.Return(value=value) if value is not None:
                self.returns.append(_value(value))
            case ast.Yield(value=value):
                self.yields.append(_value(value))
            case ast.YieldFrom(value=value):
                self.yields.append(f"__iter({_value(value)})")
            case ast.Global(names=names) | ast.Nonlocal(names=names):
                self.outer.update(names)
            case ast.ExceptHandler(name=str(name)) | ast.MatchAs(name=str(name)) | ast.MatchStar(name=str(name)):
                self.bind(name, UNKNOWN)
            case ast.MatchMapping(rest=str(name)):
                self.bind(name, UNKNOWN)
            case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
                for alias in aliases:
                    name = alias.asname or alias.name.partition(".")[0]
                    self.imported.add(name)
                    if name in self.names:
                        self.bind(name, UNKNOWN)
            case ast.AugAssign(target=ast.Name(id=name)):
                self.bind(name, UNKNOWN)
        return True

    def bound(self) -> set[str]:
        return {*self.names, *self.annotated, *self.imported, *(item.name for item in (*self.functions, *self.classes))}

    def defined(self) -> set[str]:
        """Names that can only be a function, class or import here."""
        return {*self.imported, *(item.name for item in (*self.functions, *self.classes))} - self.names.keys()

    def evidence(self) -> _Evidence:
        """Merge bindings; a declared type outranks the values assigned to it."""
        defined = {item.name for item in (*self.functions, *self.classes)}
        return {
            name: values if len(values) <= _MAX_EVIDENCE and name not in defined else [UNKNOWN]
            for name, values in {**self.names, **self.annotated}.items()
            if name not in self.outer and values
        }


def _parameters(function: _Function, method: bool, fixtures: bool) -> _Evidence:
    """Describe parameters by annotation, position or fixture name."""
    decorators = {_dotted_tail(item) for item in function.decorator_list}
    positional = [*function.args.posonlyargs, *function.args.args]
    result: _Evidence = {}
    if method and positional and "staticmethod" not in decorators:
        first = positional.pop(0)
        is_class = "classmethod" in decorators or function.name in {"__new__", "__init_subclass__", "__class_getitem__"}
        result[first.arg] = ["__cls" if is_class else "__self"]
    for item in (*positional, *function.args.kwonlyargs):
        if item.annotation is not None:
            result[item.arg] = [_annotation(item.annotation)]
        else:
            result[item.arg] = [f"__fixture({item.arg})" if fixtures else UNKNOWN]
    for extra in (function.args.vararg, function.args.kwarg):
        if extra is not None:
            result[extra.arg] = [UNKNOWN]
    return result


def _outside(expression: str, values: _Evidence, local: set[str], visible: set[str], depth: int = 0) -> str:
    """Rewrite an expression so that it no longer refers to local names.

    Other files read returned values and attributes, and local bindings are
    not part of a file's interface. An expression that starts from a name no
    ``visible`` scope binds, such as a builtin, says nothing about a type.
    """
    try:
        tree = ast.parse(expression, mode="eval").body
    except SyntaxError:
        return UNKNOWN
    for part in ast.walk(tree):
        if isinstance(part, ast.Call) and isinstance(part.func, ast.Name) and part.func.id in {"__type", "__fixture"}:
            return expression  # Annotations are read in the enclosing scope.
    used = {part.id for part in ast.walk(tree) if isinstance(part, ast.Name)}
    names = used & local
    if any(name not in visible and not name.startswith("__") for name in used - names):
        return UNKNOWN
    if not names:
        return expression
    if depth == 4:
        return UNKNOWN
    replacements: dict[str, ast.expr] = {}
    for name in names:
        known = [_outside(item, values, local, visible, depth + 1) for item in values.get(name, [UNKNOWN])]
        if UNKNOWN in known or not known:
            return UNKNOWN
        replacements[name] = ast.parse("(" + " or ".join(known) + ")", mode="eval").body

    class Substitute(ast.NodeTransformer):
        def visit_Name(self, part: ast.Name) -> ast.expr:
            return replacements.get(part.id, part)

    return ast.unparse(Substitute().visit(tree))


def _useful(evidence: _Evidence) -> _Evidence:
    """Drop names that say nothing about project types."""
    return {name: values for name, values in evidence.items()
            if not all(value in {UNKNOWN, LITERAL, "None"} for value in values)}


def _merge(values: list[str]) -> list[str]:
    unique = [value for value in dict.fromkeys(values) if value != "None"]
    return [UNKNOWN] if UNKNOWN in unique or len(unique) > _MAX_EVIDENCE else unique


def _definition(graph: Graph, qname: str, line: int, source_uri: str) -> Node | None:
    """Find the node for a definition; repeated names carry their line."""
    for candidate in (qname, f"{qname}@{line}"):
        node_id = graph.find_by_qname(candidate)
        node = graph.node(node_id) if node_id is not None else None
        if (node is not None and node.source_uri == source_uri
                and (node.line_start or 0) <= line <= (node.line_end or 0) + 1):
            return node
    return None


def apply_python_types(graph: Graph, file_qn: str, tree: ast.Module, source_uri: str) -> None:
    """Attach ``value_types``, ``returns`` and ``attribute_types`` to scopes."""
    file_id = graph.find_by_qname(file_qn)
    file_node = graph.node(file_id) if file_id is not None else None
    if file_node is None:
        return
    module = _Scope(tree.body)
    rebound: set[str] = set()
    visible = module.bound() | ARGUMENT_CALLS
    callables = {file_qn: (module.defined(), module.defined())}  # Functions and classes, then possible modules.
    parameters: dict[str, tuple[Node, dict[str, int | None], set[str]]] = {}
    pending: list[tuple[_Function | ast.ClassDef, str, bool, set[str], _Scope | None]] = [
        (item, file_qn, False, visible, None) for item in (*module.functions, *module.classes)]
    while pending:
        item, owner, method, visible, known = pending.pop()
        qname = owner + "::" + item.name
        node = _definition(graph, qname, item.lineno, source_uri)
        scope = known or _Scope(item.body)
        rebound |= scope.outer & set(scope.names)
        if isinstance(item, ast.ClassDef):
            methods = [(child, _Scope(child.body)) for child in scope.functions]
            if node is not None:
                attributes = _class_attributes(scope, methods, visible | scope.bound())
                if attributes:
                    node.properties["attribute_types"] = attributes
            callables[qname] = callables[owner]  # Class names are not visible in methods.
            pending.extend((child, qname, True, visible, inner) for child, inner in methods)
            pending.extend((child, qname, False, visible, None) for child in scope.classes)
            continue
        nested = visible | scope.bound()
        _record_passing(item, scope, node, qname, owner, method, nested, callables, parameters)
        pending.extend((child, qname, False, nested, None) for child in (*scope.functions, *scope.classes))
        if node is None:
            continue
        values = _function_values(item, scope, method)
        if values:
            node.properties["value_types"] = values
        returns = _returned(item, scope, values, visible)
        if returns:
            node.properties["returns"] = returns
    names, roots = callables[file_qn]
    if passes := passed_functions(module.calls, names, roots, visible, _value, UNKNOWN):
        file_node.properties["passes"] = passes
    for node, positions, used in parameters.values():
        if used:
            node.properties["called_parameters"] = {name: positions[name] for name in positions if name in used}
    values = module.evidence()
    values.update({name: [UNKNOWN] for name in rebound & set(values)})
    if values := _useful(values):
        file_node.properties["value_types"] = values


def _record_passing(
    function: _Function, scope: _Scope, node: Node | None, qname: str, owner: str, method: bool, visible: set[str],
    callables: dict[str, tuple[set[str], set[str]]],
    parameters: dict[str, tuple[Node, dict[str, int | None], set[str]]],
) -> None:
    """Note the functions passed in one scope and the parameters it calls."""
    static = "staticmethod" in {_dotted_tail(item) for item in function.decorator_list}
    positions = parameter_positions(function, method, static)
    arguments = {item.arg for item in ast.walk(function.args) if isinstance(item, ast.arg)}
    outer_names, outer_roots = callables[owner]
    hidden = arguments | scope.names.keys() | scope.annotated.keys()
    names, roots = outer_names - hidden | scope.defined(), outer_roots - hidden | scope.defined()
    callables[qname] = names, roots
    first = next(iter(arguments - positions.keys()), None) if method and not static else None
    own = {first} if first in {"self", "cls"} else set()
    holders = {item.arg for item in (*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs)
               if item.arg in positions and may_hold_function(item)}
    passes = passed_functions(
        scope.calls, names | holders, roots | own, visible | arguments, _value, UNKNOWN)
    if node is not None:
        parameters[qname] = node, positions, set()
        defaults = [*zip(reversed([*function.args.posonlyargs, *function.args.args]), reversed(function.args.defaults), strict=False),
                    *zip(function.args.kwonlyargs, function.args.kw_defaults, strict=True)]
        passes.extend(["", item.arg, default.id] for item, default in defaults
                      if isinstance(default, ast.Name) and default.id in outer_names)
        if passes:
            node.properties["passes"] = passes
        parameters[qname][2].update(
            value for callee, _, value in passes if callee and isinstance(value, str) and value in positions)
    local = hidden | scope.defined()
    for call in scope.calls:
        if not isinstance(call.func, ast.Name):
            continue
        name = call.func.id
        if name in positions:
            if qname in parameters:
                parameters[qname][2].add(name)
        elif name not in local:
            # A nested function, such as a decorator's wrapper, calls outer parameters.
            level = owner
            while level in parameters and name not in parameters[level][1]:
                level = level.rpartition("::")[0]
            if level in parameters:
                parameters[level][2].add(name)


def _function_values(function: _Function, scope: _Scope, method: bool) -> _Evidence:
    decorators = {_dotted_tail(item) for item in function.decorator_list}
    values = scope.evidence()
    for name, known in _parameters(function, method, function.name.startswith("test") or "fixture" in decorators).items():
        assigned = values.get(name, []) if name not in scope.annotated else []
        values[name] = _merge([*known, *assigned]) if assigned else known
    return {name: known for name, known in values.items() if known != [UNKNOWN]}


def _returned(function: _Function, scope: _Scope, values: _Evidence, visible: set[str]) -> list[str]:
    """Describe a call's result, by annotation or by what the body returns."""
    if function.returns is not None:
        first = next(iter((*function.args.posonlyargs, *function.args.args)), None)
        own = values.get(first.arg, [""])[0] if first is not None else ""
        if (own in {"__self", "__cls"} and first is not None and first.annotation is not None
                and ast.dump(first.annotation) == ast.dump(function.returns)):
            return [own]  # ``def __enter__(self: T) -> T`` predates ``Self``.
        declared = _annotation(function.returns)
        return [] if declared == "__type(None)" else [declared]
    local = set(scope.names) | set(scope.annotated) | {item.arg for item in ast.walk(function.args) if isinstance(item, ast.arg)}
    local |= {item.name for item in (*scope.functions, *scope.classes)}
    results = _merge([_outside(item, values, local, visible) for item in (scope.yields or scope.returns)])
    if not _useful({"": results}):
        return []
    return [f"__generator({item})" for item in results] if scope.yields else results


def _class_attributes(scope: _Scope, methods: list[tuple[_Function, _Scope]], visible: set[str]) -> _Evidence:
    """Merge class-level declarations with what methods assign to ``self``."""
    declared = dict(scope.annotated)
    assigned: _Evidence = {name: list(values) for name, values in scope.names.items()}
    for function, inner in methods:
        values = _function_values(function, inner, True)
        local = set(inner.names) | set(inner.annotated) | {item.arg for item in ast.walk(function.args) if isinstance(item, ast.arg)}
        if {_dotted_tail(item) for item in function.decorator_list} & _PROPERTY_DECORATORS:
            declared[function.name] = _returned(function, inner, values, visible) or [UNKNOWN]
        for name, value, is_declared in inner.attributes:
            if is_declared:
                declared.setdefault(name, [value])
            else:
                assigned.setdefault(name, []).append(_outside(value, values, local, visible))
    return _useful({name: _merge(values) for name, values in {**assigned, **declared}.items()})
