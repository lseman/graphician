"""Definition-site slices are checked against independently frozen source fixtures."""

import hashlib
import json
from pathlib import Path

import pytest

from graphician.analysis.python_statement_slice import (
    StatementAnalysisLimitError,
    backward_return_slice,
    statement_slice,
)

FIXTURES = json.loads((Path(__file__).resolve().parents[1] / "evaluate/configs/python-statement-slicing-development.json").read_text())


@pytest.mark.parametrize("case", FIXTURES["cases"], ids=lambda case: case["name"])
def test_frozen_definition_site_semantics(case):
    source = case["source"]
    assert hashlib.sha256(source.encode()).hexdigest() == case["source_sha256"]
    result = backward_return_slice(source, case["owner"])
    assert set(result["parameter_names"]) == set(case["expected_parameter_names"])
    assert set(case["required_statement_start_lines"]) <= set(result["statement_start_lines"])
    assert not set(case["excluded_statement_start_lines"]) & set(result["statement_start_lines"])
    assert result["work_steps"] <= result["max_steps"]
    assert result["analysis_node_count"] <= result["max_nodes"]


def test_continue_carries_definitions_but_skips_unreachable_body_statements():
    result = backward_return_slice('''def work(source, wrong, flags):
    value = 0
    for flag in flags:
        if flag:
            value = source
            continue
            unreachable = wrong
        copied = value
    return copied
''')
    assert result["parameter_names"] == ["source"]
    assert 7 not in result["statement_start_lines"]
    assert result["analysis_status"] == "supported_subset"


def test_break_bypasses_else_and_overwritten_initial_definition():
    result = backward_return_slice('''def work(seed, stopped, finished, flags):
    value = seed
    for flag in flags:
        if flag:
            value = stopped
            break
    else:
        value = finished
    return value
''')
    assert result["parameter_names"] == ["finished", "stopped"]
    assert 2 not in result["statement_start_lines"]
    assert {5, 8, 9} <= set(result["statement_start_lines"])


@pytest.mark.parametrize("budgets", [{"max_nodes": 1}, {"max_steps": 1}])
def test_analysis_budget_exhaustion_is_explicit(budgets):
    with pytest.raises(StatementAnalysisLimitError, match="budget exhausted"):
        backward_return_slice("def work(source):\n    value = source\n    return value\n", **budgets)


def test_unsupported_exception_flow_is_marked_partial():
    result = backward_return_slice('''def work(value):
    try:
        value = 42
    except Exception:
        pass
    return value
''')
    assert result["experimental"] is True
    assert result["analysis_status"] == "partial"
    assert "Try" in result["unsupported"]


def test_invalid_syntax_is_not_returned_as_a_successful_partial_slice():
    with pytest.raises(SyntaxError):
        backward_return_slice("def work(:")


@pytest.mark.parametrize("statement", [
    "local, obj.field = values",
    "local = obj.field = values",
    "local, obj[0] = values",
    "for local, obj.field in values:\n        pass",
    "for obj.field in values:\n        pass",
])
def test_nonlocal_target_is_reported_even_with_local_bindings(statement):
    result = backward_return_slice(f"def work(values, obj):\n    {statement}\n    return obj\n")
    assert result["analysis_status"] == "partial"
    assert "non_local_target" in result["unsupported"]


@pytest.mark.parametrize("statement,name", [
    ("import package.child", "package"),
    ("import package.child as local", "local"),
    ("from package import child", "child"),
    ("from .package import child as local", "local"),
    ("import first, package.child as local", "local"),
])
def test_import_binding_replaces_parameter_definition(statement, name):
    result = backward_return_slice(f"def work({name}):\n    {statement}\n    return {name}\n")
    assert result["analysis_status"] == "supported_subset"
    assert result["parameter_names"] == []
    assert result["statement_start_lines"] == [2, 3]
    assert [node["kind"] for node in result["nodes"]] == ["import_binding", "return"]


def test_conditional_import_joins_prior_parameter_definition():
    result = backward_return_slice('''def work(value, flag):
    if flag:
        from package import value
    return value
''')
    assert result["parameter_names"] == ["value"]
    assert result["statement_start_lines"] == [3, 4]


def test_dotted_import_does_not_bind_leaf_name():
    result = backward_return_slice("def work(child):\n    import package.child\n    return child\n")
    assert result["parameter_names"] == ["child"]
    assert result["statement_start_lines"] == [3]


