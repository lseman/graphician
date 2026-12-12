# Community 304

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _resolve_qname | method | src/graphician/persistence/store.py | 1851-1856 |
| save_embeddings | method | src/graphician/persistence/store.py | 1196-1214 |
| pack | function | - | - |
| encode_embedding | function | src/graphician/persistence/embeddings/local.py | 330-332 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::execute` (2 edge(s))
- `call::fetchone` (1 edge(s))
- `call::executemany` (1 edge(s))
- `call::items` (1 edge(s))
- `call::strip` (1 edge(s))
- `stub::python::ValueError` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/store.py::GraphStore::rebuild_external_embeddings` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_rebuild_local_embeddings_for_ids` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::rebuild_embeddings` (1 edge(s))
