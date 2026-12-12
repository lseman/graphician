# Community 221

## Overview

- **Size**: 18 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _save_graph_native | method | src/graphician/persistence/store.py | 378-397 |
| _save_graph_incremental_native | method | src/graphician/persistence/store.py | 637-654 |
| _find_id | function | src/graphician/persistence/delta.py | 124-126 |
| archive_edges | method | src/graphician/persistence/store.py | 1476-1515 |
| save_graph_incremental | method | src/graphician/persistence/store.py | 440-635 |
| now_iso | function | src/graphician/persistence/utils.py | 19-21 |
| _insert_edge | method | src/graphician/persistence/store.py | 742-765 |
| set_file_hash | method | src/graphician/persistence/store.py | 908-914 |
| now_unix | function | src/graphician/persistence/utils.py | 24-26 |
| set_file_hashes | method | src/graphician/persistence/store.py | 916-923 |
| _require_id | function | src/graphician/persistence/delta.py | 157-161 |
| datetime.now | function | - | - |
| _delete_edge | function | src/graphician/persistence/delta.py | 205-222 |
| apply_delta | function | src/graphician/persistence/delta.py | 25-121 |
| _is_used | function | src/graphician/persistence/delta.py | 137-142 |
| confidence_class_name | function | src/graphician/persistence/utils.py | 29-33 |

## Execution Flows

- **flow::file::src/graphician/persistence/store.py::GraphStore::archive_edges** (criticality: 0.55, depth: 1)
- **flow::file::src/graphician/persistence/store.py::GraphStore::set_file_hash** (criticality: 0.55, depth: 2)
- **flow::file::src/graphician/persistence/store.py::GraphStore::set_file_hashes** (criticality: 0.55, depth: 2)

## Dependencies

### Outgoing

- `call::execute` (11 edge(s))
- `call::items` (9 edge(s))
- `call::fetchone` (4 edge(s))
- `call::score` (3 edge(s))
- `stub::import::json::dumps` (3 edge(s))
- `call::executemany` (3 edge(s))
- `call::get` (3 edge(s))
- `call::fetchall` (3 edge(s))
- `call::add` (3 edge(s))
- `file::src/graphician/persistence/delta.py::DeltaMismatchError` (3 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_native_graph_rows` (2 edge(s))
- `stub::python::RuntimeError` (2 edge(s))
- `call::class_name` (2 edge(s))
- `file::src/graphician/core/edge.py::Edge::score` (2 edge(s))
- `call::save_graph_sqlite` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/store.py::GraphStore::save_graph` (4 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_refresh_stored_graph` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::create_snapshot` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_native_graph_rows` (1 edge(s))
