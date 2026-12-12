# Community 53

## Overview

- **Size**: 18 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_common_prefix_stops_at_first_divergence | function | tests/test_receiver_resolution_regressions.py | 139-140 |
| _infer_type_from_receiver_expression | function | src/graphician/extraction/call_resolution.py | 408-411 |
| escape | function | - | - |
| test_common_prefix_len_exact | method | tests/test_call_resolution.py | 99-100 |
| _infer_type_from_let_bindings | function | src/graphician/extraction/call_resolution.py | 284-301 |
| TestHelpers | class | tests/test_call_resolution.py | 98-122 |
| clap | class | <rust-stdlib:clap> | 0-0 |
| match | function | - | - |
| _build_let_binding_map | function | src/graphician/extraction/call_resolution.py | 304-317 |
| common_prefix_len | function | src/graphician/extraction/call_resolution.py | 165-172 |
| _infer_type_from_annotations | function | src/graphician/extraction/call_resolution.py | 341-356 |
| _leading_type_name | function | src/graphician/extraction/call_resolution.py | 320-338 |
| test_common_prefix_len_none | method | tests/test_call_resolution.py | 105-107 |
| test_python_classmethod_constructor_infers_receiver_type | method | tests/test_call_resolution.py | 119-122 |
| _infer_impl_type_from_source | function | src/graphician/extraction/call_resolution.py | 359-400 |
| _receiver_type_for_edge | function | src/graphician/extraction/call_resolution.py | 483-535 |
| test_common_prefix_len_partial | method | tests/test_call_resolution.py | 102-103 |

## Execution Flows

- **flow::file::tests/test_call_resolution.py::TestHelpers::test_python_classmethod_constructor_infers_receiver_type** (criticality: 0.55, depth: 2)

## Dependencies

### Outgoing

- `call::finditer` (8 edge(s))
- `call::get` (6 edge(s))
- `call::lstrip` (4 edge(s))
- `call::split` (2 edge(s))
- `call::end` (2 edge(s))
- `call::start` (2 edge(s))
- `call::rsplit` (2 edge(s))
- `call::setdefault` (1 edge(s))
- `call::isalnum` (1 edge(s))
- `stub::import::re::compile` (1 edge(s))
- `call::isupper` (1 edge(s))
- `call::isspace` (1 edge(s))
- `call::removeprefix` (1 edge(s))
- `call::count` (1 edge(s))
- `call::find` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/documents/markdown.py::_extract_markdown_fallback` (2 edge(s))
- `file::evaluate/experiment_explicit_file_paths.py::experiment` (1 edge(s))
- `file::graphician-native/src/persistence.rs::sqlite_runtime_identity` (1 edge(s))
- `file::src/graphician/analysis/changes/detection.py::_parse_diff` (1 edge(s))
- `file::src/graphician/analysis/motifs/dsl.py::NamePattern::matches` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::_rust_pyo3_modules` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_native` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_python` (1 edge(s))
