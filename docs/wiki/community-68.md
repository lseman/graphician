# Community 68

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _extract_import | function | src/graphician/extraction/languages/parsers/go.py | 387-407 |
| is_test_name | function | src/graphician/extraction/languages/parsers/go.py | 57-67 |
| _extract_definitions | function | src/graphician/extraction/languages/parsers/go.py | 170-200 |
| _iter_import_specs | function | src/graphician/extraction/languages/parsers/go.py | 410-417 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::with_property` (1 edge(s))
- `call::strip` (1 edge(s))
- `call::child_by_field_name` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_text` (1 edge(s))
- `call::startswith` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_var_or_const_decl` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_method` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_function` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_type_decl` (1 edge(s))
- `call::extend` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/go.py::extract` (1 edge(s))
