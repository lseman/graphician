# Community 354

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_generic_event_entry | function | src/graphician/analysis/flows/entry_points.py | 135-146 |
| test_framework_entry_detectors_cover_language_families | function | tests/test_analysis_flows_contracts.py | 44-46 |
| _is_framework_entry | function | src/graphician/analysis/flows/entry_points.py | 158-165 |
| _is_python_framework_entry | function | src/graphician/analysis/flows/entry_points.py | 8-51 |
| test_entry_detectors_reject_unmarked_helpers_and_malformed_metadata | function | tests/test_analysis_flows_contracts.py | 49-53 |
| graphician.analysis.flows.detection | module | . | 1-1 |
| _is_java_framework_entry | function | src/graphician/analysis/flows/entry_points.py | 100-132 |

## Execution Flows

- **flow::file::tests/test_analysis_flows_contracts.py::test_entry_detectors_reject_unmarked_helpers_and_malformed_metadata** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_analysis_flows_contracts.py::test_framework_entry_detectors_cover_language_families** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `call::startswith` (2 edge(s))
- `stub::python::list` (1 edge(s))
- `call::detector` (1 edge(s))
- `file::src/graphician/analysis/flows/entry_points.py::_is_js_ts_framework_entry` (1 edge(s))
- `file::src/graphician/analysis/flows/entry_points.py::_check_decorators` (1 edge(s))
- `file::tests/test_analysis_flows_contracts.py::_node` (1 edge(s))
- `call::lower` (1 edge(s))
- `call::join` (1 edge(s))
- `call::get` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/flows/detection.py::_detect_entry_points` (1 edge(s))
