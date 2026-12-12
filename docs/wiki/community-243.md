# Community 243

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| format_panel | function | src/graphician/interfaces/cli/response/token_savings.py | 139-160 |
| graphician.interfaces.cli.response.token_savings | module | . | 1-1 |
| per_file_tokens | function | src/graphician/interfaces/cli/response/token_savings.py | 41-82 |
| test_approx_tokens_long_string | method | tests/test_response_contracts.py | 75-79 |
| test_approx_tokens_empty_string | method | tests/test_response_contracts.py | 65-68 |
| FileTokens | class | src/graphician/interfaces/cli/response/token_savings.py | 33-38 |
| test_per_file_tokens_empty_graph | method | tests/test_response_contracts.py | 88-93 |
| test_token_savings_measures_real_files_and_formats_cli_panel | function | tests/test_response_operations_contracts.py | 82-92 |
| approx_tokens | function | src/graphician/interfaces/cli/response/token_savings.py | 19-30 |
| token_savings_for_graph | function | src/graphician/interfaces/cli/response/token_savings.py | 85-136 |
| test_approx_tokens_short_string | method | tests/test_response_contracts.py | 70-73 |
| test_file_tokens_class | method | tests/test_response_contracts.py | 81-86 |
| TestTokenSavings | class | tests/test_response_contracts.py | 62-112 |

## Execution Flows

- **flow::file::tests/test_response_contracts.py::TestTokenSavings::test_per_file_tokens_empty_graph** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_response_operations_contracts.py::test_token_savings_measures_real_files_and_formats_cli_panel** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_response_contracts.py::TestTokenSavings::test_approx_tokens_empty_string** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_response_contracts.py::TestTokenSavings::test_approx_tokens_long_string** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_response_contracts.py::TestTokenSavings::test_approx_tokens_short_string** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `call::ljust` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `call::items` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph` (2 edge(s))
- `call::read_text` (1 edge(s))
- `call::get` (1 edge(s))
- `call::nodes` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `stub::import::os::path.isfile` (1 edge(s))
- `call::endswith` (1 edge(s))
- `file::tests/test_response_operations_contracts.py::_graph` (1 edge(s))
- `call::values` (1 edge(s))

### Incoming

- `file::tests/test_response_contracts.py::TestTokenSavings::test_per_file_tokens_with_nodes` (1 edge(s))
