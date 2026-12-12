# Community 510

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| is_test_file_path | function | graphician-native/src/lib.rs | 222-276 |
| detects_common_xunit_and_spec_files | function | graphician-native/src/lib.rs | 1714-1723 |
| detects_js_test_files | function | graphician-native/src/lib.rs | 1707-1711 |
| detects_python_test_files | function | graphician-native/src/lib.rs | 1699-1704 |

## Execution Flows

- **flow::file::graphician-native/src/lib.rs::tests::detects_common_xunit_and_spec_files** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/lib.rs::tests::detects_js_test_files** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/lib.rs::tests::detects_python_test_files** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::ends_with` (2 edge(s))
- `call::unwrap_or` (2 edge(s))
- `call::to_ascii_lowercase` (1 edge(s))
- `call::extension` (1 edge(s))
- `call::file_stem` (1 edge(s))
- `stub::rust::Slice` (1 edge(s))
- `stub::rust::Result` (1 edge(s))
- `stub::rust::Vec` (1 edge(s))
- `stub::rust::Cell` (1 edge(s))

### Incoming

- `file::graphician-native/src/lib.rs::extract_python` (1 edge(s))
