# Community 1203

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| get_embedding_stats | method | src/graphician/persistence/store.py | 1248-1255 |
| embedding_stats | method | src/graphician/persistence/store.py | 1257-1259 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::fetchone` (1 edge(s))
- `call::execute` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/quality_baseline.py::benchmark_store` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/token_benchmark.py::_check_embeddings` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::rebuild_embeddings` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::rebuild_external_embeddings` (1 edge(s))
- `file::src/graphician/evaluation.py::_build_performance` (1 edge(s))
