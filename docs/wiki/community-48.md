# Community 48

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| OperationalBaseline | class | src/graphician/analysis/quality_baseline.py | 49-62 |
| _percentile | function | src/graphician/analysis/quality_baseline.py | 107-111 |
| benchmark_store | function | src/graphician/analysis/quality_baseline.py | 65-104 |
| test_operational_baseline_validates_sample_count | function | tests/test_quality_baseline.py | 65-70 |
| test_percentile_uses_nearest_rank | function | tests/test_quality_baseline.py | 73-75 |

## Execution Flows

- **flow::file::tests/test_quality_baseline.py::test_operational_baseline_validates_sample_count** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_quality_baseline.py::test_percentile_uses_nearest_rank** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `stub::python::list` (1 edge(s))
- `call::timer` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::fts_stats` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::get_embedding_stats` (1 edge(s))
- `file::src/graphician/analysis/utilities.py::call_resolution_stats` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::fts_search` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::load_graph` (1 edge(s))
- `stub::python::ValueError` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))
- `stub::import::pytest::raises` (1 edge(s))

### Incoming

- `file::tests/test_quality_baseline.py::test_operational_baseline_reports_store_and_resolution_metrics` (1 edge(s))
