# Community 592

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extractor | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::benchmarks/native_extractors.py::measure` (1 edge(s))
- `file::src/graphician/extraction/documents/concept_registry.py::extract_concept` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_file` (1 edge(s))
- `file::tests/test_extractor_contracts.py::test_language_parser_contracts` (1 edge(s))
- `file::tests/test_extractor_contracts.py::test_manifest_extractors_handle_missing_and_invalid_files` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_assignments_preserve_public_identity_source_and_call_edges` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_member_owners_prevent_same_name_collisions` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_dynamic_assignment_targets_do_not_invent_static_symbols` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_nested_functions_own_their_calls_without_parent_leakage` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_same_line_callbacks_have_distinct_scopes` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_sibling_function_and_class_scopes_do_not_merge` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_nested_function_inside_control_flow_keeps_lexical_owner` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_only_immediately_invoked_callbacks_get_direct_call_edges` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_default_parameter_calls_belong_to_their_function` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_anonymous_class_methods_do_not_leak_into_outer_function` (1 edge(s))
