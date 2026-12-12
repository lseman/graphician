# Community 28

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _to_nx | function | src/graphician/analysis/graph_algorithms.py | 376-388 |
| DiGraph | function | - | - |
| _to_networkx | function | src/graphician/analysis/communities/utils.py | 38-55 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::add_edge` (2 edge(s))
- `call::add_node` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))

### Incoming

- `file::src/graphician/analysis/analysis_tools.py::find_cycles` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_articulation_points` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_counterfactual` (1 edge(s))
- `file::src/graphician/analysis/analysis_tools.py::find_motifs` (1 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::detect_communities` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::detect_communities` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::detect_communities` (1 edge(s))
- `file::src/graphician/analysis/communities/nodes.py::find_bridge_nodes` (1 edge(s))
- `file::src/graphician/analysis/communities/nodes.py::find_hub_nodes` (1 edge(s))
- `file::src/graphician/analysis/communities/nodes.py::compute_centrality` (1 edge(s))
