# Community 151

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| to_dict | method | src/graphician/extraction/suppress_list.py | 70-76 |
| SuppressList | class | src/graphician/extraction/suppress_list.py | 25-76 |
| test_suppress_list_and_default_exclusions_contract | function | tests/test_extraction_utilities_contracts.py | 50-63 |
| __init__ | method | src/graphician/extraction/suppress_list.py | 28-39 |
| should_suppress | method | src/graphician/extraction/suppress_list.py | 41-58 |
| add_pattern | method | src/graphician/extraction/suppress_list.py | 60-63 |
| should_suppress_call_placeholder | function | src/graphician/extraction/suppress_list.py | 79-88 |
| default_ignored_name | function | src/graphician/extraction/exclusions.py | 11-33 |
| compile | function | - | - |

## Execution Flows

- **flow::file::tests/test_extraction_utilities_contracts.py::test_suppress_list_and_default_exclusions_contract** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/extraction/suppress_list.py::SuppressList::__init__** (criticality: 0.55, depth: 1)

## Dependencies

### Outgoing

- `call::append` (2 edge(s))
- `stub::import::contextlib::suppress` (2 edge(s))
- `call::startswith` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::search` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/content.py` (1 edge(s))
- `file::src/graphician/core/normalize.py` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_infer_type_from_annotations` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py` (1 edge(s))
- `file::src/graphician/extraction/cross_language.py` (1 edge(s))
- `file::src/graphician/extraction/incremental.py` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::_compile_ignore_patterns` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::_split_exclude_patterns` (1 edge(s))