def test_import_global_binding_stays_explicitly_partial():
    result = backward_return_slice("def work():\n    global value\n    from package import value\n    return value\n")
    assert result["analysis_status"] == "partial"
    assert "external_binding_flow" in result["unsupported"]
    assert not any(node["kind"] == "import_binding" for node in result["nodes"])


def test_wildcard_import_is_never_reported_as_known_local_bindings():
    result = backward_return_slice("def work(value):\n    from package import *\n    return value\n")
    assert result["analysis_status"] == "partial"
    assert "wildcard_import_bindings" in result["unsupported"]


def test_deleted_local_does_not_retain_its_old_definition_in_partial_result():
    result = backward_return_slice("def work(source):\n    value = source\n    del value\n    return value\n")
    assert result["analysis_status"] == "partial"
    assert "Delete" in result["unsupported"]
    assert result["parameter_names"] == []
    assert result["statement_start_lines"] == [4]


def test_conditional_deletion_preserves_definition_from_other_branch():
    result = backward_return_slice("def work(value, flag):\n    if flag:\n        del value\n    return value\n")
    assert result["parameter_names"] == ["value"]
    assert result["analysis_status"] == "partial"


def test_reassignment_after_deletion_uses_new_definition():
    result = backward_return_slice('''def work(first, second):
    value = first
    del value
    value = second
    return value
''')
    assert result["parameter_names"] == ["second"]
    assert result["statement_start_lines"] == [4, 5]


def test_mixed_delete_kills_local_without_killing_attribute_receiver():
    result = backward_return_slice("def work(local, obj):\n    del local, obj.field\n    return local, obj\n")
    assert result["parameter_names"] == ["obj"]
    assert {"Delete", "non_local_target"} <= set(result["unsupported"])


def test_unpacking_deletion_kills_all_lexical_targets():
    result = backward_return_slice("def work(first, second, kept):\n    del (first, second)\n    return first, second, kept\n")
    assert result["parameter_names"] == ["kept"]


def test_line_criterion_selects_overwritten_definition_without_return_dependency():
    source = "def work(first, second):\n    value = first\n    value = second\n    return value\n"
    early = backward_return_slice(source, criterion_line=2)
    late = backward_return_slice(source, criterion_line=3)
    assert early["parameter_names"] == ["first"]
    assert late["parameter_names"] == ["second"]
    assert early["statement_start_lines"] == [2]
    assert late["statement_start_lines"] == [3]
    assert early["criterion"] == "statement_line"
    assert len(early["criterion_node_ids"]) == 1


def test_line_criterion_works_without_explicit_return():
    result = backward_return_slice("def work(source):\n    value = source\n", criterion_line=2)
    assert result["parameter_names"] == ["source"]


@pytest.mark.parametrize("line", [True, 0, -1, 2.0, "2", 1, 99])
def test_invalid_or_unmodeled_line_criterion_fails_explicitly(line):
    with pytest.raises(ValueError, match="criterion_line"):
        backward_return_slice("def work(source):\n    return source\n", criterion_line=line)


def test_line_with_multiple_statement_sites_keeps_all_roots():
    result = backward_return_slice("def work(first, second):\n    a = first; b = second\n", criterion_line=2)
    assert result["parameter_names"] == ["first", "second"]
    assert len(result["criterion_node_ids"]) == 2


def test_forward_slice_stops_at_overwrite():
    source = "def work(first, second):\n    value = first\n    value = second\n    return value\n"
    early = statement_slice(source, criterion_line=2, direction="forward")
    late = statement_slice(source, criterion_line=3, direction="forward")
    assert early["statement_start_lines"] == [2]
    assert late["statement_start_lines"] == [3, 4]
    assert late["parameter_names"] == []  # Forward follows consumers, not prerequisites.
    assert late["direction"] == "forward"


def test_forward_slice_follows_rename_chain_without_sibling_dependencies():
    result = statement_slice('''def work(source, other):
    first = source
    second = first + other
    unrelated = other
    return second
''', criterion_line=2, direction="forward")
    assert result["statement_start_lines"] == [2, 3, 5]
    assert result["parameter_names"] == []


def test_forward_slice_follows_loop_carried_definition():
    result = statement_slice('''def work(source, flags):
    carried = source
    for flag in flags:
        copied = carried
        carried = copied
    return carried
''', criterion_line=2, direction="forward")
    assert result["statement_start_lines"] == [2, 4, 5, 6]


@pytest.mark.parametrize("direction", ["both", None, [], 1])
def test_invalid_slice_direction_is_explicit(direction):
    with pytest.raises(ValueError, match="direction"):
        statement_slice("def work():\n    return 1\n", direction=direction)


