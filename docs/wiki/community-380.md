# Community 380

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_graph_coverage_rejects_negative_example_limit | function | tests/test_coverage.py | 73-75 |
| test_graph_coverage_compares_file_nodes_with_build_manifest | function | tests/test_coverage.py | 78-98 |
| test_graph_coverage_reports_rates_and_breakdowns | function | tests/test_coverage.py | 35-61 |
| test_graph_coverage_empty_graph_is_well_defined | function | tests/test_coverage.py | 64-70 |
| graph_coverage | function | src/graphician/analysis/coverage.py | 45-204 |
| _rate | function | src/graphician/analysis/coverage.py | 27-28 |

## Execution Flows

- **flow::file::tests/test_coverage.py::test_graph_coverage_compares_file_nodes_with_build_manifest** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_coverage.py::test_graph_coverage_empty_graph_is_well_defined** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_coverage.py::test_graph_coverage_rejects_negative_example_limit** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_coverage.py::test_graph_coverage_reports_rates_and_breakdowns** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph` (3 edge(s))
- `call::items` (3 edge(s))
- `call::startswith` (3 edge(s))
- `call::add` (3 edge(s))
- `call::removeprefix` (2 edge(s))
- `call::replace` (2 edge(s))
- `stub::import::pytest::raises` (1 edge(s))
- `call::with_source` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))
- `file::tests/test_coverage.py::_coverage_graph` (1 edge(s))
- `call::append` (1 edge(s))
- `call::setdefault` (1 edge(s))
- `call::endswith` (1 edge(s))
- `file::src/graphician/analysis/utilities.py::call_resolution_stats` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::cmd_coverage` (1 edge(s))
- `file::tests/test_language_coverage.py::test_supported_language_baseline_has_complete_definition_and_call_coverage` (1 edge(s))
