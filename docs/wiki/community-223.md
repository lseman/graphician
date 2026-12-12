# Community 223

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _format_authors | function | src/graphician/extraction/manifests/pyproject_toml.py | 136-148 |
| _parse_dependency | function | src/graphician/extraction/manifests/pyproject_toml.py | 151-170 |
| _extract_project_metadata | function | src/graphician/extraction/manifests/pyproject_toml.py | 96-133 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::with_property` (7 edge(s))
- `call::split` (5 edge(s))
- `call::get` (2 edge(s))
- `call::strip` (2 edge(s))
- `call::join` (1 edge(s))
- `call::append` (1 edge(s))
- `call::index` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/manifests/pyproject_toml.py::_extract_dependencies` (1 edge(s))
- `file::src/graphician/extraction/manifests/pyproject_toml.py::_extract_optional_dependencies` (1 edge(s))
- `file::src/graphician/extraction/manifests/pyproject_toml.py::_extract_build_system` (1 edge(s))
- `file::src/graphician/extraction/manifests/pyproject_toml.py::extract_pyproject_toml` (1 edge(s))
