# Community 678

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _security_sensitivity | function | src/graphician/analysis/changes/risk.py | 133-136 |
| _normalize_name | function | src/graphician/analysis/changes/risk.py | 40-42 |
| ...extraction.flows | module | . | 1-1 |
| compute_risk | function | src/graphician/analysis/changes/risk.py | 154-252 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `call::join` (1 edge(s))
- `call::lower` (1 edge(s))
- `call::isalnum` (1 edge(s))
- `call::sort` (1 edge(s))
- `file::src/graphician/analysis/changes/risk.py::_caller_count` (1 edge(s))
- `file::src/graphician/analysis/changes/risk.py::_test_coverage` (1 edge(s))
- `file::src/graphician/analysis/changes/risk.py::_community_crossing` (1 edge(s))
- `file::src/graphician/analysis/changes/risk.py::_flow_participation` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::cmd_risk` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
- `file::tests/test_change_analysis_contracts.py::test_risk_and_test_coverage_use_tested_by_source_semantics` (1 edge(s))
- `file::tests/test_change_analysis_contracts.py::test_empty_change_analysis_contracts` (1 edge(s))
