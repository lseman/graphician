"""Data flow edge extraction.

Emits DataFlow edges between nodes representing value propagation:
- Assignment: `let x = expr` → if expr references a known node,
  ref_node -[DataFlow]-> x_node
- Parameter→body: function parameter flows into its first use
- Return value: `return expr` → value flows to the caller's receiver
- Field write: `obj.field = val` → value flows to the field node
- Method chain: `a.method().field` → tracks intermediate flows
- Error propagation: `result?`, `unwrap()`, `expect()` → tracks error flow

Uses tree-sitter for AST-level extraction when available, falling back
to regex-based parsing for unsupported languages or when tree-sitter
is not available.

Each edge connects two named nodes (functions, methods, classes, variables).
Variable nodes are created on-the-fly when an assignment is detected.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from ..core.edge import Edge, EdgeKind
from ..core.graph import Graph, scope_key
from ..core.id import NodeId
from ..core.node import Node, NodeKind


@dataclass
class DataFlowEdge:
    """A single data flow edge."""
    source_id: int
    target_id: int
    source_kind: str
    target_kind: str
    source_name: str
    target_name: str
    flow_type: str  # "assignment", "param_flow", "return_flow", "field_flow",
                    # "chain_flow", "error_flow", "literal_flow"
    source_text: str
    dialect: str = "unknown"


def _node_name(graph: Graph, node_id: NodeId) -> str:
    """Resolve a node's display name, falling back to its id if not found."""
    node = graph.node(node_id)
    return node.name if node is not None else str(node_id.value)


def extract_data_flow(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str] | None = None,
    source_path: str = "",
) -> list[DataFlowEdge]:
    """Extract data flow edges from a function/method body.

    Scans the source text for assignment patterns, parameter usage,
    return statements, field writes, method chains, and error flows.
    Creates variable nodes for assignments and emits DataFlow edges
    between them.

    Uses tree-sitter AST when available for the dialect detected from
    source_path. Falls back to regex-based parsing otherwise.

    Returns list of DataFlowEdge objects describing each edge.
    """
    if params is None:
        params = extract_params(source_text, source_path)

    dialect = _detect_dialect(source_path)
    edges: list[DataFlowEdge] = []

    # Try tree-sitter extraction first if available
    ts_edges = _extract_with_tree_sitter(
        graph, function_id, source_text, params, dialect, source_path
    )
    if ts_edges is not None:
        edges.extend(ts_edges)
        return edges

    # Fall back to regex-based extraction
    edges.extend(extract_assignments(graph, function_id, source_text, params, dialect))
    edges.extend(extract_return_flow(graph, function_id, source_text, params, dialect))
    edges.extend(extract_field_assignments(graph, function_id, source_text, params, dialect))
    return edges


def _detect_dialect(source_path: str) -> str:
    """Detect the programming dialect from file extension."""
    ext_map = {
        ".py": "python",
        ".rs": "rust",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".js": "javascript",
        ".jsx": "javascript",
        ".java": "java",
        ".cpp": "cpp",
        ".c": "cpp",
        ".hpp": "cpp",
        ".h": "cpp",
        ".go": "go",
    }
    path_lower = source_path.lower()
    for ext, dialect in ext_map.items():
        if path_lower.endswith(ext):
            return dialect
    return "unknown"


def _extract_with_tree_sitter(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    dialect: str,
    source_path: str,
) -> list[DataFlowEdge] | None:
    """Try tree-sitter extraction for the given dialect.

    Returns None if tree-sitter is not available for this dialect.
    """
    try:
        if dialect == "python":
            return _ts_extract_python(
                graph, function_id, source_text, params, source_path
            )
        elif dialect == "rust":
            return _ts_extract_rust(
                graph, function_id, source_text, params, source_path
            )
        elif dialect in ("typescript", "javascript"):
            return _ts_extract_ts(
                graph, function_id, source_text, params, source_path
            )
        elif dialect == "java":
            return _ts_extract_java(
                graph, function_id, source_text, params, source_path
            )
    except ImportError:
        pass
    return None


# ──────────────────────────────────────────────────────────────────────
# Python tree-sitter extraction
# ──────────────────────────────────────────────────────────────────────

