# Community 642

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| BM25Baseline | class | src/graphician/evaluation_bm25.py | 22-67 |
| test_bm25_tokenization_paths_and_corpus_are_explicit | function | tests/test_bm25_evaluation.py | 29-43 |
| test_bm25_normalizes_length_and_saturates_repetition | function | tests/test_bm25_evaluation.py | 9-17 |
| search | method | src/graphician/evaluation_bm25.py | 52-67 |
| __init__ | method | src/graphician/evaluation_bm25.py | 36-50 |
| test_bm25_rare_terms_beat_frequent_common_terms | function | tests/test_bm25_evaluation.py | 20-26 |
| _terms | function | src/graphician/evaluation_bm25.py | 11-19 |
| graphician.evaluation_bm25 | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/evaluation_bm25.py::BM25Baseline::__init__** (criticality: 0.85, depth: 2)
- **flow::file::tests/test_bm25_evaluation.py::test_bm25_normalizes_length_and_saturates_repetition** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_bm25_evaluation.py::test_bm25_rare_terms_beat_frequent_common_terms** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_bm25_evaluation.py::test_bm25_tokenization_paths_and_corpus_are_explicit** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `call::write_text` (5 edge(s))
- `stub::python::list` (2 edge(s))
- `stub::import::collections::defaultdict` (2 edge(s))
- `call::values` (2 edge(s))
- `call::get` (1 edge(s))
- `stub::import::math::log1p` (1 edge(s))
- `call::append` (1 edge(s))
- `call::items` (1 edge(s))
- `call::read_text` (1 edge(s))
- `call::as_posix` (1 edge(s))
- `call::relative_to` (1 edge(s))
- `stub::import::collections::Counter` (1 edge(s))
- `call::casefold` (1 edge(s))
- `stub::import::re::findall` (1 edge(s))
- `stub::import::re::sub` (1 edge(s))

### Incoming

- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (2 edge(s))
