# Community 556

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| load_embeddings | method | src/graphician/persistence/store.py | 1216-1239 |
| ..persistence.embeddings.local | module | . | 1-1 |
| unpack | function | - | - |
| decode_embedding | function | src/graphician/persistence/embeddings/local.py | 335-340 |

## Execution Flows

- **flow::file::src/graphician/persistence/store.py::GraphStore::load_embeddings** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `call::fetchall` (2 edge(s))
- `call::get` (1 edge(s))
- `call::execute` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/store.py::GraphStore::semantic_search::candidates` (1 edge(s))
