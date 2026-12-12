# Community 622

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _set_metadata | method | src/graphician/persistence/store.py | 942-947 |
| set_metadata | method | src/graphician/persistence/store.py | 949-952 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::execute` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/store.py::GraphStore::__init__` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph_incremental` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_refresh_stored_graph` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_update_locked` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_stamp_git_head` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::set_update_marker` (1 edge(s))
