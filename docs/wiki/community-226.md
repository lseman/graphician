# Community 226

## Overview

- **Size**: 30 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| median | function | - | - |
| main | function | benchmarks/native_persistence.py | 95-149 |
| main | function | benchmarks/native_call_resolution.py | 56-80 |
| benchmark_build | function | evaluate/benchmark_module_resolution.py | 76-105 |
| timed_incremental | function | benchmarks/native_persistence.py | 69-92 |
| benchmark | function | evaluate/benchmark_native_snapshot.py | 45-74 |
| argparse | module | . | 1-1 |
| measure | function | benchmarks/native_call_resolution.py | 44-53 |
| main | function | evaluate/compare_extraction_backends.py | 150-161 |
| TemporaryDirectory | function | - | - |
| timed_load | function | benchmarks/native_persistence.py | 52-66 |
| measure | function | benchmarks/native_extractors.py | 23-30 |
| perf_counter | function | - | - |
| timed_save | function | benchmarks/native_persistence.py | 36-49 |
| main | function | benchmarks/native_extractors.py | 33-41 |
| benchmark | function | evaluate/benchmark_module_resolution.py | 32-73 |
| ArgumentParser | function | - | - |
| top_paths | method | graphician-native/src/graph.rs | 186-206 |
| main | function | benchmarks/native_type_resolution.py | 41-65 |
| measure | function | benchmarks/native_type_resolution.py | 29-38 |
| benchmark | function | evaluate/benchmark_path_hop_boundary.py | 17-30 |

## Execution Flows

- **flow::file::benchmarks/native_call_resolution.py::main** (criticality: 0.95, depth: 4)
- **flow::file::benchmarks/native_extractors.py::main** (criticality: 0.95, depth: 2)
- **flow::file::benchmarks/native_persistence.py::main** (criticality: 0.95, depth: 6)
- **flow::file::benchmarks/native_type_resolution.py::main** (criticality: 0.95, depth: 4)
- **flow::file::evaluate/compare_extraction_backends.py::main** (criticality: 0.95, depth: 4)

## Dependencies

### Outgoing

- `call::append` (13 edge(s))
- `call::parse_args` (4 edge(s))
- `call::add_argument` (4 edge(s))
- `stub::import::json::dumps` (4 edge(s))
- `call::save_graph` (3 edge(s))
- `call::error` (3 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::clone` (3 edge(s))
- `stub::import::pathlib::Path` (3 edge(s))
- `call::items` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (3 edge(s))
- `stub::python::RuntimeError` (3 edge(s))
- `stub::import::platform::python_version` (2 edge(s))
- `stub::import::tracemalloc::stop` (2 edge(s))
- `stub::import::tracemalloc::get_traced_memory` (2 edge(s))

### Incoming

- `file::evaluate/benchmark_module_resolution.py` (3 edge(s))
- `file::benchmarks/native_snapshot_lifetime.py::main` (2 edge(s))
- `file::evaluate/benchmark_native_snapshot.py` (2 edge(s))
- `file::evaluate/experiment_graph_reranking.py::experiment` (2 edge(s))
- `file::evaluate/benchmark_path_hop_boundary.py` (2 edge(s))
- `file::benchmarks/native_persistence.py` (1 edge(s))
- `file::benchmarks/native_call_resolution.py` (1 edge(s))
- `file::evaluate/compare_extraction_backends.py` (1 edge(s))
- `file::evaluate/compare_python_backends.py` (1 edge(s))
- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (1 edge(s))
- `file::benchmarks/native_snapshot_lifetime.py::measure` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_context` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `file::benchmarks/native_extractors.py` (1 edge(s))
- `file::evaluate/audit_entity_flow.py` (1 edge(s))
