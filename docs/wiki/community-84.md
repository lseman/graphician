# Community 84

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestJoinUsePath | class | tests/test_rust_parser.py | 92-108 |
| _expand_use_paths | function | src/graphician/extraction/languages/parsers/rust.py | 340-370 |
| test_path_is_self | method | tests/test_rust_parser.py | 101-102 |
| _join_use_path | function | src/graphician/extraction/languages/parsers/rust.py | 373-379 |
| test_nested_combined | method | tests/test_rust_parser.py | 107-108 |
| test_no_prefix | method | tests/test_rust_parser.py | 95-96 |
| test_combined | method | tests/test_rust_parser.py | 104-105 |
| test_prefix_only | method | tests/test_rust_parser.py | 98-99 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::strip` (2 edge(s))
- `call::rstrip` (1 edge(s))
- `call::child_by_field_name` (1 edge(s))
- `call::extend` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_text` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/rust.py::extract_file` (1 edge(s))
