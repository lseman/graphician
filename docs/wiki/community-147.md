# Community 147

## Overview

- **Size**: 25 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _handle_struct | function | src/graphician/extraction/languages/parsers/cpp.py | 234-263 |
| _children | function | src/graphician/extraction/languages/parsers/base.py | 64-66 |
| _walk_class_body | function | src/graphician/extraction/languages/parsers/cpp.py | 289-299 |
| _handle_namespace | function | src/graphician/extraction/languages/parsers/cpp.py | 173-199 |
| _emit_calls | function | src/graphician/extraction/languages/parsers/cpp.py | 32-51 |
| extract_file | function | src/graphician/extraction/languages/parsers/cpp.py | 105-132 |
| _extract_annotations | function | src/graphician/extraction/languages/parsers/java.py | 34-48 |
| _handle_bases | function | src/graphician/extraction/languages/parsers/cpp.py | 266-286 |
| _handle_class | function | src/graphician/extraction/languages/parsers/java.py | 164-198 |
| _walk_body | function | src/graphician/extraction/languages/parsers/java.py | 100-136 |
| .parsers.cpp | module | . | 1-1 |
| _handle_interface | function | src/graphician/extraction/languages/parsers/java.py | 201-233 |
| _walk_body | function | src/graphician/extraction/languages/parsers/cpp.py | 135-160 |
| _emit_calls | function | src/graphician/extraction/languages/parsers/java.py | 51-76 |
| _walk_descendants | function | src/graphician/extraction/languages/parsers/base.py | 77-83 |
| _handle_function | function | src/graphician/extraction/languages/parsers/cpp.py | 302-341 |
| _handle_class | function | src/graphician/extraction/languages/parsers/cpp.py | 202-231 |
| _emit_heritage | function | src/graphician/extraction/languages/parsers/java.py | 139-161 |
| _handle_include | function | src/graphician/extraction/languages/parsers/cpp.py | 163-170 |
| _handle_method | function | src/graphician/extraction/languages/parsers/java.py | 236-290 |
| _handle_declaration | function | src/graphician/extraction/languages/parsers/cpp.py | 344-365 |
| _extract_cpp | function | src/graphician/extraction/languages/custom_lang.py | 235-238 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::child_by_field_name` (15 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_add_node` (14 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_text` (14 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (13 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (12 edge(s))
- `call::join` (8 edge(s))
- `call::extend` (5 edge(s))
- `call::pop` (5 edge(s))
- `call::append` (2 edge(s))
- `stub::import::pathlib::Path` (2 edge(s))
- `call::named_child` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_emit_call_expr` (1 edge(s))
- `call::count` (1 edge(s))
- `call::parse` (1 edge(s))
- `call::decode` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/base.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/javascript.py::_walk` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_extract_decorators` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_walk_class_body` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_handle_enum` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_handle_lexical_decl` (1 edge(s))
- `file::tests/test_parser_base.py::TestCppParser::_make_graph` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/java.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/languages/custom_lang.py::extract_file` (1 edge(s))
