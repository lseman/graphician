# Community 546

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| source_text_retains_single_line_definitions | function | graphician-native/src/lib.rs | 1653-1659 |
| truncated_source_text | function | graphician-native/src/lib.rs | 453-477 |

## Execution Flows

- **flow::file::graphician-native/src/lib.rs::tests::source_text_retains_single_line_definitions** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::min` (2 edge(s))
- `file::src/graphician/persistence/store.py::EdgeIdentity::to_string` (1 edge(s))
- `call::is_char_boundary` (1 edge(s))
- `stub::rust::String` (1 edge(s))
- `stub::rust::Vec` (1 edge(s))
- `stub::rust::Path` (1 edge(s))
- `stub::rust::Iterator` (1 edge(s))

### Incoming

- `file::graphician-native/src/lib.rs::handle_class` (1 edge(s))
- `file::graphician-native/src/lib.rs::handle_function` (1 edge(s))
