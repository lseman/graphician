# Community 1297

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _extract_inheritance | method | src/graphician/extraction/pipeline.py | 1043-1051 |
| _walk_inheritance | method | src/graphician/extraction/pipeline.py | 1053-1131 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::decode` (2 edge(s))
- `call::add_edge` (1 edge(s))
- `call::find_by_qname` (1 edge(s))
- `call::add_node` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_file` (1 edge(s))
