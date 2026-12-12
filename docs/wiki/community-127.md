# Community 127

## Overview

- **Size**: 18 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestEdge | class | tests/test_core.py | 50-63 |
| graphician.extraction.library_stubs | module | . | 1-1 |
| graphician.core.node | module | . | 1-1 |
| test_inferred | method | tests/test_core.py | 56-59 |
| graphician.core.edge | module | . | 1-1 |
| test_stub_creation_keeps_same_named_types_distinct_across_languages | function | tests/test_library_stubs.py | 79-89 |

## Execution Flows

- **flow::file::tests/test_library_stubs.py::test_stub_creation_keeps_same_named_types_distinct_across_languages** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_core.py::TestEdge::test_inferred** (criticality: 0.45, depth: 3)

## Dependencies

### Outgoing

- `file::src/graphician/core/edge.py::Edge::inferred` (1 edge(s))
- `file::src/graphician/extraction/library_stubs/__init__.py::_create_stub_node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph` (1 edge(s))
