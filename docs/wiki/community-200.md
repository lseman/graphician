# Community 200

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| find_impact | function | src/graphician/analysis/impact/engine.py | 17-102 |
| compute_impact | function | src/graphician/analysis/impact/engine.py | 141-182 |
| test_returns_reverse_reachables | method | tests/test_analysis_new.py | 146-152 |
| test_respects_max_hops | method | tests/test_analysis_new.py | 163-171 |
| TestFindImpact | class | tests/test_analysis_new.py | 145-186 |
| test_includes_direct_dependencies_below_reverse_dependants | method | tests/test_analysis_new.py | 173-186 |
| test_ignores_ambiguous_edges | method | tests/test_analysis_new.py | 154-161 |
| ImpactQuery | class | src/graphician/analysis/impact/types.py | 13-17 |
| _impact_cost | function | src/graphician/analysis/impact/engine.py | 116-118 |

## Execution Flows

- **flow::file::tests/test_analysis_new.py::TestFindImpact::test_ignores_ambiguous_edges** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_analysis_new.py::TestFindImpact::test_includes_direct_dependencies_below_reverse_dependants** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_analysis_new.py::TestFindImpact::test_respects_max_hops** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_analysis_new.py::TestFindImpact::test_returns_reverse_reachables** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `stub::python::list` (4 edge(s))
- `call::get` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (3 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (3 edge(s))
- `file::src/graphician/core/node.py::Node::new` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph` (3 edge(s))
- `file::src/graphician/core/id.py::NodeId` (2 edge(s))
- `call::sort` (1 edge(s))
- `call::append` (1 edge(s))
- `call::items` (1 edge(s))
- `call::impact` (1 edge(s))
- `file::src/graphician/analysis/impact/types.py::ImpactHit` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::_compute_score` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/quality_baseline.py::predict_affected_files` (2 edge(s))
- `file::src/graphician/evaluation.py::_affected_files` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_impact` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
