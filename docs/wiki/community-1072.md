# Community 1072

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| export_graphml | function | src/graphician/analysis/export.py | 14-117 |
| _cypher_escape | function | src/graphician/analysis/export.py | 204-212 |
| _op_export_graphml | method | src/graphician/interfaces/transport/mcp.py | 817-820 |
| export_to_cypher | function | src/graphician/analysis/export.py | 137-201 |
| _xml_escape | function | src/graphician/analysis/export.py | 120-128 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::replace` (10 edge(s))
- `call::join` (3 edge(s))
- `call::append` (3 edge(s))
- `call::get` (3 edge(s))
- `call::node` (2 edge(s))
- `call::edges` (2 edge(s))
- `call::nodes` (2 edge(s))
- `call::score` (1 edge(s))

### Incoming

- `file::tests/test_community_auxiliary_contracts.py::test_graphml_export_is_valid_escaped_and_declares_community_data` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
