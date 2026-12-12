# Community 45

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| check_output | function | - | - |
| audit | function | evaluate/audit_entity_flow.py | 15-79 |
| graphician.extraction.fingerprint | module | . | 1-1 |
| run | function | evaluate/benchmark_swebench_localization.py | 18-110 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::hexdigest` (5 edge(s))
- `call::get` (4 edge(s))
- `call::items` (3 edge(s))
- `call::write_text` (3 edge(s))
- `call::mkdir` (3 edge(s))
- `call::append` (3 edge(s))
- `call::strip` (3 edge(s))
- `call::exists` (3 edge(s))
- `call::encode` (2 edge(s))
- `call::is_absolute` (2 edge(s))
- `call::get_file_hashes` (2 edge(s))
- `call::get_metadata` (2 edge(s))
- `file::src/graphician/extraction/fingerprint.py::extraction_fingerprint` (2 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (2 edge(s))
- `stub::import::json::dumps` (2 edge(s))

### Incoming

- `file::evaluate/audit_statement_query.py::audit` (1 edge(s))
- `file::evaluate/audit_statement_slice_coverage.py::main` (1 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (1 edge(s))
- `file::evaluate/benchmark_source_context.py::benchmark` (1 edge(s))
- `file::evaluate/compare_extraction_backends.py::compare` (1 edge(s))
- `file::evaluate/audit_entity_flow.py` (1 edge(s))
- `file::evaluate/benchmark_swebench_localization.py` (1 edge(s))
