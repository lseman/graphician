# Community 569

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| main | function | evaluate/audit_statement_slice_coverage.py | 22-85 |
| get_source_segment | function | - | - |
| walk | function | - | - |
| _pattern_names | function | src/graphician/analysis/python_statement_slice.py | 46-53 |

## Execution Flows

- **flow::file::evaluate/audit_statement_slice_coverage.py::main** (criticality: 0.95, depth: 3)

## Dependencies

### Outgoing

- `call::hexdigest` (5 edge(s))
- `call::decode` (3 edge(s))
- `call::append` (3 edge(s))
- `call::encode` (2 edge(s))
- `call::write_text` (1 edge(s))
- `call::mkdir` (1 edge(s))
- `call::get` (1 edge(s))
- `call::strip` (1 edge(s))
- `call::read` (1 edge(s))
- `call::split` (1 edge(s))
- `call::resolve` (1 edge(s))
- `call::parse_args` (1 edge(s))
- `call::add_argument` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::backward_return_slice` (1 edge(s))
- `stub::import::json::dumps` (1 edge(s))

### Incoming

- `file::evaluate/audit_statement_slice_coverage.py` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::statement_slice` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::try_flow` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::_python_ffi_bindings` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::match_flow` (1 edge(s))
