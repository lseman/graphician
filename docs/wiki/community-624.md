# Community 624

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_import_resolution_validates_only_indexed_candidates | function | tests/test_module_path_index.py | 28-50 |
| methods | method | src/graphician/extraction/import_resolution.py | 179-225 |
| _exported_locals | method | src/graphician/extraction/import_resolution.py | 153-157 |
| namespace_members | method | src/graphician/extraction/import_resolution.py | 159-177 |
| ModuleResolver | class | src/graphician/extraction/import_resolution.py | 11-225 |
| _receiver_candidates | function | src/graphician/extraction/call_resolution.py | 634-728 |
| selects_source | method | src/graphician/extraction/import_resolution.py | 148-151 |
| resolve | method | src/graphician/extraction/import_resolution.py | 54-145 |

## Execution Flows

- **flow::file::tests/test_module_path_index.py::test_import_resolution_validates_only_indexed_candidates** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `call::get` (16 edge(s))
- `call::append` (7 edge(s))
- `call::extend` (5 edge(s))
- `stub::python::list` (4 edge(s))
- `call::rsplit` (4 edge(s))
- `call::node` (4 edge(s))
- `call::find_by_qname` (3 edge(s))
- `call::partition` (3 edge(s))
- `call::add` (3 edge(s))
- `call::replace` (3 edge(s))
- `call::matches` (3 edge(s))
- `call::with_source` (2 edge(s))
- `call::endswith` (2 edge(s))
- `call::popleft` (2 edge(s))
- `stub::import::collections::deque` (2 edge(s))

### Incoming

- `file::evaluate/benchmark_module_resolution.py::benchmark` (2 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_native` (2 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_python` (2 edge(s))
- `file::src/graphician/extraction/type_resolution.py::_source_constraints` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_import_candidates` (1 edge(s))
