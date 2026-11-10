"""Experimental bounded Python statement-site def/use analysis.

This is independent of the indexed entity graph. It models structured branches,
loops, break/continue and returns, but reports unsupported syntax instead of
claiming general Python semantics. It never executes the analyzed source.
"""

from __future__ import annotations

import ast
import textwrap
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

State = dict[str, frozenset[int]]
Flows = dict[str, State]
SiteNode = ast.stmt | ast.arg | ast.expr | ast.ExceptHandler | ast.pattern


class StatementAnalysisLimitError(ValueError):
    """Analysis exceeded its explicit node or work budget."""


def _stores(node: ast.AST) -> set[str]:
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, (ast.Tuple, ast.List)):
        return set().union(*(_stores(item) for item in node.elts))
    if isinstance(node, ast.Starred):
        return _stores(node.value)
    return set()


def _local_target(node: ast.AST) -> bool:
    """Every leaf must be a lexical binding, including mixed unpacking targets."""
    if isinstance(node, ast.Name):
        return True
    if isinstance(node, (ast.Tuple, ast.List)):
        return all(_local_target(item) for item in node.elts)
    if isinstance(node, ast.Starred):
        return _local_target(node.value)
    return False


def _pattern_names(pattern: ast.pattern) -> set[str]:
    names = set()
    for part in ast.walk(pattern):
        if isinstance(part, (ast.MatchAs, ast.MatchStar)) and part.name is not None:
            names.add(part.name)
        elif isinstance(part, ast.MatchMapping) and part.rest is not None:
            names.add(part.rest)
    return names


def _literal_bindings(target: ast.AST, value: ast.AST) -> list[tuple[ast.Name, ast.AST]] | None:
    """Project fixed literal unpacking; unknown shapes retain conservative grouping."""
    if isinstance(value, ast.Starred):
        return None
    if isinstance(target, ast.Name):
        return [(target, value)]
    if not isinstance(target, (ast.Tuple, ast.List)) or not isinstance(value, (ast.Tuple, ast.List)):
        return None
    if any(isinstance(item, ast.Starred) for item in value.elts):
        return None  # RHS expansions do not establish component positions.
    stars = [index for index, item in enumerate(target.elts) if isinstance(item, ast.Starred)]
    if not stars:
        if len(target.elts) != len(value.elts):
            return None
        components = list(zip(target.elts, value.elts, strict=True))
    else:
        if len(stars) != 1 or len(value.elts) < len(target.elts) - 1:
            return None
        index = stars[0]
        suffix = len(target.elts) - index - 1
        stop = len(value.elts) - suffix
        starred = target.elts[index]
        assert isinstance(starred, ast.Starred)
        components = [*zip(target.elts[:index], value.elts[:index], strict=True),
                      (starred.value, ast.List(elts=value.elts[index:stop], ctx=ast.Load())),
                      *zip(target.elts[index + 1:], value.elts[stop:], strict=True)]
    result = []
    for item, expression in components:
        pairs = _literal_bindings(item, expression)
        if pairs is None:
            return None
        result.extend(pairs)
    return result


def _assignment_projection(targets: Sequence[ast.AST], value: ast.AST) -> list[tuple[ast.Name, ast.AST]] | None:
    if not any(isinstance(target, (ast.Tuple, ast.List)) for target in targets):
        return None
    groups = [_literal_bindings(target, value) for target in targets]
    if any(group is None for group in groups):
        return None
    return [pair for group in groups if group is not None for pair in group]


def _irrefutable(pattern: ast.pattern) -> bool:
    if isinstance(pattern, ast.MatchAs):
        return pattern.pattern is None or _irrefutable(pattern.pattern)
    return isinstance(pattern, ast.MatchOr) and any(_irrefutable(part) for part in pattern.patterns)


def _join(states: list[State]) -> State:
    result: State = {}
    for state in states:
        for name, definitions in state.items():
            result[name] = result.get(name, frozenset()) | definitions
    return result


def _merge_flows(*flows: Flows) -> Flows:
    result: Flows = {}
    for flow in flows:
        for kind, state in flow.items():
            result[kind] = _join([result[kind], state]) if kind in result else dict(state)
    return result


