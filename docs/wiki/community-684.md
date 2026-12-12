# Community 684

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestIsEntryPoint | class | tests/test_refactoring.py | 154-182 |
| test_methods_not_entry | method | tests/test_refactoring.py | 177-182 |
| test_main | method | tests/test_refactoring.py | 155-163 |
| test_not_entry | method | tests/test_refactoring.py | 173-175 |
| is_entry_point | function | src/graphician/analysis/refactoring/engine.py | 142-170 |
| test_suffix_patterns | method | tests/test_refactoring.py | 165-171 |

## Execution Flows

- **flow::file::tests/test_refactoring.py::TestIsEntryPoint::test_main** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsEntryPoint::test_methods_not_entry** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsEntryPoint::test_not_entry** (criticality: 0.35, depth: 1)
- **flow::file::tests/test_refactoring.py::TestIsEntryPoint::test_suffix_patterns** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `file::src/graphician/core/node.py::Node::new` (4 edge(s))
- `call::lower` (2 edge(s))
- `call::startswith` (1 edge(s))
- `call::endswith` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/refactoring/engine.py::find_dead_code` (1 edge(s))