def _ts_extract_python(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    source_path: str,
) -> list[DataFlowEdge]:
    """Extract entity-level may-flow with joins for conditional assignments.

    Variables have one node per owner/name, rather than per definition. This is
    not a statement-level slice, general loop fixed-point analysis, or exception CFG.
    """
    try:
        import tree_sitter as ts
        import tree_sitter_python as tspython
    except ImportError:
        return []

    edges: list[DataFlowEdge] = []
    lang = ts.Language(tspython.language())
    parser = ts.Parser(lang)
    tree = parser.parse(source_text.encode())

    # Function snippets contain a definition wrapper. Enter that body once,
    # then avoid deferred nested scopes while walking control-flow blocks.
    roots = list(tree.root_node.named_children)
    for item in roots:
        definition = item.child_by_field_name("definition") if item.type == "decorated_definition" else item
        name = definition.child_by_field_name("name") if definition is not None else None
        if (definition is not None and definition.type == "function_definition"
                and name is not None and (name.text or b"").decode() == _node_name(graph, function_id)):
            body = definition.child_by_field_name("body")
            roots = list(body.named_children) if body is not None else []
            break
    def repeatable_loop_body(loop: Any) -> Any | None:
        body = loop.child_by_field_name("body")
        if body is None or loop.has_error:
            return None
        pending = list(loop.named_children)
        while pending:
            child = pending.pop()
            if child.type in {"function_definition", "class_definition", "lambda", "decorated_definition"}:
                continue
            if child.type in {"else_clause"}:
                continue  # The else suite is outside the repetition.
            if child.type in {"for_statement", "while_statement", "return_statement", "raise_statement",
                              "break_statement", "continue_statement", "try_statement", "match_statement",
                              "yield", "named_expression", "delete_statement"}:
                return None
            pending.extend(child.named_children)
        return body

    external_bindings: set[str] = set()
    construct_limits: set[str] = set()
    limit_kinds = {
        "try_statement": "exception_control_flow", "match_statement": "pattern_matching_control_flow",
        "break_statement": "loop_exits", "continue_statement": "loop_exits",
        "named_expression": "assignment_expression_flow", "delete_statement": "binding_deletion",
        "yield": "yield_flow", "import_statement": "import_binding_flow",
        "import_from_statement": "import_binding_flow", "lambda": "deferred_body_flow",
        "function_definition": "nested_definition_binding", "class_definition": "nested_definition_binding",
        "decorated_definition": "nested_definition_binding",
        "for_statement": "loop_fixed_point", "while_statement": "loop_fixed_point",
        "global_statement": "external_binding_flow", "nonlocal_statement": "external_binding_flow",
    }
    pending = list(roots)
    while pending:
        current = pending.pop()
        if ((limitation := limit_kinds.get(current.type))
                and (limitation != "loop_fixed_point" or repeatable_loop_body(current) is None)):
            construct_limits.add(limitation)
        if current.type in {"function_definition", "class_definition", "lambda", "decorated_definition"}:
            continue
        if current.type in {"global_statement", "nonlocal_statement"}:
            external_bindings.update((child.text or b"").decode()
                                     for child in current.named_children if child.type == "identifier")
        else:
            pending.extend(current.named_children)
    owner_node = graph.node(function_id)
    if owner_node is not None:
        graph.add_node(owner_node.with_property("data_flow_analysis", {
            "format_version": 1, "engine": "python_entity_flow",
            "source_sha256": hashlib.sha256(source_text.encode()).hexdigest(),
            "parse_has_errors": tree.root_node.has_error,
            "construct_limits": sorted(construct_limits),
            "loop_model": "simple_entity_fixed_point",
        }))

    def walk(node: Any, possible: set[str], definite: set[str]) -> bool:
        if node.type in {"function_definition", "class_definition", "lambda", "decorated_definition"}:
            return True
        if node.type == "if_statement":
            arms = [node.child_by_field_name("consequence")]
            alternatives = node.children_by_field_name("alternative")
            arms.extend(alt.child_by_field_name("body" if alt.type == "else_clause" else "consequence")
                        for alt in alternatives)
            states = []
            for arm in arms:
                arm_possible, arm_definite = set(possible), set(definite)
                if arm is None or walk(arm, arm_possible, arm_definite):
                    states.append((arm_possible, arm_definite))
            if not any(alt.type == "else_clause" for alt in alternatives):
                states.append((set(possible), set(definite)))
            if not states:
                return False
            possible.update(set.union(*(state[0] for state in states)))
            guaranteed = set.intersection(*(state[1] for state in states))
            definite.clear()
            definite.update(guaranteed)
            return True
        if node.type == "with_item":
            value = node.child_by_field_name("value")
            if value is not None and value.type == "as_pattern":
                _ts_extract_python_assignment(
                    graph, function_id, value, source_text, params, edges,
                    possible, definite, external_bindings,
                )
            return True
        if node.type == "expression_statement":
            child = node.named_children[0] if node.named_children else None
            if child and child.type in {"assignment", "augmented_assignment"}:
                _ts_extract_python_assignment(
                    graph, function_id, child, source_text, params, edges, possible, definite, external_bindings
                )
            elif child and child.type == "call":
                _ts_extract_python_method_chain(
                    graph, function_id, child, source_text, params, edges
                )
            return True
        if node.type == "return_statement":
            if node.named_children:
                _ts_extract_python_return(
                    graph, function_id, node.named_children[0], source_text, params, edges, possible, definite
                )
            return False
        before = set(definite)
        if node.type in {"for_statement", "while_statement"}:
            if node.type == "for_statement":
                # Evaluate the iterable binding once; reassigning the iterable
                # name in the body does not replace an existing iterator.
                _ts_extract_python_assignment(
                    graph, function_id, node, source_text, params, edges,
                    possible, definite, external_bindings,
                )
            body_entry_definite = set(definite)
            repeated = repeatable_loop_body(node)
            body = node.child_by_field_name("body")
            # Eligible bodies visit every modeled target in the first pass.
            # A second pass closes loop-carried entity references; there are
            # no new names after that, and nested loops are excluded.
            for _ in range(2 if repeated is not None else 1):
                incoming_names = set(possible)
                definite.clear()
                definite.update(body_entry_definite)
                if body is not None:
                    walk(body, possible, definite)
                if possible == incoming_names:
                    break
            definite.clear()
            definite.update(before)  # The body can execute zero times.
            for child in node.named_children:
                if child.type == "else_clause":
                    walk(child, possible, definite)
            definite.clear()
            definite.update(before)
            return True
        for child in node.named_children:
            continues = walk(child, possible, definite)
            if node.type in {"block", "with_statement"} and not continues:
                return False
        return True

    possible: set[str] = set()
    definite: set[str] = set()
    for root in roots:
        if not walk(root, possible, definite):
            break

    return edges


def _ts_python_read_names(node: Any) -> set[str]:
    """Read lexical identifiers, respecting comprehension bindings and deferred bodies."""
    names = set()
    pending: list[tuple[Any, frozenset[str]]] = [(node, frozenset())]
    while pending:
        current, bound = pending.pop()
        if current.type in {"lambda", "function_definition", "class_definition"}:
            continue
        if current.type in {"list_comprehension", "set_comprehension", "dictionary_comprehension",
                            "generator_expression"}:
            clauses = [child for child in current.named_children if child.type == "for_in_clause"]
            if current.type == "generator_expression":
                # Only the outer iterable is evaluated when the generator is
                # created. Its body and subsequent clauses are deferred.
                right = clauses[0].child_by_field_name("right") if clauses else None
                if right is not None:
                    pending.append((right, bound))
                continue
            # Every target is local throughout the comprehension's implicit
            # scope, even before its own clause. Only the first iterable is
            # evaluated in the enclosing scope.
            local = set(bound)
            for clause in clauses:
                left = clause.child_by_field_name("left")
                targets = [left] if left is not None else []
                while targets:
                    target = targets.pop()
                    if target.type == "identifier":
                        local.add((target.text or b"").decode(errors="replace"))
                    elif target.type in {"pattern_list", "tuple_pattern", "list_pattern", "list_splat_pattern"}:
                        targets.extend(target.named_children)
            first_iterable = True
            for clause in current.named_children:
                if clause.type == "for_in_clause":
                    right = clause.child_by_field_name("right")
                    if right is not None:
                        pending.append((right, bound if first_iterable else frozenset(local)))
                    first_iterable = False
                elif clause.type == "if_clause":
                    pending.append((clause, frozenset(local)))
            body = current.child_by_field_name("body")
            if body is not None:
                pending.append((body, frozenset(local)))
            continue
        if current.type == "identifier":
            name = (current.text or b"").decode(errors="replace")
            if name not in bound:
                names.add(name)
        elif current.type == "assignment":
            value = current.child_by_field_name("right")
            if value is not None:
                pending.append((value, bound))
        elif current.type in {"attribute", "keyword_argument"}:
            if current.type == "attribute":
                field_name = _ts_python_target_name(current)
                if field_name is not None and field_name.split(".", 1)[0] not in bound:
                    names.add(field_name)
            child = current.child_by_field_name("object" if current.type == "attribute" else "value")
            if child is not None:
                pending.append((child, bound))
        else:
            pending.extend((child, bound) for child in current.named_children)
    return names


