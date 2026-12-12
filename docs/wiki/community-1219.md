# Community 1219

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| sort | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/interfaces/cli/response/temporal.py::temporal_diff` (4 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::load_temporal` (2 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_cycles` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_large_functions` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::_find_fan_in` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::_find_fan_out` (1 edge(s))
- `file::src/graphician/analysis/changes/coverage.py::compute_test_coverage` (1 edge(s))
- `file::src/graphician/analysis/changes/risk.py::compute_risk` (1 edge(s))
- `file::src/graphician/analysis/communities/nodes.py::find_bridge_nodes` (1 edge(s))
- `file::src/graphician/analysis/counterfactual.py::run_without_edges` (1 edge(s))
- `file::src/graphician/analysis/flows/detection.py::all_flows` (1 edge(s))
- `file::src/graphician/analysis/flows/detection.py::affected_flows` (1 edge(s))
- `file::src/graphician/analysis/flows/trace.py::_trace_flow` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::find_impact` (1 edge(s))
- `file::src/graphician/analysis/paths.py::find_top_paths` (1 edge(s))
