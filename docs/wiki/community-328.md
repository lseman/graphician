# Community 328

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _wants_snapshot | function | src/graphician/interfaces/cli/__init__.py | 536-537 |
| _default_request_timeout | function | src/graphician/interfaces/transport/jsonl_worker.py | 47-56 |
| environ.get | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::_cmd_build_locked` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_update_locked` (1 edge(s))
- `file::src/graphician/interfaces/transport/jsonl_worker.py::serve` (1 edge(s))
- `file::src/graphician/extraction/parallel.py::worker_count` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::_dedicated_extractors` (1 edge(s))
- `file::src/graphician/interfaces/cli/postinstall.py::get_shell_config` (1 edge(s))
- `file::src/graphician/interfaces/cli/rebuild.py::apply_resource_limits` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
