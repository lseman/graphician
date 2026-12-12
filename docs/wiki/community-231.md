# Community 231

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_numba_acceleration_module_imports_without_numba | function | tests/test_numba_optional.py | 8-31 |
| util.spec_from_file_location | function | - | - |
| importlib.util | module | . | 1-1 |
| util.module_from_spec | function | - | - |
| available | function | src/graphician/_extract/__init__.py | 118-119 |

## Execution Flows

- **flow::file::tests/test_numba_optional.py::test_numba_acceleration_module_imports_without_numba** (criticality: 0.45, depth: 1)

## Dependencies

### Outgoing

- `call::has_numba` (1 edge(s))
- `call::exec_module` (1 edge(s))
- `call::setattr` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))

### Incoming

- `file::src/graphician/_extract/__init__.py` (2 edge(s))