def test_forward_slice_requires_explicit_criterion():
    with pytest.raises(ValueError, match="criterion_line"):
        statement_slice("def work():\n    return 1\n", direction="forward")


def test_parameter_forward_slice_includes_expression_consumer_before_overwrite():
    result = statement_slice('''def work(source, other):
    value = source
    send(value)
    value = other
    send(value)
    return value
''', criterion_parameter="source", direction="forward")
    assert result["criterion"] == "parameter"
    assert result["parameter_names"] == ["source"]
    assert result["statement_start_lines"] == [2, 3]
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "assignment", "expression_use"]
    assert result["analysis_status"] == "partial"
    assert "expression_effects" in result["unsupported"]


def test_expression_line_backward_slice_reports_arguments_and_receiver():
    result = statement_slice("def work(client, value):\n    client.send(value)\n", criterion_line=2)
    assert result["parameter_names"] == ["client", "value"]
    assert result["analysis_status"] == "partial"


@pytest.mark.parametrize("name", ["first", "rest", "option", "kwargs"])
def test_parameter_criterion_resolves_all_parameter_forms(name):
    result = statement_slice("def work(first, /, *rest, option=None, **kwargs):\n    return first, rest, option, kwargs\n",
                             criterion_parameter=name, direction="forward")
    assert result["parameter_names"] == [name]
    assert result["statement_start_lines"] == [2]


@pytest.mark.parametrize("name", ["missing", "", True, 2])
def test_invalid_parameter_criterion_is_explicit(name):
    with pytest.raises(ValueError, match="criterion_parameter"):
        statement_slice("def work(value):\n    return value\n", criterion_parameter=name)


def test_parameter_and_line_criteria_cannot_be_combined():
    with pytest.raises(ValueError, match="mutually exclusive"):
        statement_slice("def work(value):\n    return value\n", criterion_parameter="value", criterion_line=2)


def test_forward_parameter_reaches_condition_without_inventing_control_edges():
    result = statement_slice('''def work(flag, value):
    if flag:
        result = value
    else:
        result = 0
    return result
''', criterion_parameter="flag", direction="forward")
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "condition_use"]
    assert result["nodes"][1]["source_text"] == "flag"
    assert result["statement_start_lines"] == [2]
    assert "no_control_dependencies" in result["limitations"]


def test_while_predicate_reads_loop_carried_definitions():
    source = '''def work(initial, replacement):
    ready = initial
    while ready:
        ready = replacement
    return ready
'''
    backward = statement_slice(source, criterion_line=3)
    assert backward["parameter_names"] == ["initial", "replacement"]
    assert backward["statement_start_lines"] == [2, 3, 4]
    forward = statement_slice(source, criterion_line=4, direction="forward")
    assert forward["statement_start_lines"] == [3, 4, 5]


def test_while_break_skips_predicate_reevaluation():
    result = statement_slice('''def work(initial, stopped):
    ready = initial
    while ready:
        ready = stopped
        break
    return ready
''', criterion_line=3)
    assert result["parameter_names"] == ["initial"]
    assert result["statement_start_lines"] == [2, 3]


def test_while_continue_reevaluates_predicate_with_new_definition():
    result = statement_slice('''def work(initial, next_value):
    ready = initial
    while ready:
        ready = next_value
        continue
    return ready
''', criterion_line=3)
    assert result["parameter_names"] == ["initial", "next_value"]


def test_multiline_predicate_reports_only_expression_source():
    result = statement_slice('''def work(first, second):
    if (
        first and
        second
    ):
        return 1
    return 0
''', criterion_line=3)
    assert result["parameter_names"] == ["first", "second"]
    predicate = next(node for node in result["nodes"] if node["kind"] == "condition_use")
    assert predicate["source_text"] == "first and\n        second"
    assert (predicate["line_start"], predicate["line_end"]) == (3, 4)


def test_with_body_replaces_old_definition_in_partial_slice():
    result = statement_slice('''def work(first, second, manager):
    value = first
    with manager:
        value = second
    return value
''')
    assert result["parameter_names"] == ["second"]
    assert result["statement_start_lines"] == [4, 5]
    assert result["analysis_status"] == "partial"
    assert "With" in result["unsupported"]


def test_with_managers_bind_left_to_right_and_trace_return():
    result = statement_slice('''def work(manager):
    with manager as first, first.child() as second:
        return second
''')
    assert result["parameter_names"] == ["manager"]
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "context_binding", "context_binding", "return"]
    assert result["analysis_status"] == "partial"


