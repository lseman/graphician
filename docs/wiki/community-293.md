# Community 293

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| architecture_overview_json | function | src/graphician/interfaces/cli/response/architecture.py | 15-73 |
| _cross_community_coupling | function | src/graphician/interfaces/cli/response/architecture.py | 172-186 |
| _limit_for_detail | function | src/graphician/interfaces/cli/response/architecture.py | 267-273 |
| _community_summaries | function | src/graphician/interfaces/cli/response/architecture.py | 132-169 |
| _ids_match | function | src/graphician/interfaces/cli/response/architecture.py | 276-280 |
| _bridge_rows | function | src/graphician/interfaces/cli/response/architecture.py | 189-230 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (9 edge(s))
- `call::items` (6 edge(s))
- `call::append` (3 edge(s))
- `stub::python::list` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (2 edge(s))
- `call::sort` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (2 edge(s))
- `call::setdefault` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/architecture.py::_architecture_warnings` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::articulation_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::core_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/analysis.py::cycles_json` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/reports.py::generate_report_markdown` (1 edge(s))
- `file::src/graphician/interfaces/transport/http.py::GraphicianHTTPHandler::_serve_graph` (1 edge(s))
- `file::tests/test_architecture_compiler_regressions.py::test_architecture_uses_graph_communities_and_excludes_noise` (1 edge(s))
