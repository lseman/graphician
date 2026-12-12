# Community 169

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extract_python_files | function | src/graphician/_extract/python.py | 138-184 |
| test_native_batch_default_names_remain_path_based_and_import_nodes_are_synthetic | function | tests/test_python_batch_adapter.py | 66-77 |
| graphician.extraction.languages.parsers.python_bindings | module | . | 1-1 |
| _apply_python_result | function | src/graphician/_extract/python.py | 97-135 |
| graphician.extraction.languages.parsers.python | module | . | 1-1 |
| test_old_extension_batch_falls_back_before_adding_wrong_identities | function | tests/test_python_batch_adapter.py | 46-63 |
| legacy | function | tests/test_python_batch_adapter.py | 54-56 |
| symtable | function | - | - |
| extract_python_file | function | src/graphician/_extract/python.py | 62-94 |
| test_batch_matches_single_extraction_with_custom_identities | function | tests/test_python_batch_adapter.py | 24-43 |
| symtable | module | . | 1-1 |
| apply_python_bindings | function | src/graphician/extraction/languages/parsers/python_bindings.py | 10-43 |

## Execution Flows

- **flow::file::tests/test_python_batch_adapter.py::test_batch_matches_single_extraction_with_custom_identities** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_python_batch_adapter.py::test_native_batch_default_names_remain_path_based_and_import_nodes_are_synthetic** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_python_batch_adapter.py::test_old_extension_batch_falls_back_before_adding_wrong_identities** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::get` (9 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (5 edge(s))
- `call::append` (3 edge(s))
- `stub::import::pathlib::Path` (3 edge(s))
- `call::write_text` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph` (3 edge(s))
- `stub::import::pytest::skip` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (2 edge(s))
- `call::startswith` (2 edge(s))
- `call::setattr` (2 edge(s))
- `call::get_name` (2 edge(s))
- `call::get_type` (2 edge(s))
- `call::_rust_extract_parallel` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::rust::fs` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/python.py::extract_file` (1 edge(s))
