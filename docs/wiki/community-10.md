# Community 10

## Overview

- **Size**: 41 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| tree_sitter | module | . | 1-1 |
| _extract_typescript | function | src/graphician/extraction/languages/custom_lang.py | 217-220 |
| extract | function | src/graphician/extraction/languages/parsers/go.py | 141-161 |
| test_shared_placeholder_resolves_per_importing_source | function | tests/test_supertype_binding_regressions.py | 40-50 |
| _rust_pyo3_modules | function | src/graphician/extraction/cross_language.py | 54-91 |
| extract_file | function | src/graphician/extraction/languages/parsers/typescript.py | 253-279 |
| test_unique_project_name_does_not_prove_supertype_identity | function | tests/test_supertype_binding_regressions.py | 54-60 |
| test_shared_call_extraction_accepts_typed_and_legacy_caller_ids | function | tests/test_shared_parser_calls.py | 12-19 |
| .parsers.java | module | . | 1-1 |
| extract_file | function | src/graphician/extraction/languages/parsers/javascript.py | 255-271 |
| Parser | function | - | - |
| extract_file | function | src/graphician/extraction/languages/parsers/java.py | 79-97 |
| _resolve_language | function | src/graphician/extraction/languages/custom_lang.py | 169-199 |
| tree_sitter_python | module | . | 1-1 |
| _extract_python_params | function | src/graphician/extraction/data_flow.py | 1666-1692 |
| _is_test_file_path | function | src/graphician/extraction/languages/custom_lang.py | 202-208 |
| build | function | tests/test_supertype_binding_regressions.py | 25-31 |
| test_custom_language_helpers_cover_unknown_grammar_and_test_paths | function | tests/test_dynamic_language_registry_contracts.py | 98-102 |
| test_supertype_reexport_alias_and_edge_evidence_survive | function | tests/test_supertype_binding_regressions.py | 63-78 |
| _extract_custom | function | src/graphician/extraction/languages/custom_lang.py | 53-129 |
| _call_name | function | src/graphician/extraction/languages/custom_lang.py | 160-166 |
| _definition_name | function | src/graphician/extraction/languages/custom_lang.py | 138-145 |
| .parsers.javascript | module | . | 1-1 |
| _cpp_pybind11_modules | function | src/graphician/extraction/cross_language.py | 94-121 |
| _node_text | function | src/graphician/extraction/languages/custom_lang.py | 132-135 |
| .parsers.typescript | module | . | 1-1 |
| language_typescript | function | - | - |
| _import_name | function | src/graphician/extraction/languages/custom_lang.py | 148-157 |
| Language | function | - | - |
| _typescript_js_modules | function | src/graphician/extraction/cross_language.py | 155-199 |
| walk | function | src/graphician/extraction/languages/custom_lang.py | 92-127 |
| language | function | - | - |
| _extract_java | function | src/graphician/extraction/languages/custom_lang.py | 241-244 |
| _make_parser | method | src/graphician/extraction/languages/__init__.py | 156-166 |
| _extract_javascript | function | src/graphician/extraction/languages/custom_lang.py | 223-226 |
| language_tsx | function | - | - |
| extract_file | function | src/graphician/extraction/languages/parsers/go.py | 128-138 |

## Execution Flows

- **flow::file::src/graphician/extraction/languages/parsers/go.py::extract_file** (criticality: 0.85, depth: 6)
- **flow::file::tests/test_dynamic_language_registry_contracts.py::test_custom_language_helpers_cover_unknown_grammar_and_test_paths** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_shared_parser_calls.py::test_shared_call_extraction_accepts_typed_and_legacy_caller_ids** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_supertype_binding_regressions.py::build** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_supertype_binding_regressions.py::test_shared_placeholder_resolves_per_importing_source** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_supertype_binding_regressions.py::test_supertype_reexport_alias_and_edge_evidence_survive** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_supertype_binding_regressions.py::test_unique_project_name_does_not_prove_supertype_identity** (criticality: 0.65, depth: 6)
- **flow::file::src/graphician/extraction/languages/__init__.py::LanguageRegistry::_make_parser** (criticality: 0.55, depth: 1)

## Dependencies

### Outgoing

- `call::child_by_field_name` (11 edge(s))
- `call::decode` (10 edge(s))
- `call::parse` (10 edge(s))
- `call::encode` (6 edge(s))
- `file::graphician-native/src/analysis/core.rs::LcgRng::next` (5 edge(s))
- `call::count` (4 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_parse_quality` (4 edge(s))
- `call::extend` (4 edge(s))
- `call::pop` (4 edge(s))
- `call::read` (4 edge(s))
- `call::resolve` (3 edge(s))
- `file::tests/test_supertype_binding_regressions.py::bases` (3 edge(s))
- `call::add` (3 edge(s))
- `file::src/graphician/core/node.py::Node::new` (3 edge(s))
- `call::strip` (3 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/custom_lang.py::extract_file` (4 edge(s))
- `file::src/graphician/extraction/cross_language.py::_detect_ffi_boundaries` (3 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_python` (3 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_ts` (3 edge(s))
- `file::src/graphician/extraction/languages/parsers/python.py::extract_file` (3 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_rust` (2 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_extract_java` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::extract_file` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/rust.py::extract_file` (2 edge(s))
- `file::tests/test_parser_base.py::TestTypeScriptParser::_make_graph` (1 edge(s))
- `file::tests/test_parser_base.py::TestJavaScriptParser::_make_graph` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_parse_source` (1 edge(s))
- `file::tests/test_parser_base.py::TestJavaParser::_make_graph` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_params` (1 edge(s))
- `file::tests/test_supertype_binding_regressions.py::test_full_build_preserves_distinct_imported_supertypes` (1 edge(s))
