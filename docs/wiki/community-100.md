# Community 100

## Overview

- **Size**: 13 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extract_java_file | function | src/graphician/_extract/extractors.py | 240-248 |
| _extract_file | function | src/graphician/_extract/extractors.py | 78-200 |
| extract_typescript_file | function | src/graphician/_extract/extractors.py | 214-224 |
| extract_go_file | function | src/graphician/_extract/extractors.py | 262-270 |
| extract_rust_file | function | src/graphician/_extract/extractors.py | 203-211 |
| test_native_go_declaration_query | function | tests/test_file_source_ranges.py | 48-70 |
| extract_cpp_file | function | src/graphician/_extract/extractors.py | 251-259 |
| extract_javascript_file | function | src/graphician/_extract/extractors.py | 227-237 |
| . | module | . | 1-1 |
| graphician.core.graph | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/_extract/extractors.py::extract_cpp_file** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/_extract/extractors.py::extract_java_file** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/_extract/extractors.py::extract_javascript_file** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/_extract/extractors.py::extract_rust_file** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/_extract/extractors.py::extract_typescript_file** (criticality: 0.85, depth: 4)
- **flow::file::tests/test_file_source_ranges.py::test_native_go_declaration_query** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `call::get` (4 edge(s))
- `call::count` (1 edge(s))
- `call::rust_fn` (1 edge(s))
- `call::decode` (1 edge(s))
- `call::read` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::with_property` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::ambiguous` (1 edge(s))
- `file::src/graphician/_extract/extractors.py::_add_node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::src/graphician/_extract/extractors.py::_parse_properties` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (1 edge(s))
- `stub::rust::diesel` (1 edge(s))
- `call::write_text` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