class _Reads(ast.NodeVisitor):
    def __init__(self) -> None:
        self.names: set[str] = set()
        self.bound: set[str] = set()
        self.limits: set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load) and node.id not in self.bound:
            self.names.add(node.id)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.limits.add("deferred_body_flow")
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                self.visit(default)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        self.limits.add("assignment_expression_flow")
        self.visit(node.value)

    def visit_Yield(self, node: ast.Yield) -> None:
        self.limits.add("yield_flow")
        if node.value is not None:
            self.visit(node.value)

    def visit_YieldFrom(self, node: ast.YieldFrom) -> None:
        self.limits.add("yield_flow")
        self.visit(node.value)

    def _comprehension(self, node: Any) -> None:
        old = self.bound
        self.visit(node.generators[0].iter)
        if isinstance(node, ast.GeneratorExp):
            self.limits.add("deferred_body_flow")
            return
        self.bound = old | set().union(*(_stores(gen.target) for gen in node.generators))
        for index, generator in enumerate(node.generators):
            if index:
                self.visit(generator.iter)
            for condition in generator.ifs:
                self.visit(condition)
        if isinstance(node, ast.DictComp):
            self.visit(node.key)
            self.visit(node.value)
        else:
            self.visit(node.elt)
        self.bound = old

    def visit_ListComp(self, node: ast.ListComp) -> None:
        self._comprehension(node)

    def visit_SetComp(self, node: ast.SetComp) -> None:
        self._comprehension(node)

    def visit_DictComp(self, node: ast.DictComp) -> None:
        self._comprehension(node)

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> None:
        self._comprehension(node)


@dataclass
class _Site:
    node: SiteNode
    kind: str
    defines: set[str] = field(default_factory=set)
    dependencies: set[int] = field(default_factory=set)
    parameter: str | None = None


