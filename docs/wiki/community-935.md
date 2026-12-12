# Community 935

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_test_module | method | tests/test_refactoring.py | 194-196 |
| test_regular_file | method | tests/test_refactoring.py | 198-200 |
| test_unit_test | method | tests/test_refactoring.py | 186-188 |
| test_spec_file | method | tests/test_refactoring.py | 190-192 |
| is_test_file | function | src/graphician/analysis/refactoring/engine.py | 180-186 |
| TestIsTestFile | class | tests/test_refactoring.py | 185-200 |

## Execution Flows

- **flow::file::tests/test_refactoring.py::TestIsTestFile::test_regular_file** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsTestFile::test_spec_file** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsTestFile::test_test_module** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsTestFile::test_unit_test** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `call::with_source` (4 edge(s))
- `file::src/graphician/core/node.py::Node::new` (4 edge(s))
- `call::lower` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/refactoring/engine.py::find_dead_code` (1 edge(s))
