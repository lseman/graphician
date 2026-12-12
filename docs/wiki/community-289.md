# Community 289

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| code_features | function | src/graphician/persistence/embeddings/local.py | 203-246 |
| _rebuild_local_embeddings_for_ids | method | src/graphician/persistence/store.py | 656-689 |
| _fetch_embeddable_nodes | method | src/graphician/persistence/store.py | 1792-1801 |
| push_signed_hashed_feature | function | src/graphician/persistence/embeddings/local.py | 304-310 |
| singularize_token | function | src/graphician/persistence/embeddings/local.py | 114-118 |
| stable_hash64 | function | src/graphician/persistence/embeddings/local.py | 313-319 |
| code_stem | function | src/graphician/persistence/embeddings/local.py | 181-188 |
| refresh_embeddings | method | src/graphician/persistence/store.py | 1034-1038 |
| rebuild_embeddings | method | src/graphician/persistence/store.py | 1681-1722 |
| semantic_embedding | function | src/graphician/persistence/embeddings/local.py | 34-75 |
| embedding_source_text | function | src/graphician/persistence/embeddings/local.py | 13-31 |
| test_hash_embeddings_keep_automatic_local_query_encoding | function | tests/test_embedding_search_regressions.py | 25-31 |
| semantic_tokens | function | src/graphician/persistence/embeddings/local.py | 78-100 |

## Execution Flows

- **flow::file::src/graphician/persistence/store.py::GraphStore::rebuild_embeddings** (criticality: 0.85, depth: 3)
- **flow::file::tests/test_embedding_search_regressions.py::test_hash_embeddings_keep_automatic_local_query_encoding** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `stub::python::list` (5 edge(s))
- `call::execute` (4 edge(s))
- `call::join` (3 edge(s))
- `call::executemany` (2 edge(s))
- `call::fetchall` (2 edge(s))
- `file::src/graphician/persistence/embeddings/local.py::encode_embedding` (2 edge(s))
- `call::endswith` (2 edge(s))
- `call::isalpha` (2 edge(s))
- `call::islower` (2 edge(s))
- `call::isupper` (2 edge(s))
- `call::encode` (1 edge(s))
- `call::fetchone` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::get_embedding_stats` (1 edge(s))
- `file::src/graphician/persistence/embeddings/local.py::normalize_vector` (1 edge(s))
- `file::src/graphician/persistence/embeddings/local.py::semantic_concepts` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/store.py::GraphStore::rebuild_external_embeddings` (2 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::save_graph_incremental` (1 edge(s))
- `file::src/graphician/persistence/delta.py::apply_delta` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::semantic_search` (1 edge(s))