def _python_flow_edge(graph: Graph, owner_id: NodeId, node: Any, source: str) -> Edge:
    """Keep the first syntax-site evidence for an aggregate entity-flow edge."""
    text = _ts_node_text(node, source)
    evidence: dict[str, Any] = {
        "scope": "first_extracted_site", "owner": scope_key(graph, owner_id),
        "snippet_line_start": node.start_point.row + 1,
        "snippet_line_end": node.end_point.row + 1,
        "source_text": text[:2000], "source_truncated": len(text) > 2000,
    }
    owner = graph.node(owner_id)
    if owner is not None and owner.source_text == source and owner.source_uri:
        evidence["source_uri"] = owner.source_uri
        if owner.line_start is not None:
            evidence["line_start"] = owner.line_start + node.start_point.row
            evidence["line_end"] = owner.line_start + node.end_point.row
    return Edge.extracted(EdgeKind.DATA_FLOW).with_property("flow_evidence", evidence)


def _ts_extract_python_assignment(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
    known_locals: set[str],
    definite_locals: set[str],
    external_bindings: set[str],
) -> None:
    """Extract Python assignment node."""
    target = node.child_by_field_name("alias" if node.type == "as_pattern" else "left")
    targets = []
    pending = [target] if target is not None else []
    while pending:
        item = pending.pop()
        if item.type in {"pattern_list", "tuple_pattern", "list_pattern", "list_splat_pattern",
                         "as_pattern_target", "tuple", "list"}:
            pending.extend(reversed(item.named_children))
        else:
            targets.append(item)
    value = (node.named_children[0] if node.type == "as_pattern" and node.named_children
             else node.child_by_field_name("right"))
    if value is None:
        return
    if value.type == "assignment":
        _ts_extract_python_assignment(
            graph, function_id, value, source_text, params, edges, known_locals, definite_locals, external_bindings
        )
    # All reads happen before any target is written, including unpacking.
    value_names = _ts_python_read_names(value)
    if node.type == "augmented_assignment" and target is not None:
        value_names.update(_ts_python_read_names(target))
    prior_locals, prior_definite = set(known_locals), set(definite_locals)
    positional = (list(value.named_children)
                  if node.type == "assignment" and target is not None
                  and target.type in {"pattern_list", "tuple_pattern", "list_pattern"}
                  and value.type in {"expression_list", "tuple", "list"} else [])
    if len(positional) != len(targets) or any("splat" in item.type for item in positional):
        positional = []

    # Get the variable names
    for index, target in enumerate(targets):
        var_name = _ts_python_target_name(target)
        if not var_name or var_name.split(".", 1)[0] in external_bindings:
            continue

        var_qn = f"var::{scope_key(graph, function_id)}::{var_name}"
        var_id = ensure_variable_node(graph, function_id, var_qn, var_name)

        # Check if value references params
        target_reads = _ts_python_read_names(positional[index]) if positional else value_names
        for param in params:
            if param in target_reads and param not in prior_definite:
                param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                param_id = ensure_variable_node(graph, function_id, param_qn, param)
                if not _has_edge_kind(graph, param_id, var_id, EdgeKind.DATA_FLOW):
                    graph.add_edge(param_id, var_id, _python_flow_edge(graph, function_id, node, source_text))
                    edges.append(DataFlowEdge(
                        source_id=param_id.value,
                        target_id=var_id.value,
                        source_kind="param",
                        target_kind="variable",
                        source_name=param,
                        target_name=var_name,
                        flow_type="param_flow",
                        source_text=_ts_node_text(node, source_text),
                        dialect="python",
                    ))

        for name in sorted(target_reads & prior_locals):
            local_id = graph.find_by_qname(f"var::{scope_key(graph, function_id)}::{name}")
            if local_id is None or local_id == var_id:
                continue
            if not _has_edge_kind(graph, local_id, var_id, EdgeKind.DATA_FLOW):
                graph.add_edge(local_id, var_id, _python_flow_edge(graph, function_id, node, source_text))
                edges.append(DataFlowEdge(
                    source_id=local_id.value, target_id=var_id.value,
                    source_kind="variable", target_kind="variable",
                    source_name=name, target_name=var_name, flow_type="assignment",
                    source_text=_ts_node_text(node, source_text), dialect="python",
                ))
        known_locals.add(var_name)
        definite_locals.add(var_name)

        # Function → variable flow
        if not _has_edge_kind(graph, function_id, var_id, EdgeKind.DATA_FLOW):
            graph.add_edge(function_id, var_id, _python_flow_edge(graph, function_id, node, source_text))
            edges.append(DataFlowEdge(
                source_id=function_id.value,
                target_id=var_id.value,
                source_kind="function",
                target_kind="variable",
                source_name=_node_name(graph, function_id),
                target_name=var_name,
                flow_type="assignment",
                source_text=_ts_node_text(node, source_text),
                dialect="python",
            ))

        # Track self.field assignments
        if target.type == "dotted_name":
            parts = _ts_python_dotted_parts(target, source_text)
            if parts and parts[0] == "self" and len(parts) > 1:
                field_name = parts[1]
                field_qn = f"var::{scope_key(graph, function_id)}::self.{field_name}"
                field_id = ensure_variable_node(graph, function_id, field_qn, f"self.{field_name}")
                if not _has_edge_kind(graph, var_id, field_id, EdgeKind.DATA_FLOW):
                    graph.add_edge(var_id, field_id, _python_flow_edge(graph, function_id, node, source_text))
                    edges.append(DataFlowEdge(
                        source_id=var_id.value,
                        target_id=field_id.value,
                        source_kind="variable",
                        target_kind="field",
                        source_name=var_name,
                        target_name=f"self.{field_name}",
                        flow_type="field_flow",
                        source_text=_ts_node_text(node, source_text),
                        dialect="python",
                    ))


