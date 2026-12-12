# Community 1398

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _ids_match | function | src/graphician/interfaces/cli/response/reports.py | 255-259 |
| _xml_escape | function | src/graphician/interfaces/cli/response/reports.py | 244-252 |
| export_graphml | function | src/graphician/interfaces/cli/response/reports.py | 165-238 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/reports.py::export_graphml** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::replace` (5 edge(s))
- `call::get` (5 edge(s))
- `call::write` (1 edge(s))
- `call::join` (1 edge(s))
- `call::append` (1 edge(s))
- `call::edges` (1 edge(s))
- `call::nodes` (1 edge(s))
- `call::find_by_qname` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::detect_communities` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/reports.py::generate_report_markdown` (1 edge(s))
