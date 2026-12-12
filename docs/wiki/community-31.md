# Community 31

## Overview

- **Size**: 116 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_chained_comparison_capture_preserves_skips_and_operand_order | function | tests/test_python_statement_slice.py | 937-944 |
| test_unpacking_component_reads_capture_from_earlier_rhs_component | function | tests/test_python_statement_slice.py | 977-980 |
| test_invalid_slice_direction_is_explicit | function | tests/test_python_statement_slice.py | 241-243 |
| test_forward_assertion_use_preserves_following_value_definition | function | tests/test_python_statement_slice.py | 477-484 |
| test_line_with_multiple_statement_sites_keeps_all_roots | function | tests/test_python_statement_slice.py | 202-205 |
| test_parameter_forward_slice_includes_expression_consumer_before_overwrite | function | tests/test_python_statement_slice.py | 251-264 |
| test_conditional_deletion_preserves_definition_from_other_branch | function | tests/test_python_statement_slice.py | 151-154 |
| test_finally_return_overrides_pending_return_roots | function | tests/test_python_statement_slice.py | 542-550 |
| test_forward_starred_capture_does_not_pull_in_head_or_tail_binding | function | tests/test_python_statement_slice.py | 732-737 |
| test_nonlocal_target_is_reported_even_with_local_bindings | function | tests/test_python_statement_slice.py | 93-96 |
| test_import_global_binding_stays_explicitly_partial | function | tests/test_python_statement_slice.py | 130-134 |
| test_bare_raise_is_an_explicit_partial_site_without_invented_value_inputs | function | tests/test_python_statement_slice.py | 463-467 |
| test_later_boolean_operand_reads_only_preceding_execution_state | function | tests/test_python_statement_slice.py | 829-835 |
| test_chained_unpacking_preserves_whole_value_and_component_dependencies | function | tests/test_python_statement_slice.py | 686-693 |
| test_extended_subscript_capture_order_uses_tuple_index_sequence | function | tests/test_python_statement_slice.py | 1021-1023 |
| test_unary_capture_updates_following_reads | function | tests/test_python_statement_slice.py | 879-882 |
| test_forward_match_subject_reaches_pattern_guard_and_return | function | tests/test_python_statement_slice.py | 650-657 |
| test_column_criterion_requires_line_and_exact_modeled_start | function | tests/test_python_statement_slice.py | 434-439 |
| test_call_starred_arguments_evaluate_before_keywords_despite_source_order | function | tests/test_python_statement_slice.py | 907-913 |
| test_mixed_delete_kills_local_without_killing_attribute_receiver | function | tests/test_python_statement_slice.py | 168-171 |
| test_invalid_parameter_criterion_is_explicit | function | tests/test_python_statement_slice.py | 282-284 |
| test_parameter_criterion_resolves_all_parameter_forms | function | tests/test_python_statement_slice.py | 274-278 |
| test_while_continue_reevaluates_predicate_with_new_definition | function | tests/test_python_statement_slice.py | 332-340 |
| test_finally_raise_overrides_pending_return_without_inventing_return_root | function | tests/test_python_statement_slice.py | 553-561 |
| test_column_criterion_selects_same_line_definition_in_original_snippet | function | tests/test_python_statement_slice.py | 411-425 |
| test_expression_line_backward_slice_reports_arguments_and_receiver | function | tests/test_python_statement_slice.py | 267-270 |
| test_unknown_unpacking_shape_keeps_conservative_input_dependency | function | tests/test_python_statement_slice.py | 696-698 |
| test_continue_carries_definitions_but_skips_unreachable_body_statements | function | tests/test_python_statement_slice.py | 30-43 |
| test_class_pattern_reads_constructor_and_binds_attributes | function | tests/test_python_statement_slice.py | 617-625 |
| test_unpacking_deletion_kills_all_lexical_targets | function | tests/test_python_statement_slice.py | 174-176 |
| test_frozen_definition_site_semantics | function | tests/test_python_statement_slice.py | 19-27 |
| test_match_capture_replaces_old_binding_even_when_guard_fails | function | tests/test_python_statement_slice.py | 587-596 |
| test_handler_sees_intermediate_body_definitions_before_throwing | function | tests/test_python_statement_slice.py | 500-511 |
| test_assignment_expression_rhs_evaluates_nested_captures_before_outer_write | function | tests/test_python_statement_slice.py | 760-764 |
| test_nested_unpacking_preserves_component_evaluation_reads | function | tests/test_python_statement_slice.py | 1002-1007 |
| test_with_return_terminates_normal_path | function | tests/test_python_statement_slice.py | 381-389 |
| test_container_capture_in_call_argument_updates_following_state | function | tests/test_python_statement_slice.py | 1015-1018 |
| test_for_iterable_assignment_expression_binds_even_for_zero_iterations | function | tests/test_python_statement_slice.py | 789-796 |
| test_non_exhaustive_match_keeps_unmatched_path | function | tests/test_python_statement_slice.py | 639-647 |
| test_repeated_unpacking_target_keeps_last_component_definition | function | tests/test_python_statement_slice.py | 676-678 |
| test_capture_in_expression_statement_updates_following_state_but_keeps_effects_partial | function | tests/test_python_statement_slice.py | 929-934 |
| test_invalid_syntax_is_not_returned_as_a_successful_partial_slice | function | tests/test_python_statement_slice.py | 81-83 |
| test_dotted_import_does_not_bind_leaf_name | function | tests/test_python_statement_slice.py | 124-127 |
| test_unsupported_exception_flow_is_marked_partial | function | tests/test_python_statement_slice.py | 68-78 |
| test_raise_line_traces_exception_and_explicit_cause_inputs | function | tests/test_python_statement_slice.py | 442-450 |
| test_if_assignment_expression_binds_on_both_truth_paths | function | tests/test_python_statement_slice.py | 740-748 |
| test_while_predicate_reads_loop_carried_definitions | function | tests/test_python_statement_slice.py | 306-317 |
| test_call_callee_capture_precedes_argument_reads | function | tests/test_python_statement_slice.py | 916-918 |
| test_capture_embedded_in_unmodeled_comprehension_stays_partial | function | tests/test_python_statement_slice.py | 799-806 |
| test_conditional_finally_return_keeps_possible_pending_return | function | tests/test_python_statement_slice.py | 576-584 |

