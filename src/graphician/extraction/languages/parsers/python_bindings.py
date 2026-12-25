"""Compiler-derived lexical binding evidence shared by Python AST adapters."""

from __future__ import annotations

import ast
import symtable

from graphician.core import Graph

from .python_types import apply_python_types


def apply_python_bindings(graph: Graph, file_qn: str, source: str, source_uri: str) -> None:
    """Attach local/reassigned names without executing project source code.

    Tree-sitter may accept syntax unsupported by the running Python compiler.
    In that case extraction remains available without compiler binding evidence.
    """
    try:
        root = symtable.symtable(source, source_uri, "exec")
        tree = ast.parse(source, source_uri)
    except (SyntaxError, ValueError, RecursionError):
        return
    pending: list[tuple[symtable.SymbolTable, str, set[str]]] = [(root, file_qn, set())]
    while pending:
        table, qname, inherited = pending.pop()
        raw_kind = table.get_type()
        kind = str(getattr(raw_kind, "value", raw_kind))
        symbols = table.get_symbols()
        inherited = inherited - {symbol.get_name() for symbol in symbols if symbol.is_global()}
        locals_ = {symbol.get_name() for symbol in symbols
                   if symbol.is_local() and symbol.get_name().isidentifier()}
        node_id = graph.find_by_qname(qname)
        node = graph.node(node_id) if node_id is not None else None
        if (kind in {"module", "class", "function"} and node is not None
                and node.source_uri == source_uri
                and (kind == "module" or (node.line_start or 0) <= table.get_lineno() <= (node.line_end or 0))):
            node.properties["python_scope_type"] = kind
            node.properties["local_bindings"] = sorted(locals_ | inherited)
            node.properties["reassigned_bindings"] = sorted(symbol.get_name() for symbol in symbols if symbol.is_assigned())
        for child in table.get_children():
            child_kind = str(getattr(child.get_type(), "value", child.get_type()))
            # Generic type-parameter/annotation scopes are transparent to the
            # graph's qualified names; real class/function scopes are not.
            child_qname = qname + "::" + child.get_name() if child_kind in {"class", "function"} else qname
            child_inherited = inherited | locals_ if kind.startswith("type param") else set(inherited)
            pending.append((child, child_qname, child_inherited))
    try:
        apply_python_types(graph, file_qn, tree, source_uri)
    except RecursionError:
        return  # Generated, deeply nested code keeps its other evidence.
