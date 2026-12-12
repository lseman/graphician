# Community 491

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_model_suffix | method | tests/test_refactoring.py | 212-214 |
| is_framework_inherited | function | src/graphician/analysis/refactoring/engine.py | 173-177 |
| test_regular_class | method | tests/test_refactoring.py | 216-218 |
| test_stack_suffix | method | tests/test_refactoring.py | 204-206 |
| test_resource_suffix | method | tests/test_refactoring.py | 208-210 |
| TestIsFrameworkInherited | class | tests/test_refactoring.py | 203-218 |
| ...core.edge | module | . | 1-1 |

## Execution Flows

- **flow::file::tests/test_refactoring.py::TestIsFrameworkInherited::test_model_suffix** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsFrameworkInherited::test_regular_class** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsFrameworkInherited::test_resource_suffix** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsFrameworkInherited::test_stack_suffix** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `file::src/graphician/core/node.py::Node::new` (4 edge(s))
- `call::endswith` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/refactoring/engine.py::find_dead_code` (1 edge(s))
