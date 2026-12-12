# Community 22

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| find_dropped_calls | function | src/graphician/extraction/jedi/scan.py | 16-57 |
| _find_enclosing_func | function | src/graphician/extraction/jedi/scan.py | 117-130 |
| _find_getattr_calls | function | src/graphician/extraction/jedi/scan.py | 159-189 |
| _find_wrapper_call_calls | function | src/graphician/extraction/jedi/scan.py | 249-289 |
| test_jedi_scanner_finds_only_dropped_receiver_patterns | function | tests/test_resolver_jedi_contracts.py | 82-96 |
| _find_identifier_before | function | src/graphician/extraction/jedi/scan.py | 60-86 |
| _extract_getattr_method_name | function | src/graphician/extraction/jedi/scan.py | 192-246 |
| _find_attribute_calls | function | src/graphician/extraction/jedi/scan.py | 133-156 |

## Execution Flows

- **flow::file::tests/test_resolver_jedi_contracts.py::test_jedi_scanner_finds_only_dropped_receiver_patterns** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `call::append` (4 edge(s))
- `call::isalnum` (4 edge(s))
- `stub::python::list` (4 edge(s))
- `call::isspace` (3 edge(s))
- `call::startswith` (2 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_find_identifier_after` (2 edge(s))
- `call::join` (2 edge(s))
- `call::add` (1 edge(s))
- `call::extend` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `call::islower` (1 edge(s))
- `call::isalpha` (1 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_is_dropped_receiver` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/jedi/__init__.py::enrich_jedi_calls` (1 edge(s))
