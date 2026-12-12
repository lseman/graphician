# Community 993

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| split | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/extraction/manifests/pyproject_toml.py::_parse_dependency` (5 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_python_defs` (3 edge(s))
- `file::src/graphician/extraction/data_flow.py::_extract_rust_params` (3 edge(s))
- `file::src/graphician/extraction/data_flow.py::_extract_ts_params` (3 edge(s))
- `file::src/graphician/extraction/test_detect.py::is_test_name` (3 edge(s))
- `file::src/graphician/interfaces/transport/http.py::GraphicianHTTPHandler::_serve_graph` (3 edge(s))
- `file::src/graphician/interfaces/transport/http.py::GraphicianHTTPHandler::_serve_search` (3 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_rust_defs` (2 edge(s))
- `file::src/graphician/analysis/control_flow.py::_extract_ts_cpp_defs` (2 edge(s))
- `file::src/graphician/analysis/scoring.py::compute_surprise_scoring` (2 edge(s))
- `file::src/graphician/analysis/search/fusion.py::fts_ranked_search` (2 edge(s))
- `file::src/graphician/extraction/call_resolution.py::common_prefix_len` (2 edge(s))
- `file::src/graphician/extraction/data_flow.py::_extract_go_params` (2 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_node_file` (2 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_parse_request` (2 edge(s))
