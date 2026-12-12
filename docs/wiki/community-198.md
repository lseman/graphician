# Community 198

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_body_fragment_does_not_borrow_parameters_from_nested_definition | function | tests/test_python_data_flow.py | 183-184 |
| _extract_ts_params | function | src/graphician/extraction/data_flow.py | 1695-1720 |
| test_keyword_only_separators_and_receiver_names_are_not_discarded | function | tests/test_python_data_flow.py | 178-180 |
| extract_params | function | src/graphician/extraction/data_flow.py | 1595-1637 |
| test_multiline_decorated_signature_uses_formal_names_not_default_expressions | function | tests/test_python_data_flow.py | 159-175 |

## Execution Flows

- **flow::file::tests/test_python_data_flow.py::test_body_fragment_does_not_borrow_parameters_from_nested_definition** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_python_data_flow.py::test_keyword_only_separators_and_receiver_names_are_not_discarded** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_python_data_flow.py::test_multiline_decorated_signature_uses_formal_names_not_default_expressions** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::strip` (5 edge(s))
- `call::split` (3 edge(s))
- `call::startswith` (2 edge(s))
- `call::append` (1 edge(s))
- `call::rstrip` (1 edge(s))
- `call::removeprefix` (1 edge(s))
- `call::find` (1 edge(s))
- `call::extend` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_extract_go_params` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_extract_python_params` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_extract_rust_params` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_detect_dialect` (1 edge(s))
- `file::tests/test_python_data_flow.py::extract` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/control_flow.py::analyze_function_flow` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_data_flow` (1 edge(s))