class _Analysis:
    def __init__(self, source: str, max_nodes: int, max_steps: int):
        self.source = source
        self.max_nodes = max_nodes
        self.max_steps = max_steps
        self.steps = 0
        self.sites: list[_Site] = []
        self.by_ast: dict[tuple[int, int | None], int] = {}
        self.returns: set[int] = set()
        self.limits: set[str] = set()
        self.external: set[str] = set()
        self.exception_states: list[list[State]] = []

    def tick(self, count: int = 1) -> None:
        self.steps += count
        if self.steps > self.max_steps:
            raise StatementAnalysisLimitError("statement analysis work budget exhausted")

    def site(self, node: SiteNode, kind: str,
             defines: set[str], dependencies: set[int], *, binding: int | None = None) -> int:
        key = (id(node), binding)
        if key not in self.by_ast:
            if len(self.sites) >= self.max_nodes:
                raise StatementAnalysisLimitError("statement analysis node budget exhausted")
            self.by_ast[key] = len(self.sites)
            self.sites.append(_Site(node, kind))
        index = self.by_ast[key]
        self.sites[index].defines.update(defines)
        self.sites[index].dependencies.update(dependencies - {index})
        self.tick(len(dependencies))
        return index

    def reads(self, expressions: Sequence[ast.AST], state: State) -> set[int]:
        visitor = _Reads()
        for expression in expressions:
            visitor.visit(expression)
        self.limits.update(visitor.limits)
        self.tick(len(visitor.names))
        return set().union(*(state.get(name, frozenset()) for name in visitor.names))

    def sequence(self, expressions: Sequence[ast.expr], state: State,
                 observed: dict[int, set[int]] | None = None) -> tuple[set[int], State]:
        dependencies: set[int] = set()
        entry = dict(state)
        for expression in expressions:
            reads, entry = self.expression(expression, entry, observed)
            dependencies.update(reads)
        return dependencies, entry

    def expression(self, node: ast.expr, state: State,
                   observed: dict[int, set[int]] | None = None) -> tuple[set[int], State]:
        """Evaluate ordered capture paths in supported expression forms."""
        self.tick()
        dependencies, entry = self._expression(node, state, observed)
        # Only requested unpacking components are cached, not every intermediate
        # expression. This preserves evaluation-time reads without a large cache.
        if observed is not None and id(node) in observed:
            observed[id(node)] = set(dependencies)
        return dependencies, entry

    def _expression(self, node: ast.expr, state: State,
                    observed: dict[int, set[int]] | None) -> tuple[set[int], State]:
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return self.sequence(node.elts, state, observed)
        if isinstance(node, ast.Dict):
            dependencies: set[int] = set()
            entry = dict(state)
            for key, value in zip(node.keys, node.values, strict=True):
                if key is not None:
                    reads, entry = self.expression(key, entry, observed)
                    dependencies.update(reads)
                reads, entry = self.expression(value, entry, observed)
                dependencies.update(reads)
            return dependencies, entry
        if isinstance(node, ast.BinOp):
            return self.sequence([node.left, node.right], state, observed)
        if isinstance(node, ast.UnaryOp):
            return self.expression(node.operand, state, observed)
        if isinstance(node, (ast.Attribute, ast.Starred)):
            return self.expression(node.value, state, observed)
        if isinstance(node, ast.Subscript):
            return self.sequence([node.value, node.slice], state, observed)
        if isinstance(node, ast.Slice):
            return self.sequence([bound for bound in (node.lower, node.upper, node.step) if bound is not None], state, observed)
        if isinstance(node, ast.Call):
            # Python evaluates positional/* arguments before keyword/** values,
            # even when a starred argument appears later in the source text.
            return self.sequence([node.func, *node.args, *(keyword.value for keyword in node.keywords)], state, observed)
        if isinstance(node, ast.Compare):
            dependencies, entry = self.expression(node.left, state, observed)
            exits = []
            for comparator in node.comparators:
                reads, entry = self.expression(comparator, entry, observed)
                dependencies.update(reads)
                exits.append(entry)
            # The first comparator is always evaluated; subsequent comparators
            # may be skipped when an earlier comparison is false.
            return dependencies, _join(exits)
        if isinstance(node, ast.BoolOp):
            dependencies = set()
            exits = []
            entry = dict(state)
            for operand in node.values:
                reads, entry = self.expression(operand, entry, observed)
                dependencies.update(reads)
                exits.append(entry)
            # Each evaluated operand may short-circuit. Continue later operands
            # from the preceding execution state, not from the joined exits.
            return dependencies, _join(exits)
        if isinstance(node, ast.IfExp):
            test_reads, entry = self.expression(node.test, state, observed)
            self.site(node.test, "condition_use", set(), test_reads)
            then_reads, then_state = self.expression(node.body, entry, observed)
            else_reads, else_state = self.expression(node.orelse, entry, observed)
            return test_reads | then_reads | else_reads, _join([then_state, else_state])
        if not isinstance(node, ast.NamedExpr):
            return self.reads([node], state), dict(state)
        dependencies, entry = self.expression(node.value, state, observed)
        names = {node.target.id} - self.external
        index = self.site(node, "assignment_expression", names, dependencies, binding=id(node.target))
        for name in names:
            entry[name] = frozenset({index})
        return {index}, entry

    def bind(self, node: ast.stmt, targets: Sequence[ast.AST], expressions: Sequence[ast.AST], state: State,
             kind: str = "assignment", extra_reads: set[str] | None = None,
             value_dependencies: set[int] | None = None,
             projected_bindings: list[tuple[ast.Name, ast.AST]] | None = None,
             component_reads: dict[int, set[int]] | None = None) -> State:
        names = set().union(*(_stores(target) for target in targets)) - self.external
        if not names or not all(_local_target(target) for target in targets):
            self.limits.add("non_local_target")
        if (kind == "assignment" and len(expressions) == 1
                and (value_dependencies is None or component_reads is not None)):
            pairs = projected_bindings if projected_bindings is not None else _assignment_projection(targets, expressions[0])
            if pairs is not None and all(target.id not in self.external for target, _ in pairs):
                def component(expression: ast.AST) -> set[int]:
                    if component_reads is None:
                        return self.reads([expression], state)
                    if id(expression) in component_reads:
                        return component_reads[id(expression)]
                    fallback = value_dependencies if value_dependencies is not None else set()
                    # Star captures use a synthetic list of original RHS
                    # components; their reads were recorded individually.
                    if isinstance(expression, ast.List) and not hasattr(expression, "lineno"):
                        return set().union(*(component_reads.get(id(item), fallback) for item in expression.elts))
                    return fallback

                projected = [(target, component(expression)) for target, expression in pairs]
                result = dict(state)
                for target, dependencies in projected:
                    index = self.site(node, kind, {target.id}, dependencies, binding=id(target))
                    result[target.id] = frozenset({index})
                return result
        dependencies = self.reads(expressions, state) if value_dependencies is None else set(value_dependencies)
        for name in extra_reads or set():
            dependencies.update(state.get(name, frozenset()))
        index = self.site(node, kind, names, dependencies)
        return {**state, **{name: frozenset({index}) for name in names}}

    def assignment(self, node: ast.Assign | ast.AnnAssign, targets: Sequence[ast.AST],
                   value: ast.expr, state: State) -> State:
        pairs = _assignment_projection(targets, value)
        if pairs is not None and any(target.id in self.external for target, _ in pairs):
            pairs = None
        observed: dict[int, set[int]] | None = None
        if pairs is not None:
            observed = {}
            for _, expression in pairs:
                components = (expression.elts if isinstance(expression, ast.List)
                              and not hasattr(expression, "lineno") else [expression])
                for component in components:
                    observed[id(component)] = set()
        dependencies, entry = self.expression(value, state, observed)
        return self.bind(node, targets, [value], entry, value_dependencies=dependencies,
                         projected_bindings=pairs, component_reads=observed)

    def block(self, statements: list[ast.stmt], state: State) -> Flows:
        flows: Flows = {"normal": dict(state)}
        for statement in statements:
            if "normal" not in flows:
                break
            entry = flows.pop("normal")
            flows = _merge_flows(flows, self.walk(statement, entry))
        return flows

    def loop(self, node: ast.For | ast.AsyncFor | ast.While, state: State) -> Flows:
        header = dict(state)
        exits: Flows = {}
        breaks: list[State] = []
        iteration_site = None
        if isinstance(node, (ast.For, ast.AsyncFor)):
            if not _local_target(node.target):
                self.limits.add("non_local_target")
            # Capture the iterable before any loop-carried rebinding of its name.
            dependencies, state = self.expression(node.iter, state)
            header = dict(state)
            iteration_site = self.site(node, "iteration", _stores(node.target) - self.external, dependencies)
        while True:
            self.tick()
            body_entry = dict(header)
            if isinstance(node, ast.While):
                # The predicate is evaluated again after each normal/continue
                # backedge, so its uses must see loop-carried definitions too.
                dependencies, body_entry = self.expression(node.test, header)
                self.site(node.test, "condition_use", set(), dependencies)
            if iteration_site is not None:
                for name in self.sites[iteration_site].defines:
                    body_entry[name] = frozenset({iteration_site})
            body = self.block(node.body, body_entry)
            if "break" in body:
                breaks.append(body["break"])
            exits = _merge_flows(exits, {kind: value for kind, value in body.items()
                                       if kind not in {"normal", "continue", "break"}})
            back = [value for kind, value in body.items() if kind in {"normal", "continue"}]
            updated = _join([state, *back])
            if updated == header:
                break
            header = updated
        # Only normal loop termination runs else; breaks bypass it.
        termination = body_entry if isinstance(node, ast.While) else header
        normal = self.block(node.orelse, termination)
        if breaks:
            normal = _merge_flows(normal, {"normal": _join(breaks)})
        return _merge_flows(exits, normal)

    def try_flow(self, node: ast.Try, state: State) -> Flows:
        self.limits.add("Try")
        entries: list[State] = [dict(state)]
        first_site = len(self.sites)
        self.exception_states.append(entries)
        try:
            body = self.block(node.body, state)
        finally:
            self.exception_states.pop()
        # A handler may observe any lexical prefix of the body. Exception types,
        # implicit call effects and exact throwing points are not resolved.
        handler_entry = _join([*entries, *body.values()])
        raised = {index for index in range(first_site, len(self.sites))
                  if self.sites[index].kind == "raise_use"}
        result = {kind: env for kind, env in body.items() if kind != "normal"}
        if "normal" in body:
            result = _merge_flows(result, self.block(node.orelse, body["normal"]))
        for handler in node.handlers:
            entry = dict(handler_entry)
            if handler.type is not None:
                self.site(handler.type, "exception_type_use", set(), self.reads([handler.type], entry))
            if handler.name and handler.name not in self.external:
                index = self.site(handler, "exception_binding", {handler.name}, raised)
                entry[handler.name] = frozenset({index})
            handled = self.block(handler.body, entry)
            # Python clears the exception target after leaving the handler.
            if handler.name:
                handled = {kind: {name: defs for name, defs in env.items() if name != handler.name}
                           for kind, env in handled.items()}
            result = _merge_flows(result, handled)
        if not node.finalbody:
            return result
        region = {id(child) for stmt in [*node.body, *node.orelse, *node.handlers]
                  for child in ast.walk(stmt) if isinstance(child, ast.Return)}
        pending_returns = {index for index in self.returns if id(self.sites[index].node) in region}
        finalized: Flows = {}
        resumes = False
        for kind, env in result.items():
            final = self.block(node.finalbody, env)
            if "normal" in final:
                resumes = True
                finalized = _merge_flows(finalized, {kind: final["normal"]})
            finalized = _merge_flows(finalized, {exit_kind: value for exit_kind, value in final.items()
                                               if exit_kind != "normal"})
        if not resumes:
            self.returns.difference_update(pending_returns)
        return finalized

    def match_flow(self, node: ast.Match, state: State) -> Flows:
        self.limits.add("Match")
        subject = self.reads([node.subject], state)
        remaining: State | None = dict(state)
        result: Flows = {}
        for case in node.cases:
            if remaining is None:
                break
            self.tick()
            names = _pattern_names(case.pattern) - self.external
            dependencies = subject | self.reads([case.pattern], remaining)
            index = self.site(case.pattern, "pattern_binding" if names else "pattern_use", names, dependencies)
            entry = {**remaining, **{name: frozenset({index}) for name in names}}
            if case.guard is not None:
                self.site(case.guard, "condition_use", set(), self.reads([case.guard], entry))
            result = _merge_flows(result, self.block(case.body, entry))
            if _irrefutable(case.pattern):
                # Captures happen before the guard, including when it fails.
                remaining = entry if case.guard is not None else None
            else:
                # Python deliberately leaves failed-pattern bindings unspecified.
                # Retain both possibilities rather than assuming rollback.
                remaining = _join([remaining, entry])
        if remaining is not None:
            result = _merge_flows(result, {"normal": remaining})
        return result

    def walk(self, node: ast.stmt, state: State) -> Flows:
        self.tick()
        for entries in self.exception_states:
            self.tick(len(state) + 1)
            entries.append(dict(state))
        if isinstance(node, ast.Try):
            return self.try_flow(node, state)
        if isinstance(node, ast.Match):
            return self.match_flow(node, state)
        if isinstance(node, ast.Assign):
            return {"normal": self.assignment(node, node.targets, node.value, state)}
        if isinstance(node, ast.AnnAssign):
            return {"normal": self.assignment(node, [node.target], node.value, state) if node.value else state}
        if isinstance(node, ast.AugAssign):
            if isinstance(node.target, ast.Name):
                previous = set(state.get(node.target.id, frozenset()))
                dependencies, entry = self.expression(node.value, state)
                return {"normal": self.bind(node, [node.target], [], entry, "augmented_assignment",
                                             value_dependencies=previous | dependencies)}
            return {"normal": self.bind(node, [node.target], [node.value], state,
                                        "augmented_assignment", _stores(node.target))}
        if isinstance(node, ast.Delete):
            # Kill lexical definitions even in partial analysis. Keep the operation
            # unsupported: unbound-name exceptions and heap deletion are not modeled.
            self.limits.add("Delete")
            if not all(_local_target(target) for target in node.targets):
                self.limits.add("non_local_target")
            deleted = set().union(*(_stores(target) for target in node.targets)) - self.external
            return {"normal": {name: definitions for name, definitions in state.items()
                               if name not in deleted}}
        if isinstance(node, ast.Return):
            dependencies, entry = self.expression(node.value, state) if node.value else (set(), state)
            index = self.site(node, "return", set(), dependencies)
            self.returns.add(index)
            return {"return": entry}
        if isinstance(node, ast.If):
            dependencies, entry = self.expression(node.test, state)
            self.site(node.test, "condition_use", set(), dependencies)
            return _merge_flows(self.block(node.body, entry), self.block(node.orelse, entry))
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            return self.loop(node, state)
        if isinstance(node, (ast.With, ast.AsyncWith)):
            # Trace lexical uses/bindings and the body, but retain partial status:
            # __enter__/__exit__, exception suppression and async effects are unknown.
            self.limits.add(type(node).__name__)
            entry = dict(state)
            for item in node.items:
                dependencies = self.reads([item.context_expr], entry)
                names = _stores(item.optional_vars) - self.external if item.optional_vars is not None else set()
                if item.optional_vars is not None and not _local_target(item.optional_vars):
                    self.limits.add("non_local_target")
                index = self.site(item.context_expr, "context_binding" if names else "context_use", names, dependencies)
                entry.update({name: frozenset({index}) for name in names})
            return self.block(node.body, entry)
        if isinstance(node, ast.Break):
            return {"break": state}
        if isinstance(node, ast.Continue):
            return {"continue": state}
        if isinstance(node, ast.Raise):
            self.limits.add("exception_control_flow")
            expressions = [expression for expression in (node.exc, node.cause) if expression is not None]
            self.site(node, "raise_use", set(), self.reads(expressions, state))
            return {"raise": state}
        if isinstance(node, ast.Assert):
            self.limits.add("Assert")
            # Message evaluation is conditional on assertion failure. These are
            # may-uses only; optimized-away assertions and exception flow remain
            # unmodeled, so retain the unsupported flag.
            expressions = [node.test] + ([node.msg] if node.msg is not None else [])
            self.site(node, "assertion_use", set(), self.reads(expressions, state))
            return {"normal": state}
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if any(alias.name == "*" for alias in node.names):
                self.limits.add("wildcard_import_bindings")
                return {"normal": state}
            # A dotted import binds the first component unless explicitly aliased;
            # from-imports bind the imported member. Import execution is not modeled.
            names = {alias.asname or (alias.name.split(".")[0] if isinstance(node, ast.Import)
                                      else alias.name) for alias in node.names} - self.external
            index = self.site(node, "import_binding", names, set())
            return {"normal": {**state, **{name: frozenset({index}) for name in names}}}
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self.limits.add("deferred_function_calls")
            defaults = [*node.decorator_list, *node.args.defaults,
                        *(item for item in node.args.kw_defaults if item is not None)]
            dependencies = self.reads(defaults, state)
            index = self.site(node, "function_binding", {node.name}, dependencies)
            return {"normal": {**state, node.name: frozenset({index})}}
        if isinstance(node, ast.Expr):
            dependencies, entry = self.expression(node.value, state)
            if not isinstance(node.value, ast.Constant):
                self.limits.add("expression_effects")
                self.site(node, "expression_use", set(), dependencies)
            return {"normal": entry}
        elif not isinstance(node, (ast.Pass, ast.Global, ast.Nonlocal)):
            self.limits.add(type(node).__name__)
        return {"normal": state}


