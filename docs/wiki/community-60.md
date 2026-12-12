# Community 60

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| MockChild | class | tests/test_parser_base.py | 38-40 |
| __init__ | method | tests/test_parser_base.py | 52-56 |
| TestExtractDecorators | class | tests/test_parser_base.py | 34-68 |
| MockChild | class | tests/test_parser_base.py | 46-49 |
| _MockNode | class | tests/test_parser_base.py | 23-27 |
| MockGrandChild | class | tests/test_parser_base.py | 51-59 |
| text | method | tests/test_parser_base.py | 58-59 |
| test_decorator_node | method | tests/test_parser_base.py | 44-68 |
| test_no_decorators | method | tests/test_parser_base.py | 37-42 |

## Execution Flows

- **flow::file::tests/test_parser_base.py::TestExtractDecorators::test_decorator_node** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_parser_base.py::TestExtractDecorators::test_no_decorators** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `file::src/graphician/extraction/languages/parsers/base.py::_extract_decorators` (2 edge(s))
- `stub::python::list` (1 edge(s))
