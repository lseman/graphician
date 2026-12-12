# Community 201

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_empty_name_suppressed | method | tests/test_call_resolution.py | 57-58 |
| TestSuppression | class | tests/test_call_resolution.py | 39-95 |
| _unresolved_call_edges | function | src/graphician/extraction/library_stubs/__init__.py | 122-130 |
| test_project_name_not_suppressed | method | tests/test_call_resolution.py | 52-55 |
| resolve_library_stubs_batch | function | src/graphician/extraction/library_stubs/__init__.py | 333-354 |
| should_suppress_call_placeholder | function | src/graphician/extraction/call_resolution.py | 154-158 |
| _parse_call_node | method | src/graphician/extraction/pipeline.py | 1020-1039 |
| test_known_builtin_suppressed | method | tests/test_call_resolution.py | 40-50 |
| .call_resolution | module | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `stub::import::pytest::mark.parametrize` (1 edge(s))
- `call::startswith` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `file::src/graphician/extraction/library_stubs/__init__.py::resolve_library_stubs` (1 edge(s))
- `call::strip` (1 edge(s))
- `call::lower` (1 edge(s))
- `call::add_edge` (1 edge(s))
- `call::rsplit` (1 edge(s))
- `call::add_node` (1 edge(s))
- `call::decode` (1 edge(s))
- `call::child_by_field_name` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::with_property` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::ambiguous` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_resolve_calls` (1 edge(s))
- `file::tests/test_library_stubs.py::test_stub_batch_statistics_count_edges_and_actual_rewrites` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_native` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_python` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::resolve_cross_language_calls` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::enrich_with_cross_language_data` (1 edge(s))
- `file::src/graphician/extraction/library_stubs/__init__.py::resolve_library_stubs` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_walk_calls` (1 edge(s))
