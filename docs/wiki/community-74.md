# Community 74

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| backtrack | function | src/graphician/analysis/motifs/engine.py | 92-132 |
| .dsl | module | . | 1-1 |
| find_motifs | function | src/graphician/analysis/motifs/engine.py | 28-135 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::append` (7 edge(s))
- `file::src/graphician/analysis/motifs/engine.py::MotifMatch` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (2 edge(s))
- `call::setdefault` (2 edge(s))
- `call::values` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/analysis/motifs/engine.py::_check_consistency` (1 edge(s))
- `file::src/graphician/analysis/motifs/engine.py::_validate_edges` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `call::motif_matches` (1 edge(s))
- `call::matches` (1 edge(s))
- `call::add` (1 edge(s))
- `file::src/graphician/core/id.py::NodeId` (1 edge(s))
- `file::src/graphician/analysis/native.py::native_graph` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::in_neighbors` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::_motifs` (1 edge(s))
- `file::tests/test_native_engine.py::test_native_motif_matching_matches_python_fallback` (1 edge(s))
