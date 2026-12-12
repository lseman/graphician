# Community 347

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _partial_ratio | function | src/graphician/analysis/search/fuzzy.py | 47-61 |
| _acronym_ratio | function | src/graphician/analysis/search/fuzzy.py | 85-88 |
| test_native_fuzzy_scores_match_python_signals | function | tests/test_native_engine.py | 306-314 |
| _ratio | function | src/graphician/analysis/search/fuzzy.py | 39-44 |
| _token_sort_ratio | function | src/graphician/analysis/search/fuzzy.py | 69-71 |
| _fuzzy_score | function | src/graphician/analysis/search/fuzzy.py | 107-130 |
| _levenshtein | function | src/graphician/analysis/search/fuzzy.py | 9-31 |
| fuzzy_score_matrix | function | - | - |
| _token_set_ratio | function | src/graphician/analysis/search/fuzzy.py | 74-82 |
| _compact | function | src/graphician/analysis/search/fuzzy.py | 34-36 |

## Execution Flows

- **flow::file::tests/test_native_engine.py::test_native_fuzzy_scores_match_python_signals** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `call::join` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `file::src/graphician/analysis/search/fuzzy.py::_sorted_tokens` (2 edge(s))
- `call::split` (1 edge(s))
- `stub::import::pytest::approx` (1 edge(s))
- `file::src/graphician/analysis/search/fuzzy.py::_subsequence_ratio` (1 edge(s))
- `stub::python::dict` (1 edge(s))
- `call::isspace` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/trigram_index.py::_score_tiered` (1 edge(s))
