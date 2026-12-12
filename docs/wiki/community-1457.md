# Community 1457

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| resolve_spring_injections | function | src/graphician/extraction/spring_di.py | 39-89 |
| _bare_type_name | function | src/graphician/extraction/spring_di.py | 150-155 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::strip` (2 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::out_neighbors` (1 edge(s))
- `file::src/graphician/extraction/spring_di.py::_bean_name_matches` (1 edge(s))
- `file::src/graphician/extraction/spring_di.py::_implementing_stereotype_classes` (1 edge(s))
- `file::src/graphician/extraction/spring_di.py::_owning_class` (1 edge(s))
- `file::src/graphician/extraction/spring_di.py::_build_traits_by_name` (1 edge(s))
- `file::src/graphician/extraction/spring_di.py::_collect_injection_sites` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `call::find` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::cmd_spring_di_resolve` (1 edge(s))
