# Community 1388

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| startswith | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/analysis/coverage.py::graph_coverage` (3 edge(s))
- `file::src/graphician/analysis/search/trigram_index.py::_score_tiered` (3 edge(s))
- `file::src/graphician/extraction/library_stubs/__init__.py::resolve_library_stubs` (3 edge(s))
- `file::src/graphician/extraction/test_detect.py::is_test_file_path` (3 edge(s))
- `file::src/graphician/analysis/centrality.py::is_rank_noise` (2 edge(s))
- `file::src/graphician/analysis/communities/nodes.py::is_rank_noise` (2 edge(s))
- `file::src/graphician/analysis/control_flow.py::_classify_line` (2 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_python_defs` (2 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_rust_defs` (2 edge(s))
- `file::src/graphician/analysis/control_flow.py::_skip_block` (2 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_native` (2 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_python` (2 edge(s))
- `file::src/graphician/extraction/cross_language.py::resolve_cross_language_calls` (2 edge(s))
- `file::src/graphician/extraction/cross_language.py::_create_stub_node` (2 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_assignments` (2 edge(s))
