# Community 282

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| RuntimeError | class | . | 1-1 |
| RebuildRequiredError | class | src/graphician/extraction/incremental.py | 93-94 |
| ReferenceLimitError | class | evaluate/check_statement_slice_paths.py | 26-27 |
| _validate_existing_schema | method | src/graphician/persistence/store.py | 149-163 |
| IncompatibleDatabaseError | class | src/graphician/persistence/store.py | 59-60 |
| _WorkBudget | class | evaluate/check_statement_slice_paths.py | 31-37 |
| tick | method | evaluate/check_statement_slice_paths.py | 34-37 |
| DeltaMismatchError | class | src/graphician/persistence/delta.py | 21-22 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::issubset` (1 edge(s))
- `call::execute` (1 edge(s))
- `call::fetchone` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/incremental.py::graph_delta` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::__init__` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::execute` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::check` (1 edge(s))
- `file::src/graphician/persistence/delta.py::apply_delta` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_require_id` (1 edge(s))
- `file::src/graphician/persistence/delta.py::_delete_edge` (1 edge(s))