def test_with_return_terminates_normal_path():
    result = statement_slice('''def work(manager, correct, wrong):
    with manager:
        return correct
    return wrong
''')
    assert result["parameter_names"] == ["correct"]
    assert result["statement_start_lines"] == [3]
    assert "With" in result["unsupported"]


def test_async_with_unpacking_bindings_remain_explicitly_partial():
    result = statement_slice('''async def work(manager):
    async with manager as (first, second):
        return second
''')
    assert result["parameter_names"] == ["manager"]
    assert "AsyncWith" in result["unsupported"]


def test_forward_context_binding_reaches_body_expression_use():
    result = statement_slice('''def work(manager):
    with manager as value:
        consume(value)
''', criterion_parameter="manager", direction="forward")
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "context_binding", "expression_use"]
    assert {"With", "expression_effects"} <= set(result["unsupported"])


@pytest.mark.parametrize("indent", ["", "    ", "\t"])
def test_column_criterion_selects_same_line_definition_in_original_snippet(indent):
    source = (f"{indent}def work(first, second):\n"
              f"{indent}    café = first; chosen = second\n"
              f"{indent}    return chosen\n")
    column = len(f"{indent}    café = first; ".encode())
    result = statement_slice(source, criterion_line=2, criterion_column=column)
    assert result["parameter_names"] == ["second"]
    assignment = next(node for node in result["nodes"] if node["kind"] == "assignment")
    assert assignment["column_start"] == column
    assert assignment["column_end"] == column + len(b"chosen = second")
    assert result["column_unit"] == "utf8_bytes"
    assert result["column_scope"] == "original_snippet"
    assert result["column_end_exclusive"] is True
    line = source.splitlines()[1].encode()
    assert line[assignment["column_start"]:assignment["column_end"]].decode() == "chosen = second"


@pytest.mark.parametrize("column", [-1, True, "4", 4.0])
def test_invalid_column_criterion_is_explicit(column):
    with pytest.raises(ValueError, match="criterion_column"):
        statement_slice("def work():\n    return 1\n", criterion_line=2, criterion_column=column)


def test_column_criterion_requires_line_and_exact_modeled_start():
    source = "def work():\n    return 1\n"
    with pytest.raises(ValueError, match="requires criterion_line"):
        statement_slice(source, criterion_column=4)
    with pytest.raises(ValueError, match="no analyzed"):
        statement_slice(source, criterion_line=2, criterion_column=5)


def test_raise_line_traces_exception_and_explicit_cause_inputs():
    result = statement_slice('''def work(message, cause):
    error = ValueError(message)
    raise error from cause
''', criterion_line=3)
    assert result["parameter_names"] == ["cause", "message"]
    assert result["statement_start_lines"] == [2, 3]
    assert result["analysis_status"] == "partial"
    assert "exception_control_flow" in result["unsupported"]


def test_forward_input_reaches_raise_but_not_unreachable_consumers():
    result = statement_slice('''def work(value):
    raise ValueError(value)
    consume(value)
    return value
''', criterion_parameter="value", direction="forward")
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "raise_use"]
    assert result["statement_start_lines"] == [2]


def test_bare_raise_is_an_explicit_partial_site_without_invented_value_inputs():
    result = statement_slice("def work():\n    raise\n", criterion_line=2)
    assert [node["kind"] for node in result["nodes"]] == ["raise_use"]
    assert result["parameter_names"] == []
    assert result["analysis_status"] == "partial"


def test_assertion_line_traces_test_and_conditional_message_inputs():
    result = statement_slice("def work(flag, message):\n    assert flag, message\n", criterion_line=2)
    assert result["parameter_names"] == ["flag", "message"]
    assert result["nodes"][-1]["kind"] == "assertion_use"
    assert "Assert" in result["unsupported"]


def test_forward_assertion_use_preserves_following_value_definition():
    result = statement_slice('''def work(value):
    assert value
    copied = value
    return copied
''', criterion_parameter="value", direction="forward")
    assert result["statement_start_lines"] == [2, 3, 4]
    assert result["analysis_status"] == "partial"


def test_try_and_handler_returns_are_both_traced_as_partial():
    result = statement_slice('''def work(source, fallback):
    try:
        return convert(source)
    except ValueError:
        return fallback
''')
    assert result["parameter_names"] == ["fallback", "source"]
    assert result["analyzed_return_count"] == 2
    assert result["analysis_status"] == "partial"
    assert "Try" in result["unsupported"]


