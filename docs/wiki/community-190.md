# Community 190

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _is_test_file_path | function | src/graphician/analysis/search/fusion.py | 321-331 |
| _apply_noise_penalty | function | src/graphician/analysis/search/fusion.py | 234-270 |
| graphician.analysis.search.fusion | module | . | 1-1 |
| test_test_path_conventions | function | tests/test_source_ranking_preferences.py | 55-56 |
| test_production_names_do_not_accidentally_trigger_test_penalties | function | tests/test_source_ranking_preferences.py | 63-64 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::split` (2 edge(s))
- `call::lower` (2 edge(s))
- `call::replace` (2 edge(s))
- `call::startswith` (1 edge(s))
- `call::append` (1 edge(s))
- `call::endswith` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/fusion.py::fts_ranked_search` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
