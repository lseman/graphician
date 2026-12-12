# Community 178

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| should_suppress_call_placeholder | function | graphician-native/src/lib.rs | 313-413 |
| should_suppress_rust_std | function | graphician-native/src/lib.rs | 1751-1755 |
| should_suppress | function | graphician-native/src/lib.rs | 421-423 |
| suppression_keeps_project_calls_for_resolution | function | graphician-native/src/lib.rs | 1789-1797 |
| strict_external_names_are_suppressed | function | graphician-native/src/lib.rs | 1783-1786 |
| generic_project_names_are_not_suppressed | function | graphician-native/src/lib.rs | 1774-1780 |
| should_suppress_tree_sitter_api | function | graphician-native/src/lib.rs | 1758-1763 |
| should_not_suppress_project_functions | function | graphician-native/src/lib.rs | 1766-1771 |
| should_suppress_python_builtins | function | graphician-native/src/lib.rs | 1742-1748 |

## Execution Flows

- **flow::file::graphician-native/src/lib.rs::tests::generic_project_names_are_not_suppressed** (criticality: 0.65, depth: 3)
- **flow::file::graphician-native/src/lib.rs::tests::strict_external_names_are_suppressed** (criticality: 0.65, depth: 3)
- **flow::file::graphician-native/src/lib.rs::tests::suppression_keeps_project_calls_for_resolution** (criticality: 0.65, depth: 3)
- **flow::file::graphician-native/src/lib.rs::tests::should_not_suppress_project_functions** (criticality: 0.55, depth: 2)
- **flow::file::graphician-native/src/lib.rs::tests::should_suppress_python_builtins** (criticality: 0.55, depth: 2)
- **flow::file::graphician-native/src/lib.rs::tests::should_suppress_rust_std** (criticality: 0.55, depth: 2)
- **flow::file::graphician-native/src/lib.rs::tests::should_suppress_tree_sitter_api** (criticality: 0.55, depth: 2)

## Dependencies

### Outgoing

- `call::to_ascii_lowercase` (1 edge(s))
- `call::trim` (1 edge(s))
- `stub::rust::Vec` (1 edge(s))