def statement_slice(source: str, function_name: str = "work", *,
                    max_nodes: int = 2000, max_steps: int = 20000,
                    criterion_line: int | None = None, direction: str = "backward",
                    criterion_parameter: str | None = None,
                    criterion_column: int | None = None) -> dict[str, Any]:
    """Slice explicit returns, or sites at criterion_line, using definition sites.

    Node/work limits fail explicitly rather than returning an unmarked partial
    solution. Unsupported syntax is reported; control/heap/call effects are not
    modeled. The experimental statement_slice tool exposes this analysis on demand.
    """
    if max_nodes < 1 or max_steps < 1:
        raise ValueError("analysis budgets must be positive")
    if direction not in ("backward", "forward"):
        raise ValueError("direction must be backward or forward")
    if criterion_parameter is not None and (not isinstance(criterion_parameter, str) or not criterion_parameter):
        raise ValueError("criterion_parameter must be a nonempty parameter name")
    if criterion_parameter is not None and criterion_line is not None:
        raise ValueError("criterion_parameter and criterion_line are mutually exclusive")
    if direction == "forward" and criterion_line is None and criterion_parameter is None:
        raise ValueError("forward slicing requires criterion_line or criterion_parameter")
    if criterion_line is not None and (type(criterion_line) is not int or criterion_line < 1):
        raise ValueError("criterion_line must be a positive snippet-relative integer")
    if criterion_column is not None:
        if type(criterion_column) is not int or criterion_column < 0:
            raise ValueError("criterion_column must be a nonnegative UTF-8 byte offset")
        if criterion_line is None:
            raise ValueError("criterion_column requires criterion_line")
    if len(source.encode()) > 100000:
        raise StatementAnalysisLimitError("statement analysis source budget exhausted")
    original_lines = source.split("\n")
    source = textwrap.dedent(source)
    # Map AST columns back to the caller's original indented snippet.
    column_offsets = [len(original.encode()) - len(normalized.encode())
                      for original, normalized in zip(original_lines, source.split("\n"), strict=True)]
    tree = ast.parse(source)
    matches = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
               and node.name == function_name]
    if len(matches) != 1:
        raise ValueError("source must contain one matching top-level function snippet")
    owner = matches[0]
    analysis = _Analysis(source, max_nodes, max_steps)
    syntactic_returns = 0
    pending: list[ast.AST] = list(owner.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Return):
            syntactic_returns += 1
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            analysis.external.update(node.names)
            analysis.limits.add("external_binding_flow")
        pending.extend(ast.iter_child_nodes(node))
    parameters = [*owner.args.posonlyargs, *owner.args.args]
    if owner.args.vararg:
        parameters.append(owner.args.vararg)
    parameters.extend(owner.args.kwonlyargs)
    if owner.args.kwarg:
        parameters.append(owner.args.kwarg)
    state: State = {}
    for parameter in parameters:
        index = analysis.site(parameter, "parameter", {parameter.arg}, set())
        analysis.sites[index].parameter = parameter.arg
        state[parameter.arg] = frozenset({index})
    analysis.block(owner.body, state)
    if criterion_parameter is not None:
        roots = {index for index, site in enumerate(analysis.sites) if site.parameter == criterion_parameter}
        if not roots:
            raise ValueError("criterion_parameter does not name a function parameter")
    else:
        roots = analysis.returns if criterion_line is None else {
            index for index, site in enumerate(analysis.sites)
            if site.kind != "parameter" and site.node.lineno == criterion_line
            and (criterion_column is None
                 or site.node.col_offset + column_offsets[site.node.lineno - 1] == criterion_column)
        }
    if criterion_line is not None and not roots:
        raise ValueError("criterion_line/criterion_column has no analyzed definition, expression use, or return site")
    adjacency: dict[int, set[int]] = {index: set() for index in range(len(analysis.sites))}
    for index, site in enumerate(analysis.sites):
        for dependency in site.dependencies:
            analysis.tick()
            if direction == "backward":
                adjacency[index].add(dependency)
            else:
                adjacency[dependency].add(index)
    selected: set[int] = set()
    pending_ids = list(roots)
    while pending_ids:
        index = pending_ids.pop()
        if index in selected:
            continue
        analysis.tick()
        selected.add(index)
        pending_ids.extend(adjacency[index] - selected)
    records = []
    for index in sorted(selected):
        site = analysis.sites[index]
        text = ast.get_source_segment(source, site.node) or ""
        records.append({"id": index, "kind": site.kind,
                        "line_start": site.node.lineno, "line_end": site.node.end_lineno,
                        "column_start": site.node.col_offset + column_offsets[site.node.lineno - 1],
                        "column_end": (site.node.end_col_offset or 0)
                        + column_offsets[(site.node.end_lineno or site.node.lineno) - 1],
                        "parameter": site.parameter, "defines": sorted(site.defines),
                        "source_text": text[:2000], "source_truncated": len(text) > 2000})
    return {
        "experimental": True, "granularity": "statement_definition_site",
        "criterion": ("parameter" if criterion_parameter is not None else
                      "explicit_return_values" if criterion_line is None else "statement_line"),
        "criterion_parameter": criterion_parameter,
        "criterion_column": criterion_column, "column_unit": "utf8_bytes",
        "column_scope": "original_snippet", "column_end_exclusive": True,
        "criterion_line": criterion_line, "criterion_node_ids": sorted(roots),
        "criterion_status": ("matched" if roots else "no_explicit_returns"
                             if syntactic_returns == 0 else "no_analyzed_return_sites"),
        "syntactic_return_count": syntactic_returns, "analyzed_return_count": len(analysis.returns),
        "direction": direction,
        "analysis_status": "partial" if analysis.limits else "supported_subset",
        "semantics": "intra_procedural_may_def_use", "nodes": records,
        "edges": [{"source": dependency, "target": index} for index in sorted(selected)
                  for dependency in sorted(analysis.sites[index].dependencies & selected)],
        "parameter_names": sorted(record["parameter"] for record in records if record["parameter"] is not None),
        "statement_start_lines": sorted({record["line_start"] for record in records if record["kind"] != "parameter"}),
        "unsupported": sorted(analysis.limits), "work_steps": analysis.steps,
        "analysis_node_count": len(analysis.sites), "max_nodes": max_nodes, "max_steps": max_steps,
        "limitations": ["no_control_dependencies", "no_heap_aliases", "no_interprocedural_effects"],
    }


def backward_return_slice(source: str, function_name: str = "work", *,
                          max_nodes: int = 2000, max_steps: int = 20000,
                          criterion_line: int | None = None) -> dict[str, Any]:
    """Backward-only convenience API retained for existing experimental callers."""
    return statement_slice(source, function_name, max_nodes=max_nodes, max_steps=max_steps,
                           criterion_line=criterion_line)
