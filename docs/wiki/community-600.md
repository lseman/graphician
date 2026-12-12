# Community 600

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _slugify | function | src/graphician/interfaces/cli/wiki.py | 368-377 |
| _generate_community_page | function | src/graphician/interfaces/cli/wiki.py | 190-329 |
| cmd_wiki | function | src/graphician/interfaces/cli/__init__.py | 1259-1262 |
| cmd_wiki | function | src/graphician/interfaces/cli/wiki.py | 26-53 |
| _generate_wiki | function | src/graphician/interfaces/cli/wiki.py | 56-140 |
| _sanitize_name | function | src/graphician/interfaces/cli/wiki.py | 380-382 |
| .wiki | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_wiki** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::append` (5 edge(s))
- `call::get` (4 edge(s))
- `call::join` (3 edge(s))
- `call::replace` (3 edge(s))
- `stub::python::list` (2 edge(s))
- `call::items` (2 edge(s))
- `call::write_text` (2 edge(s))
- `call::read_text` (2 edge(s))
- `call::exists` (2 edge(s))
- `call::split` (1 edge(s))
- `call::strip` (1 edge(s))
- `call::isalnum` (1 edge(s))
- `call::lower` (1 edge(s))
- `call::node` (1 edge(s))
- `call::in_neighbors` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::_wiki` (1 edge(s))
