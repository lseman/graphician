# Community 318

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| Popen | function | - | - |
| reqwest | class | <rust-stdlib:reqwest> | 0-0 |
| __init__ | method | tests/test_jsonl_worker.py | 48-55 |
| test_refresh_never_blocks_queries_and_reloads_graph | function | tests/test_jsonl_worker.py | 96-122 |
| start | method | src/graphician/extraction/rust_analyzer.py | 193-213 |
| test_worker_serves_queries_in_process | function | tests/test_jsonl_worker.py | 83-93 |
| _tiny_project | function | tests/test_jsonl_worker.py | 36-42 |
| test_protocol_errors_do_not_kill_worker | function | tests/test_jsonl_worker.py | 142-159 |
| _Worker | class | tests/test_jsonl_worker.py | 45-80 |
| test_refresh_dedupes_while_running | function | tests/test_jsonl_worker.py | 125-139 |

## Execution Flows

- **flow::file::tests/test_jsonl_worker.py::test_protocol_errors_do_not_kill_worker** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_jsonl_worker.py::test_worker_serves_queries_in_process** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_jsonl_worker.py::test_refresh_dedupes_while_running** (criticality: 0.45, depth: 1)
- **flow::file::tests/test_jsonl_worker.py::test_refresh_never_blocks_queries_and_reloads_graph** (criticality: 0.45, depth: 1)

## Dependencies

### Outgoing

- `call::close` (4 edge(s))
- `call::wait_idle` (2 edge(s))
- `file::tests/test_jsonl_worker.py::_fixture_db` (2 edge(s))
- `call::notify` (1 edge(s))
- `call::as_uri` (1 edge(s))
- `call::cls` (1 edge(s))
- `stub::python::RuntimeError` (1 edge(s))
- `call::write_text` (1 edge(s))
- `call::join` (1 edge(s))
- `call::mkdir` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/rust_analyzer.py::enrich_with_rust_analyzer` (2 edge(s))
- `file::src/graphician/interfaces/transport/jsonl_worker.py::_spawn_refresh` (1 edge(s))
- `file::src/graphician/persistence/embeddings/__init__.py::external_embedding_from_config` (1 edge(s))
- `file::src/graphician/persistence/embeddings/__init__.py::build_external_embeddings` (1 edge(s))