def test_handler_sees_intermediate_body_definitions_before_throwing():
    result = statement_slice('''def work(first, second):
    value = 0
    try:
        value = first
        consume()
        value = second
    except Exception:
        return value
    return 0
''')
    assert result["parameter_names"] == ["first", "second"]


def test_explicit_exception_binding_tracks_raise_value_and_is_cleared():
    source = '''def work(source, error):
    try:
        raise ValueError(source)
    except ValueError as error:
        captured = error
    return captured, error
'''
    result = statement_slice(source)
    assert result["parameter_names"] == ["source"]
    assert any(node["kind"] == "exception_binding" for node in result["nodes"])


def test_try_else_runs_on_normal_body_path_and_finally_overwrites_values():
    result = statement_slice('''def work(first, second, final):
    try:
        value = first
    except Exception:
        value = second
    else:
        value = 0
    finally:
        value = final
    return value
''')
    assert result["parameter_names"] == ["final"]


def test_finally_return_overrides_pending_return_roots():
    result = statement_slice('''def work(first, second):
    try:
        return first
    finally:
        return second
''')
    assert result["parameter_names"] == ["second"]
    assert result["statement_start_lines"] == [5]


def test_finally_raise_overrides_pending_return_without_inventing_return_root():
    result = statement_slice('''def work(first):
    try:
        return first
    finally:
        raise RuntimeError()
''')
    assert result["criterion_status"] == "no_analyzed_return_sites"
    assert result["nodes"] == []


def test_finally_override_preserves_returns_outside_its_own_region():
    result = statement_slice('''def work(flag, outside, replaced, final):
    if flag:
        return outside
    try:
        return replaced
    finally:
        return final
''')
    assert result["parameter_names"] == ["final", "outside"]


def test_conditional_finally_return_keeps_possible_pending_return():
    result = statement_slice('''def work(flag, first, second):
    try:
        return first
    finally:
        if flag:
            return second
''')
    assert result["parameter_names"] == ["first", "second"]


def test_match_capture_replaces_old_binding_even_when_guard_fails():
    result = statement_slice('''def work(subject, value, flag):
    match subject:
        case value if flag:
            pass
    return value
''')
    assert result["parameter_names"] == ["subject"]
    assert result["analysis_status"] == "partial"
    assert "Match" in result["unsupported"]


@pytest.mark.parametrize("pattern,returned", [
    ("[first, *rest]", "first, rest"),
    ('{"key": value, **rest}', "value, rest"),
    ("[value] | (value,)", "value"),
    ("[value] as whole", "value, whole"),
])
def test_match_pattern_binding_forms_trace_subject(pattern, returned):
    result = statement_slice(f'''def work(subject):
    match subject:
        case {pattern}:
            return {returned}
        case _:
            return None
''')
    assert result["parameter_names"] == ["subject"]
    assert any(node["kind"] == "pattern_binding" for node in result["nodes"])


def test_class_pattern_reads_constructor_and_binds_attributes():
    result = statement_slice('''def work(subject, kind):
    match subject:
        case kind(value):
            return value
        case _:
            return None
''')
    assert result["parameter_names"] == ["kind", "subject"]


def test_match_wildcard_return_terminates_normal_path():
    result = statement_slice('''def work(subject, correct, wrong):
    match subject:
        case _:
            return correct
    return wrong
''')
    assert result["parameter_names"] == ["correct"]
    assert result["analyzed_return_count"] == 1


def test_non_exhaustive_match_keeps_unmatched_path():
    result = statement_slice('''def work(subject, prior, selected):
    value = prior
    match subject:
        case 1:
            value = selected
    return value
''')
    assert result["parameter_names"] == ["prior", "selected"]


def test_forward_match_subject_reaches_pattern_guard_and_return():
    result = statement_slice('''def work(subject):
    match subject:
        case value if value:
            return value
''', criterion_parameter="subject", direction="forward")
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "pattern_binding", "condition_use", "return"]
    assert result["analysis_status"] == "partial"


def test_literal_unpacking_excludes_unrelated_component_input():
    result = statement_slice("def work(first, second):\n    left, right = first, second\n    return right\n")
    assert result["parameter_names"] == ["second"]
    assert next(node for node in result["nodes"] if node["kind"] == "assignment")["defines"] == ["right"]