def _ts_extract_python_method_chain(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract Python method chain (e.g., obj.method().other())."""
    func = node.children[0] if node.children else None
    if not func:
        return

    # Check for chained method calls
    if func.type == "call" and func.children:
        base = func.children[0]
        chain_name = _ts_python_call_chain(base, source_text)
        if chain_name and any(p in chain_name for p in params):
            chain_qn = f"var::{scope_key(graph, function_id)}::chain_{chain_name.split('.')[-1]}"
            chain_id = ensure_variable_node(graph, function_id, chain_qn, chain_name)
            for param in params:
                if param in chain_name:
                    param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                    param_id = ensure_variable_node(graph, function_id, param_qn, param)
                    if not _has_edge_kind(graph, param_id, chain_id, EdgeKind.DATA_FLOW):
                        graph.add_edge(param_id, chain_id, _python_flow_edge(graph, function_id, node, source_text))
                        edges.append(DataFlowEdge(
                            source_id=param_id.value,
                            target_id=chain_id.value,
                            source_kind="param",
                            target_kind="variable",
                            source_name=param,
                            target_name=chain_name,
                            flow_type="chain_flow",
                            source_text=_ts_node_text(node, source_text),
                            dialect="python",
                        ))


def _ts_extract_python_return(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
    known_locals: set[str],
    definite_locals: set[str],
) -> None:
    """Extract Python return statement."""
    if not node:
        return

    return_qn = f"return::{scope_key(graph, function_id)}"
    return_id = ensure_variable_node(graph, function_id, return_qn, "return_value")
    return_names = _ts_python_read_names(node)

    # Check if return references params
    for param in params:
        if param in return_names and param not in definite_locals:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, return_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, return_id, _python_flow_edge(graph, function_id, node, source_text))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=return_id.value,
                    source_kind="param",
                    target_kind="return_value",
                    source_name=param,
                    target_name="return_value",
                    flow_type="return_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="python",
                ))

    for name in sorted(return_names & known_locals):
        local_id = graph.find_by_qname(f"var::{scope_key(graph, function_id)}::{name}")
        if local_id is not None and not _has_edge_kind(graph, local_id, return_id, EdgeKind.DATA_FLOW):
            graph.add_edge(local_id, return_id, _python_flow_edge(graph, function_id, node, source_text))
            edges.append(DataFlowEdge(
                source_id=local_id.value, target_id=return_id.value,
                source_kind="variable", target_kind="return_value",
                source_name=name, target_name="return_value", flow_type="return_flow",
                source_text=_ts_node_text(node, source_text), dialect="python",
            ))

    # Function → return value flow
    if not _has_edge_kind(graph, function_id, return_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, return_id, _python_flow_edge(graph, function_id, node, source_text))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=return_id.value,
            source_kind="function",
            target_kind="return_value",
            source_name=_node_name(graph, function_id),
            target_name="return_value",
            flow_type="return_flow",
            source_text=_ts_node_text(node, source_text),
            dialect="python",
        ))


def _ts_python_target_name(node: Any) -> str | None:
    """Extract variable name from a Python assignment target."""
    if node.type == "identifier":
        return node.text.decode(errors="replace")
    elif node.type == "attribute":
        # Receiver paths are owner-local entities, not alias-resolved heap
        # locations. Computed receivers need separate identity evidence.
        fields = []
        current = node
        while current.type == "attribute":
            field = current.child_by_field_name("attribute")
            receiver = current.child_by_field_name("object")
            if field is None or receiver is None:
                return None
            fields.append((field.text or b"").decode(errors="replace"))
            current = receiver
        if current.type == "identifier" and current.text in {b"self", b"cls"}:
            return ".".join([(current.text or b"").decode(), *reversed(fields)])
        return None
    elif node.type == "dotted_name":
        parts = [child.text.decode(errors="replace") for child in node.children]
        return ".".join(parts)
    return None


def _ts_python_dotted_parts(node: Any, source: str) -> list[str]:
    """Extract parts of a dotted name node."""
    if node.type == "identifier":
        return [node.text.decode(errors="replace")]
    elif node.type == "dotted_name":
        parts: list[str] = []
        for child in node.children:
            if child.children:
                parts.extend(_ts_python_dotted_parts(child, source))
        return parts
    return []


def _ts_python_call_chain(node: Any, source: str) -> str | None:
    """Extract method call chain text."""
    if node.type == "identifier":
        return node.text.decode(errors="replace")
    elif node.type == "call":
        func = node.children[0] if node.children else None
        if func and func.type == "attribute":
            obj = func.children[0] if func.children else None
            method = func.children[-1] if func.children else None
            if obj and method:
                base = _ts_python_call_chain(obj, source)
                method_name = method.text.decode(errors="replace")
                if base:
                    return f"{base}.{method_name}"
                return method_name
    return None


def _ts_node_text(node: Any, source: str) -> str:
    """Extract text from a tree-sitter node."""
    return source.encode()[node.start_byte:node.end_byte].decode(errors="replace")


# ──────────────────────────────────────────────────────────────────────
# Rust tree-sitter extraction
# ──────────────────────────────────────────────────────────────────────

def _ts_extract_rust(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    source_path: str,
) -> list[DataFlowEdge]:
    """Extract data flow from Rust source using tree-sitter."""
    try:
        import tree_sitter as ts
        import tree_sitter_rust as tsrust
    except ImportError:
        return []

    edges: list[DataFlowEdge] = []
    lang = ts.Language(tsrust.language())
    parser = ts.Parser(lang)
    tree = parser.parse(source_text.encode())

    for node in tree.root_node.children:
        if node.type == "let_statement":
            _ts_extract_rust_let(graph, function_id, node, source_text, params, edges)
        elif node.type == "return_expression":
            if node.children:
                _ts_extract_rust_return(
                    graph, function_id, node.children[0], source_text, params, edges
                )
        elif node.type == "expression_statement":
            _ts_extract_rust_expression(
                graph, function_id, node, source_text, params, edges
            )

    return edges


def _ts_extract_rust_let(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract Rust let statement."""
    pattern = node.child_by_field_name("pattern")
    value = node.child_by_field_name("value")

    if not pattern or not value:
        return

    let_name = _ts_rust_pattern_name(pattern)
    if not let_name or let_name.startswith("_"):
        return

    let_qn = f"var::{scope_key(graph, function_id)}::{let_name}"
    let_id = ensure_variable_node(graph, function_id, let_qn, let_name)

    value_text = _ts_rust_expr_text(value, source_text)
    for param in params:
        if param in value_text:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, let_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, let_id, Edge.extracted(EdgeKind.DATA_FLOW))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=let_id.value,
                    source_kind="param",
                    target_kind="variable",
                    source_name=param,
                    target_name=let_name,
                    flow_type="param_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="rust",
                ))

    if not _has_edge_kind(graph, function_id, let_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, let_id, Edge.extracted(EdgeKind.DATA_FLOW))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=let_id.value,
            source_kind="function",
            target_kind="variable",
            source_name=_node_name(graph, function_id),
            target_name=let_name,
            flow_type="assignment",
            source_text=_ts_node_text(node, source_text),
            dialect="rust",
        ))

    # Track ? operator for error flow
    if "?" in value_text:
        error_qn = f"error::{scope_key(graph, function_id)}::{let_name}"
        error_id = ensure_variable_node(graph, function_id, error_qn, f"{let_name}?.error")
        if not _has_edge_kind(graph, let_id, error_id, EdgeKind.DATA_FLOW):
            graph.add_edge(let_id, error_id, Edge.extracted(EdgeKind.DATA_FLOW))
            edges.append(DataFlowEdge(
                source_id=let_id.value,
                target_id=error_id.value,
                source_kind="variable",
                target_kind="error",
                source_name=let_name,
                target_name=f"{let_name}?.error",
                flow_type="error_flow",
                source_text=_ts_node_text(node, source_text),
                dialect="rust",
            ))


