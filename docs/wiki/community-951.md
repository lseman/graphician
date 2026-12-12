# Community 951

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extend | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/analysis/python_statement_slice.py::statement_slice` (3 edge(s))
- `file::src/graphician/extraction/import_resolution.py::ModuleResolver::resolve` (3 edge(s))
- `file::evaluate/check_statement_slice_paths.py::execute` (2 edge(s))
- `file::src/graphician/analysis/control_flow.py::_classify_line` (2 edge(s))
- `file::src/graphician/extraction/cross_language.py::_typescript_js_modules` (2 edge(s))
- `file::src/graphician/extraction/data_flow.py::_ts_python_read_names` (2 edge(s))
- `file::src/graphician/analysis/communities/core.py::aggregate` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_literal_bindings` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
- `file::src/graphician/analysis/search/trigram_index.py::_build_search_text` (1 edge(s))
- `file::src/graphician/evaluation.py::run_eval` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_import_candidates` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_receiver_candidates` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::_rust_pyo3_modules` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py::_cpp_pybind11_modules` (1 edge(s))
