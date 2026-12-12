# Community 497

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| dedent | function | - | - |
| documentation | function | evaluate/experiment_documentation_ranking.py | 24-35 |
| _python_ffi_bindings | function | src/graphician/extraction/cross_language.py | 126-149 |
| get_docstring | function | - | - |
| parse | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::endswith` (1 edge(s))
- `call::get` (1 edge(s))
- `call::add` (1 edge(s))
- `call::split` (1 edge(s))
- `stub::import::ast::walk` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/python_statement_slice.py::statement_slice` (2 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::DocumentationIndex::__init__` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::_detect_ffi_boundaries` (1 edge(s))
