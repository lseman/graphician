# Community 481

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| experiment | function | evaluate/experiment_parent_context.py | 19-52 |
| build_index | function | evaluate/experiment_parent_context.py | 30-39 |
| patch.object | function | - | - |
| unittest.mock | module | . | 1-1 |

## Execution Flows

- **flow::file::evaluate/experiment_parent_context.py::experiment::build_index** (criticality: 0.47, depth: 1)

## Dependencies

### Outgoing

- `call::hexdigest` (1 edge(s))
- `call::encode` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))
- `file::src/graphician/evaluation.py::_source_files` (1 edge(s))
- `stub::import::hashlib::sha256` (1 edge(s))
- `stub::import::json::dumps` (1 edge(s))
- `stub::python::ValueError` (1 edge(s))
- `stub::import::math::isfinite` (1 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::DocumentationIndex` (1 edge(s))

### Incoming

- `file::evaluate/experiment_parent_context.py` (1 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::experiment` (1 edge(s))
