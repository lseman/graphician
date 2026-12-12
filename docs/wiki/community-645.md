# Community 645

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| fail | function | tests/test_type_resolution.py | 145-146 |
| unavailable | function | tests/test_response_cache_freshness.py | 159-160 |
| RuntimeError | class | <python-stdlib:RuntimeError> | 0-0 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::benchmarks/native_call_resolution.py::measure` (1 edge(s))
- `file::benchmarks/native_persistence.py::timed_load` (1 edge(s))
- `file::benchmarks/native_snapshot_lifetime.py::measure` (1 edge(s))
- `file::benchmarks/native_type_resolution.py::measure` (1 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (1 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (1 edge(s))
- `file::evaluate/compare_extraction_backends.py::compare` (1 edge(s))
- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_LexicalBaseline::search` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_native` (1 edge(s))
- `file::src/graphician/extraction/jedi/__init__.py::enrich_jedi_calls` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_LspClient::__init__` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_LspClient::start` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_LspClient::request` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::_read_message` (1 edge(s))
