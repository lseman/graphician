# Community 24

## Overview

- **Size**: 17 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestExtractSourceText | class | tests/test_rust_parser.py | 57-89 |
| test_edge_at_end | method | tests/test_rust_parser.py | 87-89 |
| _emit_macro_calls | function | src/graphician/extraction/languages/parsers/rust.py | 413-438 |
| _walk_enum_body | function | src/graphician/extraction/languages/parsers/rust.py | 441-461 |
| test_out_of_bounds | method | tests/test_rust_parser.py | 67-68 |
| _emit_call | function | src/graphician/extraction/languages/parsers/rust.py | 166-184 |
| _has_method_parent | function | src/graphician/extraction/languages/parsers/rust.py | 262-272 |
| _add_node | function | src/graphician/extraction/languages/parsers/rust.py | 124-163 |
| test_offset_by_one | method | tests/test_rust_parser.py | 82-85 |
| test_invalid_range | method | tests/test_rust_parser.py | 63-65 |
| test_empty_source | method | tests/test_rust_parser.py | 60-61 |
| _extract_source_text | function | src/graphician/extraction/languages/parsers/rust.py | 107-121 |
| _emit_calls_in_body | function | src/graphician/extraction/languages/parsers/rust.py | 382-410 |
| test_multiple_lines | method | tests/test_rust_parser.py | 78-80 |
| _walk_enum_fields | function | src/graphician/extraction/languages/parsers/rust.py | 464-488 |
| test_single_line | method | tests/test_rust_parser.py | 70-76 |

## Execution Flows

- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_edge_at_end** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_empty_source** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_invalid_range** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_multiple_lines** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_offset_by_one** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_out_of_bounds** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_rust_parser.py::TestExtractSourceText::test_single_line** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `file::src/graphician/extraction/languages/parsers/base.py::_text` (3 edge(s))
- `call::child_by_field_name` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (3 edge(s))
- `call::extend` (2 edge(s))
- `call::pop` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (2 edge(s))
- `stub::import::pathlib::Path` (2 edge(s))
- `file::src/graphician/core/edge.py::Edge::ambiguous` (1 edge(s))
- `call::items` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::with_property` (1 edge(s))
- `file::src/graphician/core/node.py::Node::with_source_text` (1 edge(s))
- `file::src/graphician/core/node.py::Node::with_source` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/rust.py::extract_file` (4 edge(s))
