# Community 564

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| contextlib | module | . | 1-1 |
| test_gc_pause_restores_the_previous_state | function | tests/test_on_demand_analysis.py | 164-170 |
| gc_paused | function | src/graphician/core/gc_pause.py | 17-28 |
| isenabled | function | - | - |
| enable | function | - | - |

## Execution Flows

- **flow::file::tests/test_on_demand_analysis.py::test_gc_pause_restores_the_previous_state** (criticality: 0.55, depth: 2)

## Dependencies

### Outgoing

- `stub::import::gc::disable` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/flows/index.py` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))
