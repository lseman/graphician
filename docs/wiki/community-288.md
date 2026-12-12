# Community 288

## Overview

- **Size**: 23 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _ts_extract_rust_expression | function | src/graphician/extraction/data_flow.py | 867-903 |
| _ts_extract_java_var | function | src/graphician/extraction/data_flow.py | 1246-1303 |
| extract_return_flow | function | src/graphician/extraction/data_flow.py | 1424-1485 |
| _ts_extract_ts_let | function | src/graphician/extraction/data_flow.py | 985-1042 |
| _ts_extract_python_method_chain | function | src/graphician/extraction/data_flow.py | 541-577 |
| _ts_extract_java | function | src/graphician/extraction/data_flow.py | 1214-1243 |
| extract_field_assignments | function | src/graphician/extraction/data_flow.py | 1488-1546 |
| _ts_extract_rust_return | function | src/graphician/extraction/data_flow.py | 818-864 |
| extract_assignments | function | src/graphician/extraction/data_flow.py | 1359-1421 |
| _ts_extract_java_return | function | src/graphician/extraction/data_flow.py | 1306-1352 |
| _ts_extract_ts_return | function | src/graphician/extraction/data_flow.py | 1122-1168 |
| _ts_extract_rust_let | function | src/graphician/extraction/data_flow.py | 744-815 |
| parse_assignment | function | src/graphician/extraction/data_flow.py | 1549-1579 |
| _ts_extract_ts | function | src/graphician/extraction/data_flow.py | 949-982 |
| _extract_with_tree_sitter | function | src/graphician/extraction/data_flow.py | 116-147 |
| _ts_node_text | function | src/graphician/extraction/data_flow.py | 700-702 |
| _ts_extract_python_return | function | src/graphician/extraction/data_flow.py | 580-641 |
| _python_flow_edge | function | src/graphician/extraction/data_flow.py | 400-415 |
| DataFlowEdge | class | src/graphician/extraction/data_flow.py | 33-44 |
| parse_return | function | src/graphician/extraction/data_flow.py | 1582-1592 |
| _ts_extract_rust | function | src/graphician/extraction/data_flow.py | 709-741 |
| _ts_extract_ts_expression | function | src/graphician/extraction/data_flow.py | 1045-1119 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::scope_key` (14 edge(s))
- `call::append` (13 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (13 edge(s))
- `file::src/graphician/extraction/data_flow.py::_has_edge_kind` (13 edge(s))
- `file::src/graphician/extraction/data_flow.py::ensure_variable_node` (13 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (12 edge(s))
- `call::startswith` (12 edge(s))
- `file::src/graphician/extraction/data_flow.py::_node_name` (11 edge(s))
- `call::strip` (10 edge(s))
- `call::child_by_field_name` (7 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_ts_node_text` (5 edge(s))
- `call::encode` (4 edge(s))
- `call::splitlines` (3 edge(s))
- `call::split` (3 edge(s))
- `call::parse` (3 edge(s))

### Incoming

- `file::src/graphician/extraction/data_flow.py::extract_data_flow` (4 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python_assignment` (3 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python::walk` (2 edge(s))
