# Community 771

## Overview

- **Size**: 4 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| graphician.extraction.data_flow | module | . | 1-1 |
| benchmark | function | evaluate/benchmark_statement_fixture_inputs.py | 15-58 |
| getsource | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::hexdigest` (5 edge(s))
- `call::encode` (3 edge(s))
- `call::write_text` (1 edge(s))
- `call::mkdir` (1 edge(s))
- `call::append` (1 edge(s))
- `call::startswith` (1 edge(s))
- `call::get` (1 edge(s))
- `call::with_source_text` (1 edge(s))
- `call::with_source` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `file::src/graphician/extraction/fingerprint.py::extraction_fingerprint` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_data_flow_slice` (1 edge(s))
- `file::src/graphician/extraction/data_flow.py::extract_data_flow` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (1 edge(s))
- `file::src/graphician/core/node.py::Node::new` (1 edge(s))

### Incoming

- `file::evaluate/benchmark_statement_fixture_inputs.py` (1 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (1 edge(s))