*... and 66 more members.*

## Execution Flows

- **flow::file::tests/test_python_statement_slice.py::test_analysis_budget_exhaustion_is_explicit** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_python_statement_slice.py::test_annotated_container_assignment_uses_ordered_capture_state** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_assertion_line_traces_test_and_conditional_message_inputs** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_assignment_expression_rhs_evaluates_nested_captures_before_outer_write** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_async_with_unpacking_bindings_remain_explicitly_partial** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_attribute_receiver_capture_updates_following_reads** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_augmented_assignment_loads_old_target_before_rhs_capture** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_bare_raise_is_an_explicit_partial_site_without_invented_value_inputs** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_binary_capture_reads_follow_operand_order** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_python_statement_slice.py::test_boolean_rhs_value_reads_include_possible_returned_operands** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `stub::import::pytest::raises` (9 edge(s))
- `call::encode` (6 edge(s))
- `stub::python::list` (4 edge(s))
- `call::add` (4 edge(s))
- `call::extend` (3 edge(s))
- `call::append` (2 edge(s))
- `call::pop` (2 edge(s))
- `call::decode` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `call::hexdigest` (1 edge(s))
- `stub::import::hashlib::sha256` (1 edge(s))
- `call::tick` (1 edge(s))
- `call::block` (1 edge(s))
- `call::site` (1 edge(s))
- `call::split` (1 edge(s))

### Incoming

- `file::evaluate/check_statement_slice_paths.py::check` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/statement_slice.py::handle_statement_slice` (1 edge(s))
- `file::evaluate/audit_statement_slice_coverage.py::main` (1 edge(s))
- `file::evaluate/benchmark_statement_slices.py::benchmark` (1 edge(s))
