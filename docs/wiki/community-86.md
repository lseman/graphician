# Community 86

## Overview

- **Size**: 61 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _emit_imports | function | src/graphician/extraction/languages/parsers/python.py | 386-439 |
| _handle_method | function | src/graphician/extraction/languages/parsers/typescript.py | 446-479 |
| _handle_export | function | src/graphician/extraction/languages/parsers/typescript.py | 297-316 |
| _emit_calls | function | src/graphician/extraction/languages/parsers/python.py | 161-221 |
| _heritage_reference | function | src/graphician/extraction/languages/parsers/typescript.py | 357-369 |
| _text | function | src/graphician/extraction/languages/parsers/base.py | 43-61 |
| _handle_enum | function | src/graphician/extraction/languages/parsers/typescript.py | 532-565 |
| statement_import | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 35-59 |
| _extract_receiver | function | src/graphician/extraction/languages/parsers/javascript.py | 69-77 |
| _binding_properties | function | src/graphician/extraction/languages/parsers/typescript.py | 80-84 |
| _handle_lexical_decl | function | src/graphician/extraction/languages/parsers/typescript.py | 568-586 |
| _emit_calls | function | src/graphician/extraction/languages/parsers/go.py | 420-441 |
| _handle_import | function | src/graphician/extraction/languages/parsers/typescript.py | 282-294 |
| _extract_decorators | function | src/graphician/extraction/languages/parsers/base.py | 174-193 |
| _emit_calls | function | src/graphician/extraction/languages/parsers/base.py | 196-215 |
| _impl_type_name | function | src/graphician/extraction/languages/parsers/rust.py | 315-325 |
| exported_names | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 127-142 |
| _preceding_marks_cfg_test | function | src/graphician/extraction/languages/parsers/rust.py | 235-253 |
| _handle_type_alias | function | src/graphician/extraction/languages/parsers/typescript.py | 508-529 |
| literal | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 12-18 |
| _is_protocol_class | function | src/graphician/extraction/languages/parsers/python.py | 51-59 |
| _extract_function | function | src/graphician/extraction/languages/parsers/go.py | 203-231 |
| exported_locals | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 145-162 |
| declaration_import | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 62-93 |
| _handle_class | function | src/graphician/extraction/languages/parsers/typescript.py | 392-426 |
| _extract_receiver | function | src/graphician/extraction/languages/parsers/rust.py | 328-337 |
| _walk_scope | function | src/graphician/extraction/languages/parsers/python.py | 224-259 |
| _emit_calls | function | src/graphician/extraction/languages/parsers/typescript.py | 115-178 |
| _emit_assigned_function | function | src/graphician/extraction/languages/parsers/javascript.py | 101-119 |
| _emit_single_call | function | src/graphician/extraction/languages/parsers/base.py | 218-257 |
| _handle_function | function | src/graphician/extraction/languages/parsers/typescript.py | 319-354 |
| _emit_heritage | function | src/graphician/extraction/languages/parsers/typescript.py | 372-389 |
| _walk | function | src/graphician/extraction/languages/parsers/javascript.py | 122-252 |
| _walk_class_body | function | src/graphician/extraction/languages/parsers/typescript.py | 429-443 |
| _is_typeddict_class | function | src/graphician/extraction/languages/parsers/python.py | 78-86 |
| _handle_class | function | src/graphician/extraction/languages/parsers/python.py | 262-326 |
| _is_typevar_definition | function | src/graphician/extraction/languages/parsers/python.py | 89-113 |
| _emit_call_expr | function | src/graphician/extraction/languages/parsers/typescript.py | 220-250 |
| _base_reference | function | src/graphician/extraction/languages/parsers/python.py | 29-48 |
| _assignment_name | function | src/graphician/extraction/languages/parsers/javascript.py | 80-90 |
| leading_comments | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 165-184 |
| _attribute_marks_test | function | src/graphician/extraction/languages/parsers/rust.py | 208-220 |
| _child_by_name | function | src/graphician/extraction/languages/parsers/base.py | 69-74 |
| _rust_scope | function | src/graphician/extraction/languages/parsers/rust.py | 275-296 |
| _find_cfg_test_mod_ranges | function | src/graphician/extraction/languages/parsers/rust.py | 223-232 |
| _extract_method | function | src/graphician/extraction/languages/parsers/go.py | 234-288 |
| _handle_function | function | src/graphician/extraction/languages/parsers/python.py | 329-383 |
| scope_bindings | function | src/graphician/extraction/languages/parsers/javascript_bindings.py | 96-124 |
| _call_target_name | function | src/graphician/extraction/languages/parsers/rust.py | 299-312 |
| _handle_callable_value | function | src/graphician/extraction/languages/parsers/typescript.py | 208-217 |

*... and 11 more members.*

## Execution Flows

- **flow::file::src/graphician/extraction/languages/parsers/typescript.py::_handle_enum** (criticality: 0.85, depth: 3)
- **flow::file::src/graphician/extraction/languages/parsers/typescript.py::_handle_interface** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/extraction/languages/parsers/typescript.py::_handle_type_alias** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/extraction/languages/parsers/rust.py::_preceding_marks_cfg_test** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `call::child_by_field_name` (47 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (22 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (19 edge(s))
- `call::join` (15 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_add_node` (12 edge(s))
- `call::append` (11 edge(s))
- `call::strip` (11 edge(s))
- `stub::import::pathlib::Path` (9 edge(s))
- `call::extend` (9 edge(s))
- `call::pop` (9 edge(s))
- `stub::python::list` (9 edge(s))
- `call::split` (8 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_children` (7 edge(s))
- `call::rsplit` (6 edge(s))
- `file::src/graphician/extraction/languages/parsers/python.py::_add_node` (4 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/rust.py::extract_file` (3 edge(s))
- `file::src/graphician/extraction/languages/parsers/python.py::extract_file` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::extract_file` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_definitions` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/rust.py::_emit_calls_in_body` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_emit_call_expr` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_include` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_namespace` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_class` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_struct` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_bases` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_function` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_handle_declaration` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_type_decl` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_extract_type_spec` (1 edge(s))
