# Community 170

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| audit | function | evaluate/audit_statement_query.py | 18-79 |
| benchmark | function | evaluate/benchmark_statement_slices.py | 12-39 |
| _hash | function | src/graphician/interfaces/cli/__init__.py | 1293-1296 |
| getfile | function | - | - |
| check | function | evaluate/check_statement_slice_paths.py | 305-365 |
| assignment | function | evaluate/check_statement_slice_paths.py | 244-245 |
| hashlib | module | . | 1-1 |
| verify_reference | function | evaluate/check_statement_slice_paths.py | 242-302 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::hexdigest` (14 edge(s))
- `call::encode` (6 edge(s))
- `call::append` (4 edge(s))
- `stub::import::hashlib::sha256` (4 edge(s))
- `stub::import::json::dumps` (3 edge(s))
- `stub::import::pathlib::Path` (3 edge(s))
- `stub::rust::fs` (3 edge(s))
- `call::items` (2 edge(s))
- `call::write_text` (2 edge(s))
- `call::mkdir` (2 edge(s))
- `call::get` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `stub::python::ValueError` (2 edge(s))
- `file::evaluate/check_statement_slice_paths.py::execute` (2 edge(s))
- `file::evaluate/check_statement_slice_paths.py::render` (2 edge(s))

### Incoming

- `file::evaluate/audit_statement_query.py` (1 edge(s))
- `file::evaluate/benchmark_statement_slices.py` (1 edge(s))
- `file::evaluate/audit_statement_slice_coverage.py::main` (1 edge(s))
- `file::evaluate/benchmark_source_context.py::benchmark` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py` (1 edge(s))