def test_unpacking_swap_reads_all_components_before_writing():
    result = statement_slice('''def work(first, second):
    left = first
    right = second
    left, right = right, left
    return right
''')
    assert result["parameter_names"] == ["first"]


def test_repeated_unpacking_target_keeps_last_component_definition():
    result = statement_slice("def work(first, second):\n    value, value = first, second\n    return value\n")
    assert result["parameter_names"] == ["second"]


def test_nested_literal_unpacking_projects_component_recursively():
    result = statement_slice("def work(first, second, third):\n    left, (middle, right) = first, (second, third)\n    return right\n")
    assert result["parameter_names"] == ["third"]


def test_chained_unpacking_preserves_whole_value_and_component_dependencies():
    source = "def work(first, second):\n    whole = left, right = first, second\n    return right\n"
    result = statement_slice(source)
    assert result["parameter_names"] == ["second"]
    forward = statement_slice(source, criterion_parameter="first", direction="forward")
    definitions = {name for node in forward["nodes"] for name in node["defines"]}
    assert {"whole", "left"} <= definitions
    assert "right" not in definitions


def test_unknown_unpacking_shape_keeps_conservative_input_dependency():
    result = statement_slice("def work(values):\n    left, right = values\n    return right\n")
    assert result["parameter_names"] == ["values"]


def test_starred_rhs_components_do_not_assume_fixed_positions():
    result = statement_slice("def work(first, marker, second):\n    left, middle, right = (*first, marker, *second)\n    return left\n")
    assert result["parameter_names"] == ["first", "marker", "second"]


@pytest.mark.parametrize("returned,expected", [("head", ["first"]), ("rest", ["second", "third"]),
                                              ("tail", ["fourth"])])
def test_starred_target_projects_only_captured_literal_components(returned, expected):
    result = statement_slice(f'''def work(first, second, third, fourth):
    head, *rest, tail = first, second, third, fourth
    return {returned}
''')
    assert result["parameter_names"] == expected


def test_empty_starred_capture_has_no_parameter_input():
    result = statement_slice("def work(first, second):\n    head, *rest, tail = first, second\n    return rest\n")
    assert result["parameter_names"] == []
    assert result["analysis_status"] == "supported_subset"


def test_starred_capture_preserves_repeated_target_write_order():
    result = statement_slice("def work(first, second, third):\n    value, *rest, value = first, second, third\n    return value\n")
    assert result["parameter_names"] == ["third"]


def test_nested_starred_capture_projects_literal_shape():
    result = statement_slice("def work(first, second, third):\n    head, (*rest, tail) = first, (second, third)\n    return rest\n")
    assert result["parameter_names"] == ["second"]


def test_forward_starred_capture_does_not_pull_in_head_or_tail_binding():
    result = statement_slice('''def work(first, second, third):
    head, *rest, tail = first, second, third
    return rest
''', criterion_parameter="second", direction="forward")
    assert {name for node in result["nodes"] if node["kind"] == "assignment" for name in node["defines"]} == {"rest"}


def test_if_assignment_expression_binds_on_both_truth_paths():
    result = statement_slice('''def work(source, value):
    if (value := source):
        pass
    return value
''')
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"
    assert any(node["kind"] == "assignment_expression" for node in result["nodes"])


def test_return_assignment_expression_traces_evaluated_value():
    result = statement_slice("def work(source):\n    return (captured := source)\n")
    assert result["parameter_names"] == ["source"]
    assert [node["kind"] for node in result["nodes"]] == ["parameter", "assignment_expression", "return"]
    assert result["analysis_status"] == "supported_subset"


@pytest.mark.parametrize("assignment", ["copied = (outer := (inner := source))",
                                        "copied: object = (outer := (inner := source))"])
def test_assignment_expression_rhs_evaluates_nested_captures_before_outer_write(assignment):
    result = statement_slice(f"def work(source):\n    {assignment}\n    return copied, outer, inner\n")
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"
    assert sum(node["kind"] == "assignment_expression" for node in result["nodes"]) == 2


def test_while_capture_without_backedge_converges_and_binds_false_test_path():
    result = statement_slice('''def work(source, captured):
    while (captured := source):
        return captured
    return captured
''')
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"
    assert result["work_steps"] < 100


def test_while_assignment_expression_sees_loop_carried_source():
    result = statement_slice('''def work(source, replacement, value):
    while (value := source):
        source = replacement
        continue
    return value
''')
    assert result["parameter_names"] == ["replacement", "source"]
    assert result["analysis_status"] == "supported_subset"


