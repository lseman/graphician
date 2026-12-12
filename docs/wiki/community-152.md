# Community 152

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| PatternCategory | class | src/graphician/extraction/patterns/framework_patterns.py | 25-36 |
| NodeKind | class | src/graphician/core/node.py | 18-43 |
| score | method | src/graphician/core/edge.py | 52-55 |
| Confidence | class | src/graphician/core/edge.py | 46-55 |
| EdgeKind | class | src/graphician/core/edge.py | 22-43 |
| enum.StrEnum | class | . | 1-1 |
| Language | class | src/graphician/extraction/languages/__init__.py | 18-26 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/persistence/utils.py::graph_from_payload` (3 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_load_graph_native` (2 edge(s))
- `file::src/graphician/extraction/patterns/framework_patterns.py::load_patterns_from_file` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_row_to_node` (1 edge(s))
- `file::src/graphician/_extract/python.py::_apply_python_result` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::find_impact` (1 edge(s))
- `file::src/graphician/analysis/paths.py::find_top_paths` (1 edge(s))
- `file::src/graphician/extraction/compiler.py::load_compiler_evidence` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_minimal_context` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_edge_row_to_edge` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::_carry_enrichments` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::temporal_edges` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::active_edges_for_sources` (1 edge(s))