def _ts_extract_rust_return(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract Rust return statement."""
    if not node:
        return

    return_qn = f"return::{scope_key(graph, function_id)}"
    return_id = ensure_variable_node(graph, function_id, return_qn, "return_value")
    return_text = _ts_rust_expr_text(node, source_text)

    for param in params:
        if param in return_text:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, return_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=return_id.value,
                    source_kind="param",
                    target_kind="return_value",
                    source_name=param,
                    target_name="return_value",
                    flow_type="return_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="rust",
                ))

    if not _has_edge_kind(graph, function_id, return_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=return_id.value,
            source_kind="function",
            target_kind="return_value",
            source_name=_node_name(graph, function_id),
            target_name="return_value",
            flow_type="return_flow",
            source_text=_ts_node_text(node, source_text),
            dialect="rust",
        ))


def _ts_extract_rust_expression(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract Rust expression statement (method calls, field writes, etc.)."""
    if not node.children:
        return

    child = node.children[0]
    if child.type == "call_expression":
        # Track method calls on params (e.g., param.method())
        func = child.child_by_field_name("function")
        if func:
            chain_text = _ts_rust_call_chain_text(func, source_text)
            for param in params:
                if param in chain_text:
                    chain_qn = f"var::{scope_key(graph, function_id)}::chain_{param}"
                    chain_id = ensure_variable_node(graph, function_id, chain_qn, chain_text)
                    param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                    param_id = ensure_variable_node(graph, function_id, param_qn, param)
                    if not _has_edge_kind(graph, param_id, chain_id, EdgeKind.DATA_FLOW):
                        graph.add_edge(param_id, chain_id, Edge.extracted(EdgeKind.DATA_FLOW))
                        edges.append(DataFlowEdge(
                            source_id=param_id.value,
                            target_id=chain_id.value,
                            source_kind="param",
                            target_kind="variable",
                            source_name=param,
                            target_name=chain_text,
                            flow_type="chain_flow",
                            source_text=_ts_node_text(node, source_text),
                            dialect="rust",
                        ))


def _ts_rust_pattern_name(node: Any) -> str | None:
    """Extract variable name from Rust let pattern."""
    if node.type == "identifier":
        return node.text.decode(errors="replace")
    return None


def _ts_rust_expr_text(node: Any, source: str) -> str:
    """Extract text from a Rust expression node."""
    start = node.start_point[0]
    end = node.end_point[0]
    line_start = node.start_point[1]
    line_end = node.end_point[1]
    lines = source.split('\n')
    if start == end:
        return lines[start][line_start:line_end + 1]
    result = [lines[start][line_start:]]
    result.extend(lines[start + 1:end])
    result.append(lines[end][:line_end + 1])
    return '\n'.join(result)


def _ts_rust_call_chain_text(node: Any, source: str) -> str:
    """Extract method call chain text."""
    if node.type == "identifier":
        return node.text.decode(errors="replace")
    elif node.type == "field_expression":
        base = _ts_rust_call_chain_text(node.child_by_field_name("source") or node, source)
        field = node.child_by_field_name("name")
        if field:
            return f"{base}.{field.text.decode(errors='replace')}"
        return base
    elif node.type == "call_expression":
        func = node.child_by_field_name("function")
        if func:
            return _ts_rust_call_chain_text(func, source)
    return ""


# ──────────────────────────────────────────────────────────────────────
# TypeScript/JavaScript tree-sitter extraction
# ──────────────────────────────────────────────────────────────────────

def _ts_extract_ts(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    source_path: str,
) -> list[DataFlowEdge]:
    """Extract data flow from TS/JS source using tree-sitter."""
    try:
        import tree_sitter as ts
        import tree_sitter_typescript as tstypescript
    except ImportError:
        return []

    edges: list[DataFlowEdge] = []
    lang = ts.Language(tstypescript.language_typescript())
    parser = ts.Parser(lang)
    tree = parser.parse(source_text.encode())

    for node in tree.root_node.children:
        if node.type == "lexical_declaration":
            _ts_extract_ts_let(graph, function_id, node, source_text, params, edges)
        elif node.type == "expression_statement":
            child = node.children[0] if node.children else None
            if child:
                _ts_extract_ts_expression(
                    graph, function_id, child, source_text, params, edges
                )
        elif node.type == "return_statement" and node.children:
            _ts_extract_ts_return(
                graph, function_id, node.children[0], source_text, params, edges
            )

    return edges


def _ts_extract_ts_let(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract TS/JS let/const/var declaration."""
    decl_spec = node.child_by_field_name("declarator")
    if not decl_spec:
        return

    declarator = decl_spec.child_by_field_name("name")
    value = decl_spec.child_by_field_name("value")

    if not declarator or not value:
        return

    var_name = _ts_ts_identifier_name(declarator)
    if not var_name or var_name.startswith("_"):
        return

    var_qn = f"var::{scope_key(graph, function_id)}::{var_name}"
    var_id = ensure_variable_node(graph, function_id, var_qn, var_name)

    value_text = _ts_ts_node_text(value, source_text)
    for param in params:
        if param in value_text:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, var_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=var_id.value,
                    source_kind="param",
                    target_kind="variable",
                    source_name=param,
                    target_name=var_name,
                    flow_type="param_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="typescript",
                ))

    if not _has_edge_kind(graph, function_id, var_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=var_id.value,
            source_kind="function",
            target_kind="variable",
            source_name=_node_name(graph, function_id),
            target_name=var_name,
            flow_type="assignment",
            source_text=_ts_node_text(node, source_text),
            dialect="typescript",
        ))


def _ts_extract_ts_expression(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract TS/JS expression statement."""
    # Check for assignment expression (e.g., x = expr)
    if node.type == "assignment_expression":
        left = node.child_by_field_name("left")
        right = node.child_by_field_name("right")
        if left and right:
            var_name = _ts_ts_identifier_name(left)
            if var_name and not var_name.startswith("_"):
                var_qn = f"var::{scope_key(graph, function_id)}::{var_name}"
                var_id = ensure_variable_node(graph, function_id, var_qn, var_name)
                value_text = _ts_ts_node_text(right, source_text)
                for param in params:
                    if param in value_text:
                        param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                        param_id = ensure_variable_node(graph, function_id, param_qn, param)
                        if not _has_edge_kind(graph, param_id, var_id, EdgeKind.DATA_FLOW):
                            graph.add_edge(param_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
                            edges.append(DataFlowEdge(
                                source_id=param_id.value,
                                target_id=var_id.value,
                                source_kind="param",
                                target_kind="variable",
                                source_name=param,
                                target_name=var_name,
                                flow_type="param_flow",
                                source_text=_ts_node_text(node, source_text),
                                dialect="typescript",
                            ))
                if not _has_edge_kind(graph, function_id, var_id, EdgeKind.DATA_FLOW):
                    graph.add_edge(function_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
                    edges.append(DataFlowEdge(
                        source_id=function_id.value,
                        target_id=var_id.value,
                        source_kind="function",
                        target_kind="variable",
                        source_name=_node_name(graph, function_id),
                        target_name=var_name,
                        flow_type="assignment",
                        source_text=_ts_node_text(node, source_text),
                        dialect="typescript",
                    ))

    # Check for method call chain
    elif node.type == "call_expression":
        func = node.child_by_field_name("function")
        if func:
            chain_text = _ts_ts_call_chain_text(func, source_text)
            if chain_text and any(p in chain_text for p in params):
                chain_qn = f"var::{scope_key(graph, function_id)}::chain_{chain_text.split('.')[-1]}"
                chain_id = ensure_variable_node(graph, function_id, chain_qn, chain_text)
                for param in params:
                    if param in chain_text:
                        param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                        param_id = ensure_variable_node(graph, function_id, param_qn, param)
                        if not _has_edge_kind(graph, param_id, chain_id, EdgeKind.DATA_FLOW):
                            graph.add_edge(param_id, chain_id, Edge.extracted(EdgeKind.DATA_FLOW))
                            edges.append(DataFlowEdge(
                                source_id=param_id.value,
                                target_id=chain_id.value,
                                source_kind="param",
                                target_kind="variable",
                                source_name=param,
                                target_name=chain_text,
                                flow_type="chain_flow",
                                source_text=_ts_node_text(node, source_text),
                                dialect="typescript",
                            ))


def _ts_extract_ts_return(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract TS/JS return statement."""
    if not node:
        return

    return_qn = f"return::{scope_key(graph, function_id)}"
    return_id = ensure_variable_node(graph, function_id, return_qn, "return_value")
    return_text = _ts_ts_node_text(node, source_text)

    for param in params:
        if param in return_text:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, return_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=return_id.value,
                    source_kind="param",
                    target_kind="return_value",
                    source_name=param,
                    target_name="return_value",
                    flow_type="return_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="typescript",
                ))

    if not _has_edge_kind(graph, function_id, return_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=return_id.value,
            source_kind="function",
            target_kind="return_value",
            source_name=_node_name(graph, function_id),
            target_name="return_value",
            flow_type="return_flow",
            source_text=_ts_node_text(node, source_text),
            dialect="typescript",
        ))


def _ts_ts_identifier_name(node: Any) -> str | None:
    """Extract identifier name from a TS node."""
    if node.type in ("identifier", "property_identifier"):
        return node.text.decode(errors="replace")
    return None


def _ts_ts_node_text(node: Any, source: str) -> str:
    """Extract text from a TS node."""
    start = node.start_point[0]
    end = node.end_point[0]
    line_start = node.start_point[1]
    line_end = node.end_point[1]
    lines = source.split('\n')
    if start == end:
        return lines[start][line_start:line_end + 1]
    result = [lines[start][line_start:]]
    result.extend(lines[start + 1:end])
    result.append(lines[end][:line_end + 1])
    return '\n'.join(result)


def _ts_ts_call_chain_text(node: Any, source: str) -> str:
    """Extract method call chain text."""
    if node.type == "identifier":
        return node.text.decode(errors="replace")
    elif node.type == "member_expression":
        obj = node.child_by_field_name("object")
        prop = node.child_by_field_name("property")
        if obj and prop:
            obj_text = _ts_ts_call_chain_text(obj, source)
            return f"{obj_text}.{prop.text.decode(errors='replace')}"
    elif node.type == "call_expression":
        func = node.child_by_field_name("function")
        if func:
            return _ts_ts_call_chain_text(func, source)
    return ""


# ──────────────────────────────────────────────────────────────────────
# Java tree-sitter extraction
# ──────────────────────────────────────────────────────────────────────

def _ts_extract_java(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    source_path: str,
) -> list[DataFlowEdge]:
    """Extract data flow from Java source using tree-sitter."""
    try:
        import tree_sitter as ts
        import tree_sitter_java as tsjava
    except ImportError:
        return []

    edges: list[DataFlowEdge] = []
    lang = ts.Language(tsjava.language())
    parser = ts.Parser(lang)
    tree = parser.parse(source_text.encode())

    for node in tree.root_node.children:
        if node.type == "local_variable_declaration":
            _ts_extract_java_var(
                graph, function_id, node, source_text, params, edges
            )
        elif node.type == "return_statement" and node.children:
            _ts_extract_java_return(
                graph, function_id, node.children[0], source_text, params, edges
            )

    return edges


def _ts_extract_java_var(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract Java local variable declaration."""
    declarator = node.child_by_field_name("declarator")
    if not declarator:
        return

    name_node = declarator.child_by_field_name("name")
    value_node = declarator.child_by_field_name("value")

    if not name_node or not value_node:
        return

    var_name = name_node.text.decode(errors="replace")
    if not var_name or var_name.startswith("_"):
        return

    var_qn = f"var::{scope_key(graph, function_id)}::{var_name}"
    var_id = ensure_variable_node(graph, function_id, var_qn, var_name)

    value_text = _ts_ts_node_text(value_node, source_text)
    for param in params:
        if param in value_text:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, var_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=var_id.value,
                    source_kind="param",
                    target_kind="variable",
                    source_name=param,
                    target_name=var_name,
                    flow_type="param_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="java",
                ))

    if not _has_edge_kind(graph, function_id, var_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=var_id.value,
            source_kind="function",
            target_kind="variable",
            source_name=_node_name(graph, function_id),
            target_name=var_name,
            flow_type="assignment",
            source_text=_ts_node_text(node, source_text),
            dialect="java",
        ))


def _ts_extract_java_return(
    graph: Graph,
    function_id: NodeId,
    node: Any,
    source_text: str,
    params: list[str],
    edges: list[DataFlowEdge],
) -> None:
    """Extract Java return statement."""
    if not node:
        return

    return_qn = f"return::{scope_key(graph, function_id)}"
    return_id = ensure_variable_node(graph, function_id, return_qn, "return_value")
    return_text = _ts_ts_node_text(node, source_text)

    for param in params:
        if param in return_text:
            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
            param_id = ensure_variable_node(graph, function_id, param_qn, param)
            if not _has_edge_kind(graph, param_id, return_id, EdgeKind.DATA_FLOW):
                graph.add_edge(param_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
                edges.append(DataFlowEdge(
                    source_id=param_id.value,
                    target_id=return_id.value,
                    source_kind="param",
                    target_kind="return_value",
                    source_name=param,
                    target_name="return_value",
                    flow_type="return_flow",
                    source_text=_ts_node_text(node, source_text),
                    dialect="java",
                ))

    if not _has_edge_kind(graph, function_id, return_id, EdgeKind.DATA_FLOW):
        graph.add_edge(function_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
        edges.append(DataFlowEdge(
            source_id=function_id.value,
            target_id=return_id.value,
            source_kind="function",
            target_kind="return_value",
            source_name=_node_name(graph, function_id),
            target_name="return_value",
            flow_type="return_flow",
            source_text=_ts_node_text(node, source_text),
            dialect="java",
        ))


# ──────────────────────────────────────────────────────────────────────
# Backward-compatible regex extraction (unchanged from original)
# ──────────────────────────────────────────────────────────────────────

def extract_assignments(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    dialect: str = "unknown",
) -> list[DataFlowEdge]:
    """Extract assignment edges: `let/var/mut x = expr` or `x = expr`."""
    edges: list[DataFlowEdge] = []
    lines = source_text.splitlines()

    for line in lines:
        trimmed = line.strip()
        if not trimmed or trimmed.startswith("//") or trimmed.startswith("#") or trimmed.startswith("/*"):
            continue

        result = parse_assignment(trimmed)
        if result is None:
            continue

        var_name, expr = result
        if not var_name or var_name.startswith("_"):
            continue

        # Create variable node
        var_qn = f"var::{scope_key(graph, function_id)}::{var_name}"
        var_id = ensure_variable_node(graph, function_id, var_qn, var_name)

        # Emit DataFlow from params if expr references them
        for param in params:
            if param in expr:
                param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                param_id = ensure_variable_node(graph, function_id, param_qn, param)
                if not _has_edge_kind(graph, param_id, var_id, EdgeKind.DATA_FLOW):
                    graph.add_edge(param_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
                    edges.append(DataFlowEdge(
                        source_id=param_id.value,
                        target_id=var_id.value,
                        source_kind="param",
                        target_kind="variable",
                        source_name=param,
                        target_name=var_name,
                        flow_type="param_flow",
                        source_text=trimmed,
                        dialect=dialect,
                    ))

        # Emit DataFlow from function to variable
        if not _has_edge_kind(graph, function_id, var_id, EdgeKind.DATA_FLOW):
            graph.add_edge(function_id, var_id, Edge.extracted(EdgeKind.DATA_FLOW))
            edges.append(DataFlowEdge(
                source_id=function_id.value,
                target_id=var_id.value,
                source_kind="function",
                target_kind="variable",
                source_name=_node_name(graph, function_id),
                target_name=var_name,
                flow_type="assignment",
                source_text=trimmed,
                dialect=dialect,
            ))

    return edges


def extract_return_flow(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    dialect: str = "unknown",
) -> list[DataFlowEdge]:
    """Extract return value flow: `return expr`."""
    edges: list[DataFlowEdge] = []
    lines = source_text.splitlines()

    for line in lines:
        trimmed = line.strip()
        if not trimmed or trimmed.startswith("//") or trimmed.startswith("#"):
            continue

        return_expr = parse_return(trimmed)
        if return_expr is None:
            continue

        if not return_expr.strip():
            continue

        # Check if return value references a parameter
        for param in params:
            if param in return_expr:
                return_qn = f"return::{scope_key(graph, function_id)}"
                return_id = ensure_variable_node(graph, function_id, return_qn, "return_value")
                param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                param_id = ensure_variable_node(graph, function_id, param_qn, param)
                if not _has_edge_kind(graph, param_id, return_id, EdgeKind.DATA_FLOW):
                    graph.add_edge(param_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
                    edges.append(DataFlowEdge(
                        source_id=param_id.value,
                        target_id=return_id.value,
                        source_kind="param",
                        target_kind="return_value",
                        source_name=param,
                        target_name="return_value",
                        flow_type="return_flow",
                        source_text=trimmed,
                        dialect=dialect,
                    ))

        # Emit DataFlow from function to its return value
        return_qn = f"return::{scope_key(graph, function_id)}"
        return_id = ensure_variable_node(graph, function_id, return_qn, "return_value")
        if not _has_edge_kind(graph, function_id, return_id, EdgeKind.DATA_FLOW):
            graph.add_edge(function_id, return_id, Edge.extracted(EdgeKind.DATA_FLOW))
            edges.append(DataFlowEdge(
                source_id=function_id.value,
                target_id=return_id.value,
                source_kind="function",
                target_kind="return_value",
                source_name=_node_name(graph, function_id),
                target_name="return_value",
                flow_type="return_flow",
                source_text=trimmed,
                dialect=dialect,
            ))

    return edges


def extract_field_assignments(
    graph: Graph,
    function_id: NodeId,
    source_text: str,
    params: list[str],
    dialect: str = "unknown",
) -> list[DataFlowEdge]:
    """Extract field assignment patterns: `self.field = expr` or `obj.field = expr`."""
    edges: list[DataFlowEdge] = []
    lines = source_text.splitlines()

    # Pattern: self.field = expr (Python)
    if dialect in ("python", "unknown"):
        for line in lines:
            trimmed = line.strip()
            if trimmed.startswith("self."):
                result = parse_assignment(trimmed)
                if result:
                    field_name, expr = result
                    if not field_name or field_name.startswith("_"):
                        continue

                    field_qn = f"var::{scope_key(graph, function_id)}::self.{field_name}"
                    field_id = ensure_variable_node(graph, function_id, field_qn, f"self.{field_name}")

                    # Check if expr references params
                    for param in params:
                        if param in expr:
                            param_qn = f"param::{scope_key(graph, function_id)}::{param}"
                            param_id = ensure_variable_node(graph, function_id, param_qn, param)
                            if not _has_edge_kind(graph, param_id, field_id, EdgeKind.DATA_FLOW):
                                graph.add_edge(param_id, field_id, Edge.extracted(EdgeKind.DATA_FLOW))
                                edges.append(DataFlowEdge(
                                    source_id=param_id.value,
                                    target_id=field_id.value,
                                    source_kind="param",
                                    target_kind="field",
                                    source_name=param,
                                    target_name=f"self.{field_name}",
                                    flow_type="field_flow",
                                    source_text=trimmed,
                                    dialect=dialect,
                                ))

                    if not _has_edge_kind(graph, function_id, field_id, EdgeKind.DATA_FLOW):
                        graph.add_edge(function_id, field_id, Edge.extracted(EdgeKind.DATA_FLOW))
                        edges.append(DataFlowEdge(
                            source_id=function_id.value,
                            target_id=field_id.value,
                            source_kind="function",
                            target_kind="field",
                            source_name=_node_name(graph, function_id),
                            target_name=f"self.{field_name}",
                            flow_type="field_flow",
                            source_text=trimmed,
                            dialect=dialect,
                        ))

    return edges


def parse_assignment(line: str) -> tuple[str, str] | None:
    """Parse an assignment from a line of code.

    Returns (variable_name, expression) or None.
    Handles: let/var/mut x = expr, x = expr, self.field = expr
    """
    s = line.strip()

    # Strip leading self. for Python field assignments
    if s.startswith("self."):
        s = s[5:]

    # Strip `let ` prefix
    if s.startswith("let ") or s.startswith("mut "):
        s = s[4:]

    # Find the equals sign
    eq_pos = s.find("=")
    if eq_pos == -1:
        return None

    before_eq = s[:eq_pos].strip()
    after_eq = s[eq_pos + 1:].strip()

    # Handle `var: Type` — strip everything after ':'
    var_name = before_eq.split(":")[0].strip()

    if not var_name or var_name.startswith("_"):
        return None

    return (var_name, after_eq)


def parse_return(line: str) -> str | None:
    """Parse a return statement, extracting the expression after `return`."""
    trimmed = line.strip()

    if trimmed.startswith("return ") or trimmed.startswith("return\t"):
        after = trimmed[7:]  # skip "return "
        expr = after.rstrip(";").strip()
        return expr
    elif trimmed == "return":
        return ""
    return None


def extract_params(source_text: str, source_path: str = "") -> list[str]:
    """Build a parameter list from a function's source text.

    Extracts parameter names from function signatures across languages.
    Uses dialect from source_path to choose the right parser.
    """
    if _detect_dialect(source_path) == "python":
        return _extract_python_params(source_text)
    params: list[str] = []

    for line in source_text.splitlines():
        trimmed = line.strip()

        # Rust: `fn name(args) {`
        if trimmed.startswith("fn ") or trimmed.startswith("pub fn "):
            result = _extract_rust_params(trimmed)
            if result:
                params.extend(result)
            break

        # Python: `def name(args):` or `async def name(args):`
        if trimmed.startswith("def ") or trimmed.startswith("async def "):
            result = _extract_python_params(source_text)
            if result:
                params.extend(result)
            break

        # TypeScript/JS: `function name(args)` or class methods
        if (trimmed.startswith("function ") or trimmed.startswith("public ")
                or trimmed.startswith("private ") or trimmed.startswith("protected ")):
            result = _extract_ts_params(trimmed)
            if result:
                params.extend(result)
            break

        # Go: `func name(args)`
        if trimmed.startswith("func ") or trimmed.startswith("func ("):
            result = _extract_go_params(trimmed)
            if result:
                params.extend(result)
            break

    return params


def _extract_rust_params(line: str) -> list[str]:
    """Extract Rust function parameters."""
    paren_start = line.find("(")
    paren_end = line.find(")")
    if paren_start == -1 or paren_end == -1:
        return []

    args = line[paren_start + 1:paren_end]
    params: list[str] = []

    for arg in args.split(","):
        arg = arg.strip()
        if not arg or arg in ("self", "&self", "&mut self"):
            continue

        # Extract parameter name (before ':' or '=')
        name = arg.split(":")[0].split("=")[0].strip()
        # Strip & and mut prefixes
        name = name.removeprefix("&mut ").removeprefix("&").strip()

        if name and not name.startswith("_"):
            params.append(name)

    return params if params else []


def _extract_python_params(source: str) -> list[str]:
    """Read formal parameter bindings from one Python definition snippet."""
    try:
        import tree_sitter as ts
        import tree_sitter_python
    except ImportError:
        return []
    root = ts.Parser(ts.Language(tree_sitter_python.language())).parse(source.encode()).root_node
    definition = next((child for child in root.named_children if child.type != "comment"), None)
    if definition is not None and definition.type == "decorated_definition":
        definition = definition.child_by_field_name("definition")
    if definition is None or definition.type != "function_definition":
        return []
    parameters = definition.child_by_field_name("parameters")
    if parameters is None or parameters.has_error:
        return []
    names = []
    wrappers = {"identifier", "list_splat_pattern", "dictionary_splat_pattern"}
    for parameter in parameters.named_children:
        name = parameter if parameter.type == "identifier" else parameter.child_by_field_name("name")
        if name is None:
            name = next((child for child in parameter.named_children if child.type in wrappers), None)
        while name is not None and name.type in {"list_splat_pattern", "dictionary_splat_pattern"}:
            name = next(iter(name.named_children), None)
        if name is not None and name.type == "identifier":
            names.append((name.text or b"").decode())
    return names


def _extract_ts_params(line: str) -> list[str]:
    """Extract TypeScript/JavaScript function parameters."""
    paren_start = line.find("(")
    paren_end = line.find(")")
    if paren_start == -1 or paren_end == -1:
        return []

    args = line[paren_start + 1:paren_end]
    params: list[str] = []

    for arg in args.split(","):
        arg = arg.strip()
        if not arg:
            continue

        # Strip type annotations: `name: Type`, `name: Type = default`
        name = arg.split(":")[0].split("=")[0].strip()
        # Strip access modifiers and `this`
        for modifier in ("public ", "private ", "protected "):
            name = name.removeprefix(modifier).strip()
        name = name.rstrip("?").strip()

        if name and name != "this" and not name.startswith("_"):
            params.append(name)

    return params if params else []


def _extract_go_params(line: str) -> list[str]:
    """Extract Go function parameters."""
    # Handle receiver: func (r *Receiver) Method(args)
    receiver_end = line.find(")")
    if receiver_end != -1 and line.find("(") < receiver_end:
        # Strip receiver
        line = line[receiver_end + 1:]

    paren_start = line.find("(")
    paren_end = line.find(")")
    if paren_start == -1 or paren_end == -1:
        return []

    args = line[paren_start + 1:paren_end]
    params: list[str] = []

    for arg in args.split(","):
        arg = arg.strip()
        if not arg:
            continue

        # Go: `name Type` or `names Type` (multiple vars)
        name_part = arg.split()[0] if arg.split() else ""
        name_part = name_part.rstrip("*").strip()

        if name_part and name_part != "nil" and not name_part.startswith("_"):
            params.append(name_part)

    return params if params else []


def ensure_variable_node(
    graph: Graph,
    function_id: NodeId,
    qn: str,
    name: str,
) -> NodeId:
    """Ensure a variable node exists in the graph for this function."""
    existing = graph.find_by_qname(qn)
    if existing is not None:
        return existing

    node = Node(
        kind=NodeKind.VARIABLE,
        name=name,
        qualified_name=qn,
    ).with_property("function_id", scope_key(graph, function_id))
    return graph.add_node(node)


def _has_edge_kind(
    graph: Graph,
    src: NodeId,
    dst: NodeId,
    kind: EdgeKind,
) -> bool:
    """Check if an edge with the given kind exists between src and dst."""
    for neighbor, edge in graph.out_neighbors(src):
        if neighbor.value == dst.value and edge.kind == kind:
            return True
    return False
