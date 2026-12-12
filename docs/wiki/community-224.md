# Community 224

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_source_span_verifier_rejects_wrong_offsets_and_partial_lines | function | tests/test_source_context.py | 123-132 |
| _source_lines | function | evaluate/benchmark_source_context.py | 20-48 |
| evaluate.benchmark_source_context | module | . | 1-1 |

## Execution Flows

- **flow::file::tests/test_source_context.py::test_source_span_verifier_rejects_wrong_offsets_and_partial_lines** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `call::lstrip` (2 edge(s))
- `call::splitlines` (2 edge(s))
- `call::write_text` (1 edge(s))
- `call::as_posix` (1 edge(s))
- `call::relative_to` (1 edge(s))
- `call::get` (1 edge(s))
- `call::read_text` (1 edge(s))
- `call::is_file` (1 edge(s))
- `call::is_relative_to` (1 edge(s))
- `call::resolve` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::evaluate/benchmark_source_context.py::benchmark` (1 edge(s))
