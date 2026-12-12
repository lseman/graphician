# Community 342

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _graph_summary_json | function | src/graphician/interfaces/cli/response/__init__.py | 259-269 |
| ....analysis.utilities | module | . | 1-1 |
| _apply_guardrails | function | src/graphician/interfaces/cli/response/__init__.py | 211-256 |
| graph_summary | function | src/graphician/analysis/utilities.py | 18-56 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (6 edge(s))
- `call::items` (2 edge(s))
- `stub::python::list` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::_tool_response` (1 edge(s))
- `file::tests/test_search_context_regressions.py::test_context_limits_edges_tokens_and_endpoints` (1 edge(s))
- `file::src/graphician/analysis/search/utils.py::_graph_summary` (1 edge(s))
