# Community 34

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _python_sqlite_identity | function | src/graphician/persistence/sqlite_runtime.py | 12-24 |
| cast | function | - | - |
| sqlite_runtime.native_sqlite_compatible.cache_clear | function | - | - |
| native_sqlite_compatible | function | src/graphician/persistence/sqlite_runtime.py | 28-38 |
| _native_sqlite_available | method | src/graphician/persistence/store.py | 364-376 |
| test_compatibility_requires_version_and_shared_runtime_address | function | tests/test_sqlite_runtime_compatibility.py | 20-28 |
| CDLL | function | - | - |

## Execution Flows

- **flow::file::tests/test_sqlite_runtime_compatibility.py::test_compatibility_requires_version_and_shared_runtime_address** (criticality: 0.57, depth: 3)

## Dependencies

### Outgoing

- `call::sqlite_runtime_identity` (1 edge(s))
- `call::fetchone` (1 edge(s))
- `call::execute` (1 edge(s))
- `call::startswith` (1 edge(s))
- `call::setattr` (1 edge(s))

### Incoming

- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_incremental_save_respects_sqlite_compatibility_and_retains_ids` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph_incremental` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::load_graph` (1 edge(s))
