# Community 92

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _strip_inner_tags | function | src/graphician/extraction/documents/svg.py | 111-124 |
| extract_text_labels | function | src/graphician/extraction/documents/svg.py | 58-98 |
| extract_svg | function | src/graphician/extraction/documents/svg.py | 18-55 |
| _find_subslice | function | src/graphician/extraction/documents/svg.py | 101-108 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::join` (1 edge(s))
- `call::strip` (1 edge(s))
- `call::decode` (1 edge(s))
- `call::encode` (1 edge(s))
- `call::read_text` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::inferred` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::with_source` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_file` (1 edge(s))
