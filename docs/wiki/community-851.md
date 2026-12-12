# Community 851

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| detects_test_names | function | graphician-native/src/lib.rs | 1726-1737 |
| is_test_name | function | graphician-native/src/lib.rs | 280-311 |

## Execution Flows

- **flow::file::graphician-native/src/lib.rs::tests::detects_test_names** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::unwrap_or` (1 edge(s))
- `call::strip_prefix` (1 edge(s))
- `call::starts_camel` (1 edge(s))
- `call::ends_with` (1 edge(s))
- `stub::rust::Option` (1 edge(s))
- `stub::rust::Result` (1 edge(s))
- `stub::rust::Vec` (1 edge(s))
- `stub::rust::Slice` (1 edge(s))

### Incoming

- `file::graphician-native/src/lib.rs::handle_function` (1 edge(s))
