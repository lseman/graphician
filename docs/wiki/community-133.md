# Community 133

## Overview

- **Size**: 21 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _write_report | function | src/graphician/interfaces/cli/response/__init__.py | 855-860 |
| cycles_json | function | src/graphician/interfaces/cli/response/analysis.py | 64-99 |
| diagnostics_json | function | src/graphician/interfaces/cli/response/analysis.py | 291-368 |
| graphician.interfaces.cli.response.analysis | module | . | 1-1 |
| test_articulation_json_empty_graph | method | tests/test_response_contracts.py | 236-241 |
| test_bridge_nodes_empty_graph | method | tests/test_response_contracts.py | 214-219 |
| surprises_json | function | src/graphician/interfaces/cli/response/analysis.py | 221-253 |
| test_core_json_empty_graph | method | tests/test_response_contracts.py | 229-234 |
| test_surprises_json_empty_graph | method | tests/test_response_contracts.py | 243-248 |
| test_gaps_json_empty_graph | method | tests/test_response_contracts.py | 206-212 |
| bridge_nodes_json | function | src/graphician/interfaces/cli/response/analysis.py | 13-61 |
| large_functions_json | function | src/graphician/interfaces/cli/response/analysis.py | 256-288 |
| core_json | function | src/graphician/interfaces/cli/response/analysis.py | 102-132 |
| TestAnalysisResponseHelpers | class | tests/test_response_contracts.py | 195-255 |
| generate_report_markdown | function | src/graphician/interfaces/cli/response/reports.py | 15-162 |
| test_cycles_json_empty_graph | method | tests/test_response_contracts.py | 221-227 |
| test_diagnostics_json_raises_on_missing_db | method | tests/test_response_contracts.py | 198-204 |
| articulation_json | function | src/graphician/interfaces/cli/response/analysis.py | 135-164 |
| gaps_json | function | src/graphician/interfaces/cli/response/analysis.py | 167-218 |
| test_large_functions_json_empty_graph | method | tests/test_response_contracts.py | 250-255 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_write_report** (criticality: 0.85, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_articulation_json_empty_graph** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_bridge_nodes_empty_graph** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_core_json_empty_graph** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_cycles_json_empty_graph** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_diagnostics_json_raises_on_missing_db** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_surprises_json_empty_graph** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_gaps_json_empty_graph** (criticality: 0.55, depth: 2)
- **flow::file::tests/test_response_contracts.py::TestAnalysisResponseHelpers::test_large_functions_json_empty_graph** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `call::get` (18 edge(s))
- `call::append` (12 edge(s))
- `stub::python::list` (7 edge(s))
- `file::src/graphician/core/graph.py::Graph` (7 edge(s))
- `call::items` (5 edge(s))
- `call::node` (4 edge(s))
- `call::edges` (3 edge(s))
- `call::sort` (3 edge(s))
- `call::nodes` (3 edge(s))
- `call::add` (3 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::close` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (2 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::load_graph` (2 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/architecture.py::architecture_overview_json` (3 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_report` (1 edge(s))
- `file::tests/test_response_reliability.py::test_gaps_reports_only_actual_disconnected_nodes` (1 edge(s))
