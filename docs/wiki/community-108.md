# Community 108

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| cosine_similarity | function | src/graphician/persistence/embeddings/local.py | 343-352 |
| _invalidate_native_snapshots | method | src/graphician/core/edge.py | 170-178 |
| score | method | src/graphician/core/edge.py | 135-144 |
| __setattr__ | method | src/graphician/core/edge.py | 153-168 |
| candidates | function | src/graphician/persistence/store.py | 1663-1672 |
| semantic_search | method | src/graphician/persistence/store.py | 1619-1677 |
| _edge_content | function | src/graphician/extraction/incremental.py | 121-125 |
| isfinite | function | - | - |

## Execution Flows

- **flow::file::src/graphician/core/edge.py::Edge::__setattr__** (criticality: 0.85, depth: 2)
- **flow::file::src/graphician/persistence/store.py::GraphStore::semantic_search** (criticality: 0.85, depth: 3)

## Dependencies

### Outgoing

- `call::get` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `stub::python::ValueError` (2 edge(s))
- `call::_invalidate_native_snapshot` (1 edge(s))
- `call::owner_ref` (1 edge(s))
- `call::__setattr__` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::_wrap_properties` (1 edge(s))
- `file::src/graphician/persistence/embeddings/local.py::decode_embedding` (1 edge(s))
- `call::close` (1 edge(s))
- `call::execute` (1 edge(s))
- `call::strip` (1 edge(s))
- `file::src/graphician/persistence/embeddings/local.py::semantic_embedding` (1 edge(s))
- `stub::import::heapq::nlargest` (1 edge(s))
- `stub::import::json::dumps` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/adjacency.py::AdjacencyConfig::edge_weight` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_delete_edge` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_insert_edge` (1 edge(s))
- `file::src/graphician/extraction/incremental.py::graph_delta` (1 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::experiment` (1 edge(s))
- `file::evaluate/experiment_parent_context.py::experiment` (1 edge(s))
- `file::src/graphician/analysis/communities/split.py::split_oversized` (1 edge(s))
- `file::src/graphician/persistence/utils.py::edge_properties` (1 edge(s))
