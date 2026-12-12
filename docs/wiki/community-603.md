# Community 603

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extract_data_flow | function | graphician-native/src/lib.rs | 1214-1260 |
| format_qn_to_id | function | graphician-native/src/lib.rs | 1442-1449 |
| extract_return_flow | function | graphician-native/src/lib.rs | 1365-1423 |
| extract_assignments | function | graphician-native/src/lib.rs | 1263-1322 |
| parse_assignment | function | graphician-native/src/lib.rs | 1327-1362 |

## Execution Flows

- **flow::file::graphician-native/src/lib.rs::extract_data_flow** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::trim` (6 edge(s))
- `stub::rust::Vec` (4 edge(s))
- `stub::rust::Iterator` (4 edge(s))
- `call::iter` (3 edge(s))
- `stub::rust::String` (3 edge(s))
- `stub::rust::Slice` (3 edge(s))
- `call::set_item` (2 edge(s))
- `call::as_str` (2 edge(s))
- `stub::rust::Arc` (2 edge(s))
- `call::into` (1 edge(s))
- `call::unbind` (1 edge(s))
- `call::into_any` (1 edge(s))
- `call::map_err` (1 edge(s))
- `file::graphician-native/src/lib.rs::extract_params` (1 edge(s))
- `stub::rust::tokio_stream` (1 edge(s))
