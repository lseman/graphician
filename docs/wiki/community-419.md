# Community 419

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| estimate_graph_tokens | function | src/graphician/interfaces/cli/response/token_benchmark.py | 238-297 |
| approx_tokens | function | src/graphician/interfaces/cli/response/token_benchmark.py | 358-360 |
| _search_hits | function | src/graphician/interfaces/cli/response/token_benchmark.py | 184-201 |
| _fuzzy_search | function | src/graphician/interfaces/cli/response/token_benchmark.py | 204-235 |
| compute_naive_tokens | function | src/graphician/interfaces/cli/response/token_benchmark.py | 300-323 |
| run_token_benchmark | function | src/graphician/interfaces/cli/response/token_benchmark.py | 31-97 |
| ....analysis.search | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/token_benchmark.py::run_token_benchmark** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::lower` (3 edge(s))
- `call::nodes` (2 edge(s))
- `call::get` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::append` (2 edge(s))
- `call::startswith` (2 edge(s))
- `call::node` (1 edge(s))
- `call::in_neighbors` (1 edge(s))
- `call::out_neighbors` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/token_benchmark.py::_ids_match` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
- `call::sort` (1 edge(s))
- `call::split` (1 edge(s))
- `call::read_text` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/token_benchmark.py::_walk_directory` (1 edge(s))
