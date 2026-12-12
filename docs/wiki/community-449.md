# Community 449

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| trace_flows | function | src/graphician/extraction/flows/index.py | 61-124 |
| Flow | class | src/graphician/extraction/flows/index.py | 28-39 |
| flow_index | function | src/graphician/extraction/flows/index.py | 145-151 |
| _op_affected_flows | method | src/graphician/interfaces/transport/mcp.py | 566-581 |
| criticality | method | src/graphician/extraction/flows/index.py | 37-39 |
| _stored_flows | function | src/graphician/extraction/flows/index.py | 127-141 |
| _is_test_node | function | src/graphician/extraction/flows/trace.py | 11-18 |
| _compute_criticality | function | src/graphician/extraction/flows/trace.py | 69-89 |
| _flow_participation | function | src/graphician/analysis/changes/risk.py | 50-53 |
| _op_flows | method | src/graphician/interfaces/transport/mcp.py | 554-564 |
| in_degree_by_kind | method | src/graphician/core/graph.py | 305-319 |
| _find_affected_flows | function | src/graphician/analysis/changes/detection.py | 125-143 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (9 edge(s))
- `stub::python::list` (4 edge(s))
- `call::append` (3 edge(s))
- `call::startswith` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `call::through` (2 edge(s))
- `call::lower` (2 edge(s))
- `call::insert` (1 edge(s))
- `call::trace_flows` (1 edge(s))
- `file::src/graphician/extraction/flows/trace.py::trace_flow` (1 edge(s))
- `file::src/graphician/core/id.py::NodeId` (1 edge(s))
- `file::src/graphician/analysis/native.py::native_graph` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `file::src/graphician/extraction/flows/entry_points.py::detect_entry_points` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (2 edge(s))
- `file::src/graphician/extraction/flows/__init__.py::compute_flows` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_flows` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/flows.py::handle_flows` (1 edge(s))
- `file::src/graphician/interfaces/cli/wiki.py::_generate_community_page` (1 edge(s))
- `file::tests/test_on_demand_analysis.py::test_flows_are_traced_on_query_and_follow_graph_changes` (1 edge(s))
- `file::tests/test_on_demand_analysis.py::test_stored_flows_match_traced_flows` (1 edge(s))
- `file::src/graphician/extraction/flows/entry_points.py::detect_entry_points` (1 edge(s))
- `file::src/graphician/analysis/changes/risk.py::compute_risk` (1 edge(s))
- `file::src/graphician/analysis/changes/detection.py::detect_changes` (1 edge(s))
