# Community 148

## Overview

- **Size**: 15 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| update_node | method | src/graphician/persistence/fts.py | 88-94 |
| .fts | module | . | 1-1 |
| search | method | src/graphician/persistence/fts.py | 35-71 |
| FTSIndex | class | src/graphician/persistence/fts.py | 26-121 |
| rebuild | method | src/graphician/persistence/fts.py | 100-107 |
| FTSResult | class | src/graphician/persistence/fts.py | 16-23 |
| optimize | method | src/graphician/persistence/fts.py | 109-111 |
| build_fts5_query | function | src/graphician/persistence/fts.py | 124-148 |
| add_node | method | src/graphician/persistence/fts.py | 81-86 |
| fts_search | method | src/graphician/persistence/store.py | 1301-1336 |
| search_safe | method | src/graphician/persistence/fts.py | 113-121 |
| count | method | src/graphician/persistence/fts.py | 73-79 |
| remove_node | method | src/graphician/persistence/fts.py | 96-98 |
| test_fts_index_supports_crud_safe_search_rebuild_and_optimize | function | tests/test_persistence_contracts.py | 137-170 |

## Execution Flows

- **flow::file::tests/test_persistence_contracts.py::test_fts_index_supports_crud_safe_search_rebuild_and_optimize** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `call::execute` (9 edge(s))
- `call::fetchall` (2 edge(s))
- `call::strip` (2 edge(s))
- `call::append` (2 edge(s))
- `stub::rust::tracing` (1 edge(s))
- `call::join` (1 edge(s))
- `call::upper` (1 edge(s))
- `stub::import::re::sub` (1 edge(s))
- `stub::import::re::split` (1 edge(s))
- `call::fetchone` (1 edge(s))
- `call::close` (1 edge(s))
- `stub::import::sqlite3::connect` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/quality_baseline.py::benchmark_store` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
