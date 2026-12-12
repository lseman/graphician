# Community 411

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| candidates | method | src/graphician/extraction/module_paths.py | 89-106 |
| test_index_matches_reference_scan | function | tests/test_module_path_index.py | 10-19 |
| test_declaration_fallback_supports_directory_indexes_and_prefers_source | function | tests/test_module_path_index.py | 53-59 |
| matches | function | tests/test_module_path_index.py | 42-44 |
| _js_key | method | src/graphician/extraction/module_paths.py | 86-87 |
| __init__ | method | src/graphician/extraction/module_paths.py | 67-83 |
| _javascript_key | function | src/graphician/extraction/module_paths.py | 11-16 |
| normpath | function | - | - |
| ModulePathIndex | class | src/graphician/extraction/module_paths.py | 58-106 |
| ScanModulePathIndex | class | evaluate/benchmark_module_resolution.py | 24-29 |
| test_index_does_not_conflate_source_roots_or_package_descendants | function | tests/test_module_path_index.py | 22-25 |
| module_matches_source | function | src/graphician/extraction/module_paths.py | 19-54 |

## Execution Flows

- **flow::file::src/graphician/extraction/module_paths.py::ModulePathIndex::__init__** (criticality: 0.85, depth: 3)
- **flow::file::tests/test_module_path_index.py::test_declaration_fallback_supports_directory_indexes_and_prefers_source** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_module_path_index.py::test_import_resolution_validates_only_indexed_candidates::matches** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_module_path_index.py::test_index_does_not_conflate_source_roots_or_package_descendants** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_module_path_index.py::test_index_matches_reference_scan** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `stub::import::pathlib::Path` (4 edge(s))
- `stub::python::list` (4 edge(s))
- `call::append` (4 edge(s))
- `call::get` (3 edge(s))
- `call::replace` (3 edge(s))
- `call::lower` (3 edge(s))
- `call::joinpath` (2 edge(s))
- `call::split` (2 edge(s))
- `call::lstrip` (2 edge(s))
- `call::endswith` (2 edge(s))
- `call::startswith` (2 edge(s))
- `stub::import::posixpath::join` (2 edge(s))
- `stub::import::posixpath::dirname` (2 edge(s))
- `call::with_suffix` (2 edge(s))
- `stub::import::collections::defaultdict` (1 edge(s))

### Incoming

- `file::evaluate/benchmark_module_resolution.py::benchmark` (2 edge(s))
- `file::src/graphician/extraction/import_resolution.py::ModuleResolver::__init__` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_resolve_call_placeholders_python` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::update` (1 edge(s))
