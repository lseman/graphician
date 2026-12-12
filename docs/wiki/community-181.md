# Community 181

## Overview

- **Size**: 15 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| __init__ | method | src/graphician/interfaces/transport/mcp.py | 70-75 |
| index_node | method | src/graphician/analysis/semsearch.py | 44-50 |
| test_semantic_index_covers_uninitialized_index_batch_search_and_clear | function | tests/test_analysis_contracts.py | 157-174 |
| semantic_search | function | src/graphician/analysis/semsearch.py | 116-144 |
| EmbeddingIndex | class | src/graphician/analysis/semsearch.py | 20-113 |
| SentenceTransformer | function | - | - |
| embedding-query-compatibility | section | doc::/home/seman/logician/ecosystem/graphician/README.md | 501-501 |
| initialize | method | src/graphician/analysis/semsearch.py | 33-42 |
| _Model | class | tests/test_analysis_contracts.py | 150-154 |
| sentence_transformers | module | . | 1-1 |
| _cosine_similarity | function | src/graphician/analysis/semsearch.py | 147-156 |
| clear | method | src/graphician/analysis/semsearch.py | 110-113 |
| index_graph | method | src/graphician/analysis/semsearch.py | 52-85 |
| search | method | src/graphician/analysis/semsearch.py | 87-108 |

## Execution Flows

- **flow::file::tests/test_analysis_contracts.py::test_semantic_index_covers_uninitialized_index_batch_search_and_clear** (criticality: 0.65, depth: 4)
- **flow::file::src/graphician/analysis/semsearch.py::EmbeddingIndex::initialize** (criticality: 0.55, depth: 1)

## Dependencies

### Outgoing

- `call::tolist` (3 edge(s))
- `call::encode` (3 edge(s))
- `stub::python::list` (3 edge(s))
- `call::append` (2 edge(s))
- `stub::rust::tracing` (2 edge(s))
- `call::clear` (2 edge(s))
- `file::tests/test_analysis_contracts.py::_graph` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/core/id.py::NodeId` (1 edge(s))
- `call::warning` (1 edge(s))
- `stub::import::math::sqrt` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `call::sort` (1 edge(s))
- `call::items` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/embeddings/__init__.py::build_local_embeddings` (1 edge(s))
