# Community 130

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_classify_default | method | tests/test_analysis_new.py | 238-239 |
| task_aware_search | function | src/graphician/analysis/search/search.py | 118-183 |
| classify | method | src/graphician/analysis/search/types.py | 23-53 |
| SearchIntent | class | src/graphician/analysis/search/types.py | 12-53 |
| TestSearchIntent | class | tests/test_analysis_new.py | 231-239 |
| test_classify_debug | method | tests/test_analysis_new.py | 232-233 |
| test_classify_lookup | method | tests/test_analysis_new.py | 235-236 |
| Enum | class | . | 1-1 |
| TestTaskAwareSearch | class | tests/test_analysis_new.py | 222-228 |
| test_classifies_and_ranks | method | tests/test_analysis_new.py | 223-228 |

## Execution Flows

- **flow::file::tests/test_analysis_new.py::TestTaskAwareSearch::test_classifies_and_ranks** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::sort` (1 edge(s))
- `call::split` (1 edge(s))
- `call::strip` (1 edge(s))
- `file::src/graphician/analysis/search/types.py::SearchHit` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/analysis/search/trigram_index.py::_score_tiered` (1 edge(s))
- `call::lower` (1 edge(s))
- `file::tests/test_analysis_new.py::_make_graph` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/search.py::hybrid_search` (3 edge(s))
