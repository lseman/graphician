# Community 131

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_test_name | function | src/graphician/extraction/languages/parsers/base.py | 86-89 |
| test_test_prefix_lowercase | method | tests/test_parser_base.py | 86-87 |
| TestIsTestName | class | tests/test_parser_base.py | 71-87 |
| test_test_prefix | method | tests/test_parser_base.py | 74-75 |
| test_test_suffix | method | tests/test_parser_base.py | 77-78 |
| test_dunder_test | method | tests/test_parser_base.py | 80-81 |
| test_non_test | method | tests/test_parser_base.py | 83-84 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::startswith` (2 edge(s))
- `call::lower` (1 edge(s))
- `call::endswith` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/python.py::_handle_function` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/python.py::extract_file` (1 edge(s))