def test_for_iterable_assignment_expression_binds_even_for_zero_iterations():
    result = statement_slice('''def work(source, captured):
    for element in (captured := source):
        pass
    return captured
''')
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"


def test_capture_embedded_in_unmodeled_comprehension_stays_partial():
    result = statement_slice('''def work(flag, source, value):
    if [(value := source) for item in flag]:
        pass
    return value
''')
    assert result["analysis_status"] == "partial"
    assert "assignment_expression_flow" in result["unsupported"]


@pytest.mark.parametrize("operator", ["and", "or"])
def test_short_circuit_capture_preserves_skipped_binding(operator):
    result = statement_slice(f'''def work(flag, source, value):
    if flag {operator} (value := source):
        pass
    return value
''')
    assert result["parameter_names"] == ["source", "value"]
    assert result["analysis_status"] == "supported_subset"


def test_first_boolean_operand_capture_is_unconditional():
    result = statement_slice('''def work(flag, source, value):
    if (value := source) and flag:
        pass
    return value
''')
    assert result["parameter_names"] == ["source"]


def test_later_boolean_operand_reads_only_preceding_execution_state():
    result = statement_slice('''def work(flag, source, value, later):
    if flag and (value := source) and (later := value):
        pass
    return later
''')
    assert result["parameter_names"] == ["later", "source"]


def test_boolean_rhs_value_reads_include_possible_returned_operands():
    result = statement_slice("def work(flag, source):\n    copied = flag and (value := source)\n    return copied\n")
    assert result["parameter_names"] == ["flag", "source"]
    assert result["analysis_status"] == "supported_subset"


def test_conditional_expression_overwrites_binding_on_both_branches():
    result = statement_slice('''def work(flag, first, second, value):
    copied = (value := first) if flag else (value := second)
    return value
''')
    assert result["parameter_names"] == ["first", "second"]
    assert result["analysis_status"] == "supported_subset"


def test_conditional_expression_keeps_binding_on_skipped_capture_branch():
    result = statement_slice('''def work(flag, source, value):
    copied = (value := source) if flag else 0
    return value
''')
    assert result["parameter_names"] == ["source", "value"]


def test_conditional_test_capture_is_visible_in_both_branches_and_after_expression():
    result = statement_slice('''def work(source, flag, first, second):
    copied = first if (flag := source) else second
    return flag
''')
    assert result["parameter_names"] == ["source"]


@pytest.mark.parametrize("expression,expected", [
    ("value + (value := source)", ["source", "value"]),
    ("(value := source) + value", ["source"]),
])
def test_binary_capture_reads_follow_operand_order(expression, expected):
    result = statement_slice(f"def work(source, value):\n    copied = {expression}\n    return copied\n")
    assert result["parameter_names"] == expected
    assert result["analysis_status"] == "supported_subset"


def test_unary_capture_updates_following_reads():
    result = statement_slice("def work(source):\n    copied = -(captured := source)\n    return captured\n")
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"


def test_attribute_receiver_capture_updates_following_reads():
    result = statement_slice("def work(source):\n    copied = (receiver := source).field\n    return receiver\n")
    assert result["parameter_names"] == ["source"]


def test_subscript_captures_follow_receiver_then_index_order():
    result = statement_slice('''def work(source, position, items, index):
    copied = (items := source)[(index := position)]
    return items, index
''')
    assert result["parameter_names"] == ["position", "source"]
    assert result["analysis_status"] == "supported_subset"


def test_slice_capture_bounds_evaluate_left_to_right():
    result = statement_slice('''def work(items, first, second):
    copied = items[(index := first):(index := second)]
    return index
''')
    assert result["parameter_names"] == ["second"]


def test_call_starred_arguments_evaluate_before_keywords_despite_source_order():
    result = statement_slice('''def work(first, second, callback):
    copied = callback(keyword=(value := second), *(value := first))
    return value
''')
    assert result["parameter_names"] == ["second"]
    assert result["analysis_status"] == "supported_subset"


def test_call_callee_capture_precedes_argument_reads():
    result = statement_slice("def work(source, callback):\n    copied = (callback := source)(callback)\n    return copied\n")
    assert result["parameter_names"] == ["source"]


def test_call_argument_reads_before_later_keyword_capture_keep_old_definition():
    result = statement_slice('''def work(source, value, callback):
    copied = callback(value, keyword=(value := source))
    return copied
''')
    assert result["parameter_names"] == ["callback", "source", "value"]


