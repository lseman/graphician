# Community 29

## Overview

- **Size**: 55 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestTier4Receiver | class | tests/test_call_resolution.py | 205-253 |
| test_explicit_placeholder_target_can_inspect_potential_callers | function | tests/test_context_placeholder_boundaries.py | 28-30 |
| graphician.persistence | module | . | 1-1 |
| graphician.evaluation_retrieval | module | . | 1-1 |
| language | function | tests/test_file_source_ranges.py | 13-14 |
| importlib | module | . | 1-1 |
| graphician.interfaces.cli.response | module | . | 1-1 |
| itertools | module | . | 1-1 |
| pytest | module | . | 1-1 |
| graphician.extraction | module | . | 1-1 |
| mark.parametrize | function | - | - |

*... and 5 more members.*

## Execution Flows

- **flow::file::tests/test_context_placeholder_boundaries.py::test_explicit_placeholder_target_can_inspect_potential_callers** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `file::src/graphician/interfaces/cli/response/__init__.py::_minimal_context` (1 edge(s))
- `file::tests/test_context_placeholder_boundaries.py::make_graph` (1 edge(s))

### Incoming

- `file::tests/test_analysis_flows_contracts.py` (1 edge(s))
- `file::tests/test_architecture_compiler_regressions.py` (1 edge(s))
- `file::tests/test_call_accuracy_evaluation.py` (1 edge(s))
- `file::tests/test_call_resolution.py::TestSuppression` (1 edge(s))
- `file::tests/test_cli_json_golden.py` (1 edge(s))
- `file::tests/test_community_splitting_regressions.py` (1 edge(s))
- `file::tests/test_context_placeholder_boundaries.py` (1 edge(s))
- `file::tests/test_context_source_budget.py` (1 edge(s))
- `file::tests/test_context_traversal_filters.py` (1 edge(s))
- `file::tests/test_cpp_anonymous_namespaces.py` (1 edge(s))
- `file::tests/test_cpp_call_targets.py` (1 edge(s))
- `file::tests/test_cpp_class_wrappers.py` (1 edge(s))
- `file::tests/test_cpp_deferred_calls.py` (1 edge(s))
- `file::tests/test_cpp_definition_source.py` (1 edge(s))
- `file::tests/test_cpp_function_declarators.py` (1 edge(s))
