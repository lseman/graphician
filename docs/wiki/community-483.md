# Community 483

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _ratio | function | src/graphician/evaluation.py | 450-451 |
| _f1 | function | src/graphician/evaluation.py | 454-456 |
| _affected_files | function | src/graphician/evaluation.py | 352-367 |
| _impact_accuracy | function | src/graphician/evaluation.py | 265-344 |
| _normalize_path | function | src/graphician/evaluation.py | 441-442 |
| _paths_equal | function | src/graphician/evaluation.py | 445-447 |

## Execution Flows

- **flow::file::src/graphician/evaluation.py::_impact_accuracy** (criticality: 0.85, depth: 5)

## Dependencies

### Outgoing

- `call::get` (2 edge(s))
- `call::endswith` (2 edge(s))
- `call::items` (1 edge(s))
- `call::node_count` (1 edge(s))
- `call::nodes` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::find_impact` (1 edge(s))
- `file::src/graphician/analysis/impact/types.py::ImpactQuery` (1 edge(s))
- `call::append` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `call::strip` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::load_graph` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::import::subprocess::run` (1 edge(s))
- `call::removeprefix` (1 edge(s))
