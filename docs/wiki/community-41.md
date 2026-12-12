# Community 41

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _require_httpx | function | src/graphician/persistence/embeddings/__init__.py | 254-262 |
| cmd_embed_external | function | src/graphician/interfaces/cli/__init__.py | 1172-1191 |
| build_external_embeddings | function | src/graphician/persistence/embeddings/__init__.py | 167-199 |
| _embed_batch | function | src/graphician/persistence/embeddings/__init__.py | 202-251 |
| rebuild_external_embeddings | method | src/graphician/persistence/store.py | 1724-1790 |
| test_batch_external_embeddings_and_provider_errors | function | tests/test_persistence_contracts.py | 247-265 |
| embeddable_texts | function | src/graphician/persistence/embeddings/__init__.py | 63-68 |
| httpx | module | . | 1-1 |
| test_single_external_embedding_providers_and_empty_input | function | tests/test_persistence_contracts.py | 221-244 |
| external_embedding_from_config | function | src/graphician/persistence/embeddings/__init__.py | 71-140 |
| getenv | function | - | - |
| build_local_embeddings | function | src/graphician/persistence/embeddings/__init__.py | 150-164 |
| ExternalEmbeddingConfig | class | src/graphician/persistence/embeddings/__init__.py | 20-36 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_embed_external** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/persistence/store.py::GraphStore::rebuild_external_embeddings** (criticality: 0.85, depth: 3)
- **flow::file::tests/test_persistence_contracts.py::test_batch_external_embeddings_and_provider_errors** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_persistence_contracts.py::test_single_external_embedding_providers_and_empty_input** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `call::rstrip` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `stub::python::ValueError` (3 edge(s))
- `stub::python::RuntimeError` (2 edge(s))
- `stub::rust::reqwest` (2 edge(s))
- `call::json` (2 edge(s))
- `call::raise_for_status` (2 edge(s))
- `call::post` (2 edge(s))
- `call::get` (2 edge(s))
- `call::with_source_text` (2 edge(s))
- `call::setattr` (2 edge(s))
- `call::save_embeddings` (1 edge(s))
- `call::load_graph` (1 edge(s))
- `call::removesuffix` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_load_store` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::cmd_embed` (1 edge(s))
- `file::tests/test_persistence_contracts.py` (1 edge(s))
