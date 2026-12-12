# Community 188

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| traverse_json | function | src/graphician/interfaces/cli/response/reviews.py | 83-169 |
| detect_changes_json | function | src/graphician/interfaces/cli/response/temporal.py | 162-205 |
| handle_blast_radius | function | src/graphician/interfaces/cli/response/flows.py | 86-124 |
| risk_json | function | src/graphician/interfaces/cli/response/temporal.py | 208-233 |
| review_context_json | function | src/graphician/interfaces/cli/response/reviews.py | 15-80 |
| test_flow_and_target_test_coverage_responses | function | tests/test_response_operations_contracts.py | 70-79 |
| file_snippet | function | src/graphician/interfaces/cli/response/reviews.py | 307-325 |
| handle_test_coverage | function | src/graphician/interfaces/cli/response/flows.py | 127-203 |
| .temporal | module | . | 1-1 |
| handle_affected_flows | function | src/graphician/interfaces/cli/response/flows.py | 54-83 |
| handle_flows | function | src/graphician/interfaces/cli/response/flows.py | 18-51 |
| _ids_match | function | src/graphician/interfaces/cli/response/reviews.py | 355-359 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/flows.py::handle_flows** (criticality: 0.90, depth: 5)
- **flow::file::src/graphician/interfaces/cli/response/flows.py::handle_test_coverage** (criticality: 0.90, depth: 3)
- **flow::file::src/graphician/interfaces/cli/response/reviews.py::traverse_json** (criticality: 0.85, depth: 3)
- **flow::file::src/graphician/interfaces/cli/response/reviews.py::review_context_json** (criticality: 0.65, depth: 1)
- **flow::file::tests/test_response_operations_contracts.py::test_flow_and_target_test_coverage_responses** (criticality: 0.65, depth: 6)
- **flow::file::src/graphician/interfaces/cli/response/flows.py::handle_affected_flows** (criticality: 0.60, depth: 1)
- **flow::file::src/graphician/interfaces/cli/response/flows.py::handle_blast_radius** (criticality: 0.60, depth: 1)

## Dependencies

### Outgoing

- `call::get` (12 edge(s))
- `call::append` (9 edge(s))
- `stub::python::list` (6 edge(s))
- `call::add` (2 edge(s))
- `call::out_neighbors` (2 edge(s))
- `call::nodes` (2 edge(s))
- `call::node` (2 edge(s))
- `call::extend` (1 edge(s))
- `call::in_neighbors` (1 edge(s))
- `call::popleft` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/reviews.py::_resolve` (1 edge(s))
- `stub::import::collections::deque` (1 edge(s))
- `file::tests/test_response_operations_contracts.py::_graph` (1 edge(s))
- `call::join` (1 edge(s))
- `call::rstrip` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/reviews.py::counterfactual_json` (1 edge(s))