def test_capture_in_expression_statement_updates_following_state_but_keeps_effects_partial():
    result = statement_slice("def work(source, callback):\n    callback(value := source)\n    return value\n")
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "partial"
    assert "expression_effects" in result["unsupported"]
    assert "assignment_expression_flow" not in result["unsupported"]


def test_chained_comparison_capture_preserves_skips_and_operand_order():
    result = statement_slice('''def work(first, second, value, later):
    if (value := first) < (value := second) < (later := value):
        pass
    return value, later
''')
    assert result["parameter_names"] == ["later", "second"]
    assert result["analysis_status"] == "supported_subset"


def test_first_comparator_capture_is_not_optional():
    result = statement_slice("def work(flag, source, value):\n    if flag < (value := source):\n        pass\n    return value\n")
    assert result["parameter_names"] == ["source"]


def test_augmented_assignment_loads_old_target_before_rhs_capture():
    result = statement_slice("def work(source, value):\n    value += (value := source)\n    return value\n")
    assert result["parameter_names"] == ["source", "value"]
    assert result["analysis_status"] == "supported_subset"


@pytest.mark.parametrize("container", [
    "[(saved := first), (saved := second)]",
    "((saved := first), (saved := second))",
    "{(saved := first), (saved := second)}",
    "{'a': (saved := first), 'b': (saved := second)}",
    "{(saved := first): (saved := second)}",
    "{**(saved := first), 'b': (saved := second)}",
])
def test_literal_container_captures_evaluate_in_order(container):
    result = statement_slice(f"def work(first, second):\n    data = {container}\n    return saved\n")
    assert result["parameter_names"] == ["second"]
    assert result["analysis_status"] == "supported_subset"


def test_dictionary_value_reads_capture_from_its_key():
    result = statement_slice("def work(source, saved):\n    data = {(saved := source): saved}\n    return data\n")
    assert result["parameter_names"] == ["source"]


def test_unpacking_component_reads_capture_from_earlier_rhs_component():
    result = statement_slice("def work(source, saved):\n    left, right = (saved := source), saved\n    return right\n")
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"


def test_unpacking_preserves_earlier_component_read_before_later_capture():
    result = statement_slice("def work(source, saved):\n    left, right = saved, (saved := source)\n    return left\n")
    assert result["parameter_names"] == ["saved"]


def test_unpacking_targets_write_after_all_rhs_captures():
    result = statement_slice("def work(first, second):\n    saved, right = (saved := first), (saved := second)\n    return saved\n")
    assert result["parameter_names"] == ["first"]


@pytest.mark.parametrize("returned,expected", [("rest", ["first", "second"]), ("tail", ["second"])])
def test_starred_unpacking_preserves_per_component_capture_snapshots(returned, expected):
    result = statement_slice(f'''def work(first, second):
    head, *rest, tail = (saved := first), saved, (saved := second), saved
    return {returned}
''')
    assert result["parameter_names"] == expected


def test_nested_unpacking_preserves_component_evaluation_reads():
    result = statement_slice('''def work(first, second):
    head, (middle, tail) = (saved := first), (saved, (saved := second))
    return middle
''')
    assert result["parameter_names"] == ["first"]


def test_unused_unpacking_component_still_performs_its_capture():
    result = statement_slice("def work(first, second):\n    left, right = (saved := first), (saved := second)\n    return saved\n")
    assert result["parameter_names"] == ["second"]


def test_container_capture_in_call_argument_updates_following_state():
    result = statement_slice("def work(source, saved, callback):\n    copied = callback(((saved := source), saved))\n    return saved\n")
    assert result["parameter_names"] == ["source"]
    assert result["analysis_status"] == "supported_subset"


def test_extended_subscript_capture_order_uses_tuple_index_sequence():
    result = statement_slice("def work(items, first, second):\n    copied = items[(index := first), (index := second)]\n    return index\n")
    assert result["parameter_names"] == ["second"]


def test_annotated_container_assignment_uses_ordered_capture_state():
    result = statement_slice("def work(source, saved):\n    data: tuple = ((saved := source), saved)\n    return data\n")
    assert result["parameter_names"] == ["source"]


def test_capture_in_return_is_visible_to_finally_consumers():
    result = statement_slice('''def work(source):
    try:
        return (captured := source)
    finally:
        consume(captured)
''', criterion_parameter="source", direction="forward")
    assert any(node["kind"] == "expression_use" and node["source_text"] == "consume(captured)"
               for node in result["nodes"])
    assert result["analysis_status"] == "partial"
