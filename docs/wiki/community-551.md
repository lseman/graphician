# Community 551

## Overview

- **Size**: 12 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| find_god_nodes | function | src/graphician/analysis/analysis_tools.py | 106-127 |
| .centrality | module | . | 1-1 |
| find_large_functions | function | src/graphician/analysis/analysis_tools.py | 130-149 |
| find_motifs | function | src/graphician/analysis/analysis_tools.py | 218-241 |
| graphician.analysis | module | . | 1-1 |
| test_structural_self_loop_empty_and_ranked_queries | function | tests/test_structure_contracts.py | 50-62 |
| test_motif_detection_covers_diamond_feedback_fan_in_and_fan_out | function | tests/test_structure_contracts.py | 65-75 |
| .utilities | module | . | 1-1 |
| _find_diamonds | function | src/graphician/analysis/analysis_tools.py | 244-281 |
| _find_feedback | function | src/graphician/analysis/analysis_tools.py | 284-303 |

## Execution Flows

- **flow::file::tests/test_structure_contracts.py::test_motif_detection_covers_diamond_feedback_fan_in_and_fan_out** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_structure_contracts.py::test_structural_self_loop_empty_and_ranked_queries** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::append` (4 edge(s))
- `stub::python::list` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph` (2 edge(s))
- `file::tests/test_structure_contracts.py::_edge` (2 edge(s))
- `file::tests/test_structure_contracts.py::_node` (2 edge(s))
- `call::successors` (2 edge(s))
- `file::src/graphician/analysis/utilities.py::_qname_or_placeholder` (2 edge(s))
- `call::items` (1 edge(s))
- `file::src/graphician/analysis/centrality.py::is_rank_noise` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/analysis/centrality.py::pagerank` (1 edge(s))
- `call::sort` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::_find_fan_out` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (3 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_architecture` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_god_nodes` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_op_architecture` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_large_functions` (1 edge(s))
