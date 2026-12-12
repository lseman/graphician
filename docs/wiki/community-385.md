# Community 385

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _query_param | function | src/graphician/interfaces/cli/serve.py | 95-101 |
| test_browser_search_query_round_trips_utf8_and_reserved_characters | function | tests/test_explorer_search.py | 14-16 |
| test_pagination_parameters_are_nonnegative | function | tests/test_explorer_search.py | 27-28 |
| test_query_parameters_preserve_first_value_and_empty_values | function | tests/test_explorer_search.py | 19-23 |
| urlencode | function | - | - |
| _query_usize | function | src/graphician/interfaces/cli/serve.py | 104-112 |

## Execution Flows

- **flow::file::tests/test_explorer_search.py::test_pagination_parameters_are_nonnegative** (criticality: 0.45, depth: 3)
- **flow::file::tests/test_explorer_search.py::test_browser_search_query_round_trips_utf8_and_reserved_characters** (criticality: 0.39, depth: 2)
- **flow::file::tests/test_explorer_search.py::test_query_parameters_preserve_first_value_and_empty_values** (criticality: 0.31, depth: 2)

## Dependencies

### Outgoing

- `call::get` (1 edge(s))
- `call::find` (1 edge(s))
- `stub::import::urllib.parse::parse_qs` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/serve.py::_handle_request` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_graph_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/serve.py::_search_json` (1 edge(s))
