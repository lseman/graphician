# Community 502

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _refinement_local_move_csr | function | src/graphician/analysis/communities/numba_accel.py | 161-240 |
| int64 | function | - | - |
| ones | function | - | - |
| arange | function | - | - |
| _local_move_csr | function | src/graphician/analysis/communities/numba_accel.py | 63-157 |

## Execution Flows

- **flow::file::src/graphician/analysis/communities/numba_accel.py::_refinement_local_move_csr** (criticality: 0.59, depth: 1)

## Dependencies

### Outgoing

- `call::copy` (2 edge(s))

### Incoming

- `file::src/graphician/analysis/centrality.py::_weighted_pagerank` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::_local_move` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::_local_move` (1 edge(s))
