# Community 1274

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| fetchone | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (2 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::status` (2 edge(s))
- `file::tests/test_sqlite_runtime_compatibility.py::test_default_persistence_survives_simultaneous_python_handles` (2 edge(s))
- `file::src/graphician/persistence/delta.py::apply_delta` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_find_id` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_has_edges` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_is_used` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_stand_ins` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_write_node` (1 edge(s))
- `file::src/graphician/persistence/fts.py::FTSIndex::count` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_reset_legacy_python_schema` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_validate_existing_schema` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_native_sqlite_available` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_has_embeddings` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph_incremental` (1 edge(s))
