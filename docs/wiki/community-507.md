# Community 507

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _find_community | function | src/graphician/analysis/communities/utils.py | 30-35 |
| _find_cross_community_edges | function | src/graphician/analysis/communities/utils.py | 67-86 |
| networkx | module | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::items` (1 edge(s))
- `call::append` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/scoring.py::compute_surprise_scoring` (1 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::detect_communities` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::detect_communities` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::detect_communities` (1 edge(s))
