# Community 2

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| tempfile | module | . | 1-1 |
| tracked_load | function | evaluate/reproduce_sqlite_interop.py | 28-31 |
| reproduce | function | evaluate/reproduce_sqlite_interop.py | 18-64 |
| sqlite_runtime_identity | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::fetchone` (2 edge(s))
- `call::execute` (2 edge(s))
- `call::original_load` (1 edge(s))
- `call::close` (1 edge(s))
- `call::save_graph` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::tool_response_cached` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph` (1 edge(s))
- `file::src/graphician/persistence/sqlite_runtime.py::native_sqlite_compatible` (1 edge(s))
- `stub::import::contextlib::suppress` (1 edge(s))
- `stub::import::sqlite3::connect` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))

### Incoming

- `file::evaluate/reproduce_sqlite_interop.py` (1 edge(s))
