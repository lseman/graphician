"""Record functions that are passed as arguments, and parameters that are called.

``passes`` lists ``[callee, key, value]`` for arguments that may name a
function: ``key`` is a position or keyword, and expressions follow
``python_types``. ``called_parameters`` maps the parameters a function calls,
or hands on, to their position without ``self``. ``python_callbacks`` joins
the two across files.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterable

_Function = ast.FunctionDef | ast.AsyncFunctionDef


def parameter_positions(function: _Function, method: bool, static: bool) -> dict[str, int | None]:
    """Map parameters to positions as callers count them; keyword-only to None."""
    positional = [*function.args.posonlyargs, *function.args.args][1 if method and not static else 0:]
    return {**{item.arg: index for index, item in enumerate(positional)},
            **{item.arg: None for item in function.args.kwonlyargs}}


def may_hold_function(parameter: ast.arg) -> bool:
    """Whether a parameter's annotation leaves room for a function."""
    if parameter.annotation is None:
        return True
    names = {part.attr if isinstance(part, ast.Attribute) else part.id if isinstance(part, ast.Name) else str(part.value)
             for part in ast.walk(parameter.annotation) if isinstance(part, ast.Attribute | ast.Name | ast.Constant)}
    return any(word in name for name in names for word in ("Callable", "Any", "Func", "Callback", "Hook", "object")) or bool(
        names & {"type", "Type", "F", "T"})


def _names_function(node: ast.expr, callables: set[str], roots: set[str]) -> bool:
    """Whether an argument could be a function, judging by its spelling."""
    if isinstance(node, ast.Name):
        return node.id in callables and not (node.id.isupper() and len(node.id) > 1)
    if not isinstance(node, ast.Attribute) or (not node.attr[:1].islower() and not node.attr.startswith("_")):
        return False
    root: ast.expr = node
    while isinstance(root, ast.Attribute):
        root = root.value
    return isinstance(root, ast.Name) and root.id in roots


def passed_functions(
    calls: Iterable[ast.Call], callables: set[str], roots: set[str], known: set[str],
    describe: Callable[[ast.expr], str], unknown: str,
) -> list[list[str | int]]:
    """List arguments that may be functions, for callees the file can name."""
    found: dict[tuple[str, str | int, str], None] = {}
    for call in calls:
        arguments: list[tuple[str | int, ast.expr]] = []
        for position, item in enumerate(call.args):
            if isinstance(item, ast.Starred):
                break
            arguments.append((position, item))
        arguments.extend((item.arg, item.value) for item in call.keywords if item.arg is not None)
        arguments = [(key, item) for key, item in arguments if _names_function(item, callables, roots)]
        if not arguments:
            continue
        root: ast.expr = call.func
        while isinstance(root, ast.Attribute | ast.Call | ast.Subscript):
            root = root.func if isinstance(root, ast.Call) else root.value
        callee = describe(call.func)
        if not isinstance(root, ast.Name) or root.id not in known or callee == unknown:
            continue
        found.update({(callee, key, describe(item)): None for key, item in arguments})
    return [list(item) for item in found]
