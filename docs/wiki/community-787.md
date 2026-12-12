# Community 787

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_stand_in | function | src/graphician/extraction/incremental.py | 168-170 |
| graph_delta | function | src/graphician/extraction/incremental.py | 177-264 |
| _link_targets | function | src/graphician/extraction/incremental.py | 151-165 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (5 edge(s))
- `call::items` (4 edge(s))
- `call::keys` (4 edge(s))
- `call::setdefault` (3 edge(s))
- `file::src/graphician/extraction/incremental.py::_find` (3 edge(s))
- `call::startswith` (2 edge(s))
- `call::append` (2 edge(s))
- `call::add` (2 edge(s))
- `call::nodes` (2 edge(s))
- `file::src/graphician/extraction/documents/document_utils.py::normalize_for_match` (2 edge(s))
- `file::src/graphician/extraction/incremental.py::_node_content` (2 edge(s))
- `call::replace` (2 edge(s))
- `call::values` (1 edge(s))
- `call::pop` (1 edge(s))
- `call::resolve` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
