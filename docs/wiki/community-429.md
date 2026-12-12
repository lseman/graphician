# Community 429

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| popleft | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::evaluate/experiment_graph_reranking.py::preserve_file_slots` (1 edge(s))
- `file::src/graphician/analysis/communities/core.py::enforce_connected` (1 edge(s))
- `file::src/graphician/analysis/communities/split.py::split_oversized` (1 edge(s))
- `file::src/graphician/analysis/flows/trace.py::_trace_flow` (1 edge(s))
- `file::src/graphician/analysis/paths.py::find_paths` (1 edge(s))
- `file::src/graphician/analysis/paths.py::callers_of` (1 edge(s))
- `file::src/graphician/analysis/paths.py::max_depth_from` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_receiver_candidates` (1 edge(s))
- `file::src/graphician/extraction/flows/trace.py::trace_flow` (1 edge(s))
- `file::src/graphician/extraction/import_resolution.py::ModuleResolver::resolve` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::update` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_minimal_context` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/impact.py::handle_impact` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/paths.py::_simple_paths` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/reviews.py::traverse_json` (1 edge(s))
