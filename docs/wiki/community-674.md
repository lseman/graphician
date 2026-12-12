# Community 674

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| walk | function | src/graphician/extraction/data_flow.py | 242-324 |
| repeatable_loop_body | function | src/graphician/extraction/data_flow.py | 188-204 |
| _ts_extract_python | function | src/graphician/extraction/data_flow.py | 154-332 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::child_by_field_name` (5 edge(s))
- `call::extend` (3 edge(s))
- `stub::rust::diesel` (2 edge(s))
- `call::pop` (2 edge(s))
- `call::decode` (2 edge(s))
- `call::clear` (1 edge(s))
- `call::append` (1 edge(s))
- `call::children_by_field_name` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python_assignment` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python_return` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python_method_chain` (1 edge(s))
- `stub::python::Graph` (1 edge(s))
- `call::with_property` (1 edge(s))
- `call::hexdigest` (1 edge(s))
- `call::encode` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/data_flow.py::_extract_with_tree_sitter` (1 edge(s))
