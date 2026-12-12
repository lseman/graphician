# Community 196

## Overview

- **Size**: 61 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| emit_macro_calls | function | graphician-native/src/extractors/rust.rs | 713-767 |
| exported_locals | function | graphician-native/src/extractors/javascript_bindings.rs | 273-275 |
| declaration_import | function | graphician-native/src/extractors/javascript_bindings.rs | 94-139 |
| emit_class | function | graphician-native/src/extractors/typescript.rs | 204-270 |
| emit_calls | function | graphician-native/src/extractors/typescript.rs | 729-736 |
| exported_local_bindings | function | graphician-native/src/extractors/javascript_bindings.rs | 281-321 |
| walk_scope | function | graphician-native/src/extractors/java.rs | 115-305 |
| emit_type_alias | function | graphician-native/src/extractors/typescript.rs | 312-353 |
| binding_properties | function | graphician-native/src/extractors/typescript.rs | 97-133 |
| walk_scope | function | graphician-native/src/extractors/cpp.rs | 104-306 |
| scope_bindings | function | graphician-native/src/extractors/javascript_bindings.rs | 141-198 |
| statement_type_import | function | graphician-native/src/extractors/javascript_bindings.rs | 42-47 |
| scope_source | function | graphician-native/src/extractors/javascript.rs | 99-106 |
| emit_scope | function | graphician-native/src/extractors/typescript.rs | 738-885 |
| emit_callable | function | graphician-native/src/extractors/typescript.rs | 508-544 |
| emit_calls | function | graphician-native/src/extractors/cpp.rs | 330-389 |
| emit_fn | function | graphician-native/src/extractors/typescript.rs | 394-441 |
| emit_method | function | graphician-native/src/extractors/javascript.rs | 292-360 |
| extract_java_file | function | graphician-native/src/extractors/java.rs | 13-113 |
| implicit_exports | function | graphician-native/src/extractors/typescript.rs | 90-95 |
| exported_names | function | graphician-native/src/extractors/javascript_bindings.rs | 200-237 |
| heritage_reference | function | graphician-native/src/extractors/typescript.rs | 135-147 |
| result_to_dict | function | graphician-native/src/extractors/mod.rs | 38-91 |
| emit_heritage | function | graphician-native/src/extractors/typescript.rs | 149-202 |
| statement_import | function | graphician-native/src/extractors/javascript_bindings.rs | 38-40 |
| emit_lexical | function | graphician-native/src/extractors/typescript.rs | 546-575 |
| exported_type_locals | function | graphician-native/src/extractors/javascript_bindings.rs | 277-279 |
| to_string | method | src/graphician/persistence/store.py | 70-71 |
| parse_quality_properties | function | graphician-native/src/lib.rs | 425-450 |
| emit_calls | function | graphician-native/src/extractors/javascript.rs | 539-727 |
| emit_calls | function | graphician-native/src/extractors/java.rs | 350-390 |
| extract_rust_file | function | graphician-native/src/extractors/rust.rs | 14-350 |
| literal | function | graphician-native/src/extractors/javascript_bindings.rs | 7-13 |
| extract_cpp_file | function | graphician-native/src/extractors/cpp.rs | 12-102 |
| statement_bindings | function | graphician-native/src/extractors/javascript_bindings.rs | 49-92 |
| EdgeIdentity | class | src/graphician/persistence/store.py | 64-71 |
| emit_import | function | graphician-native/src/extractors/typescript.rs | 577-647 |
| emit_class | function | graphician-native/src/extractors/javascript.rs | 108-223 |
| emit_heritage | function | graphician-native/src/extractors/java.rs | 307-340 |
| emit_assigned_function | function | graphician-native/src/extractors/javascript.rs | 433-502 |
| extract_macros | function | graphician-native/src/extractors/rust.rs | 470-526 |
| emit_interface | function | graphician-native/src/extractors/typescript.rs | 272-310 |
| scope_reassignments | function | graphician-native/src/extractors/javascript_bindings.rs | 239-271 |
| emit_assignment | function | graphician-native/src/extractors/javascript.rs | 394-431 |
| emit_calls | function | graphician-native/src/extractors/rust.rs | 649-709 |
| emit_enum | function | graphician-native/src/extractors/typescript.rs | 355-392 |
| emit_fn | function | graphician-native/src/extractors/javascript.rs | 225-290 |
| emit_namespace | function | graphician-native/src/extractors/typescript.rs | 649-727 |
| extract_typescript_file | function | graphician-native/src/extractors/typescript.rs | 17-88 |
| extract_javascript_file | function | graphician-native/src/extractors/javascript.rs | 17-97 |

*... and 11 more members.*

## Execution Flows

- **flow::file::graphician-native/src/extractors/cpp.rs::emit_calls** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/cpp.rs::extract_cpp_file** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/java.rs::emit_calls** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/java.rs::emit_heritage** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/java.rs::extract_java_file** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/javascript.rs::emit_assigned_function** (criticality: 0.85, depth: 5)
- **flow::file::graphician-native/src/extractors/javascript.rs::emit_assignment** (criticality: 0.85, depth: 6)
- **flow::file::graphician-native/src/extractors/javascript.rs::emit_calls** (criticality: 0.85, depth: 4)
- **flow::file::graphician-native/src/extractors/javascript.rs::emit_class** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/javascript.rs::emit_fn** (criticality: 0.85, depth: 5)

## Dependencies

### Outgoing

- `call::kind` (52 edge(s))
- `call::child_by_field_name` (46 edge(s))
- `stub::rust::Vec` (43 edge(s))
- `stub::rust::String` (38 edge(s))
- `file::graphician-native/src/extractors/mod.rs::text` (35 edge(s))
- `stub::rust::Arc` (26 edge(s))
- `call::walk` (21 edge(s))
- `call::start_position` (21 edge(s))
- `call::any` (20 edge(s))
- `stub::rust::Iterator` (19 edge(s))
- `call::end_position` (17 edge(s))
- `call::iter` (17 edge(s))
- `call::unwrap_or_else` (15 edge(s))
- `call::children` (14 edge(s))
- `stub::rust::Option` (14 edge(s))

### Incoming

- `file::graphician-native/src/extractors/go.rs::extract_go_file` (2 edge(s))
- `file::graphician-native/src/lib.rs::extract_python` (2 edge(s))
- `file::graphician-native/src/analysis/trigram.rs::tests::trigrams_extract_correctly` (1 edge(s))
- `file::graphician-native/src/analysis/trigram.rs::tests::trigram_candidates_intersects` (1 edge(s))
- `file::graphician-native/src/extractors/go.rs::extract_imports` (1 edge(s))
- `file::graphician-native/src/lib.rs::emit_imports` (1 edge(s))
- `file::graphician-native/src/lib.rs::handle_class` (1 edge(s))
- `file::graphician-native/src/lib.rs::tests::source_text_retains_single_line_definitions` (1 edge(s))
- `file::tests/test_persistence_contracts.py::test_store_helpers_and_payload_round_trip_preserve_graph_contract` (1 edge(s))
