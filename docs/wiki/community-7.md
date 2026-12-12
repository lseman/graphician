# Community 7

## Overview

- **Size**: 32 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| text | function | graphician-native/src/extractors/mod.rs | 18-20 |
| extract_imports | function | graphician-native/src/extractors/go.rs | 304-347 |
| test_simple_function | function | graphician-native/src/lib.rs | 1670-1674 |
| walk_scope | function | graphician-native/src/lib.rs | 648-728 |
| extract_name | function | graphician-native/src/lib.rs | 25-36 |
| is_typeddict_class | function | graphician-native/src/lib.rs | 77-87 |
| is_protocol_class | function | graphician-native/src/lib.rs | 65-75 |
| python_call_shadowed_bindings | function | graphician-native/src/lib.rs | 545-573 |
| Option | class | <rust-stdlib:Option> | 0-0 |
| is_typevar_definition | function | graphician-native/src/lib.rs | 89-112 |
| is_empty | method | src/graphician/interfaces/cli/response/temporal.py | 47-53 |
| extract_decorators | function | graphician-native/src/lib.rs | 160-182 |
| emit_calls | function | graphician-native/src/lib.rs | 575-646 |
| node_text_str | function | graphician-native/src/lib.rs | 21-23 |
| test_imports | function | graphician-native/src/lib.rs | 1685-1694 |
| node_text | function | graphician-native/src/lib.rs | 13-19 |
| extract_python | function | graphician-native/src/lib.rs | 937-994 |
| emit_imports | function | graphician-native/src/lib.rs | 480-543 |
| emit_calls | function | graphician-native/src/extractors/go.rs | 369-411 |
| handle_function | function | graphician-native/src/lib.rs | 848-935 |
| test_class | function | graphician-native/src/lib.rs | 1677-1682 |
| child_by_field | function | graphician-native/src/lib.rs | 38-40 |
| python_base_reference | function | graphician-native/src/lib.rs | 42-63 |
| extract_go_file | function | graphician-native/src/extractors/go.rs | 13-301 |
| rust_scope | function | graphician-native/src/extractors/rust.rs | 604-647 |
| extract_decorator_name | function | graphician-native/src/lib.rs | 116-158 |
| extract_go_receiver | function | graphician-native/src/extractors/go.rs | 350-366 |
| Iterator | class | <rust-stdlib:Iterator> | 0-0 |
| extract_python_file | function | graphician-native/src/lib.rs | 998-1058 |
| handle_class | function | graphician-native/src/lib.rs | 730-846 |

## Execution Flows

- **flow::file::graphician-native/src/lib.rs::handle_class** (criticality: 0.90, depth: 4)
- **flow::file::graphician-native/src/lib.rs::handle_function** (criticality: 0.90, depth: 4)
- **flow::file::graphician-native/src/extractors/go.rs::emit_calls** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/extractors/go.rs::extract_go_file** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/lib.rs::emit_calls** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/lib.rs::emit_imports** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/lib.rs::extract_python_file** (criticality: 0.85, depth: 5)
- **flow::file::graphician-native/src/lib.rs::tests::test_class** (criticality: 0.65, depth: 5)
- **flow::file::graphician-native/src/lib.rs::tests::test_imports** (criticality: 0.65, depth: 5)
- **flow::file::graphician-native/src/lib.rs::tests::test_simple_function** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `call::walk` (23 edge(s))
- `call::kind` (22 edge(s))
- `call::child_by_field_name` (17 edge(s))
- `call::children` (17 edge(s))
- `stub::rust::Vec` (15 edge(s))
- `stub::rust::String` (13 edge(s))
- `call::parent` (7 edge(s))
- `call::named_children` (6 edge(s))
- `call::iter` (6 edge(s))
- `stub::rust::Arc` (6 edge(s))
- `file::src/graphician/persistence/store.py::EdgeIdentity::to_string` (5 edge(s))
- `stub::rust::Path` (5 edge(s))
- `call::trim` (4 edge(s))
- `call::into_owned` (4 edge(s))
- `call::next` (4 edge(s))

### Incoming

- `file::graphician-native/src/extractors/javascript.rs::emit_class` (4 edge(s))
- `file::graphician-native/src/extractors/rust.rs::extract_rust_file` (4 edge(s))
- `file::graphician-native/src/extractors/rust.rs::extract_macros` (4 edge(s))
- `file::graphician-native/src/extractors/cpp.rs::extract_cpp_file` (3 edge(s))
- `file::graphician-native/src/extractors/cpp.rs::walk_scope` (3 edge(s))
- `file::graphician-native/src/extractors/java.rs::extract_java_file` (3 edge(s))
- `file::graphician-native/src/extractors/typescript.rs::emit_scope` (3 edge(s))
- `file::graphician-native/src/extractors/cpp.rs::emit_calls` (2 edge(s))
- `file::graphician-native/src/extractors/java.rs::emit_heritage` (2 edge(s))
- `file::graphician-native/src/extractors/java.rs::emit_calls` (2 edge(s))
- `file::graphician-native/src/extractors/javascript.rs::emit_calls` (2 edge(s))
- `file::graphician-native/src/extractors/javascript_bindings.rs::bound_names` (2 edge(s))
- `file::graphician-native/src/extractors/javascript_bindings.rs::scope_bindings` (2 edge(s))
- `file::graphician-native/src/extractors/javascript_bindings.rs::scope_reassignments` (2 edge(s))
- `file::graphician-native/src/extractors/javascript_bindings.rs::leading_comments` (2 edge(s))
