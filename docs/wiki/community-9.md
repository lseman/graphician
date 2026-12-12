# Community 9

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_rename_preview_handler_missing_new_name | method | tests/test_response_contracts.py | 39-46 |
| test_rename_preview_handler_not_found | method | tests/test_response_contracts.py | 48-56 |
| test_rename_preview_json_returns_none_for_missing_target | method | tests/test_response_contracts.py | 21-28 |
| graphician.interfaces.cli.response.refactor_response | module | . | 1-1 |
| rename_preview_handler | function | src/graphician/interfaces/cli/response/refactor_response.py | 58-75 |
| TestRenamePreviewResponse | class | tests/test_response_contracts.py | 18-56 |
| test_rename_preview_handler_missing_params | method | tests/test_response_contracts.py | 30-37 |
| rename_preview_json | function | src/graphician/interfaces/cli/response/refactor_response.py | 11-55 |

## Execution Flows

- **flow::file::tests/test_response_contracts.py::TestRenamePreviewResponse::test_rename_preview_handler_missing_new_name** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestRenamePreviewResponse::test_rename_preview_handler_missing_params** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestRenamePreviewResponse::test_rename_preview_handler_not_found** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_contracts.py::TestRenamePreviewResponse::test_rename_preview_json_returns_none_for_missing_target** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph` (4 edge(s))
- `call::get` (4 edge(s))
- `call::append` (1 edge(s))
- `call::lower` (1 edge(s))
- `file::src/graphician/analysis/utilities.py::rename_preview` (1 edge(s))
- `stub::python::list` (1 edge(s))
