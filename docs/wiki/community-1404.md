# Community 1404

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| HashSet | class | <rust-stdlib:HashSet> | 0-0 |
| component | function | src/graphician/analysis/python_statement_slice.py | 328-338 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (1 edge(s))
- `call::reads` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::bind` (2 edge(s))
- `file::graphician-native/src/analysis/traversal.rs::jaccard_overlap` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::execute` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::verify_reference` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_stores` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Reads::_comprehension` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::reads` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::walk` (1 edge(s))
- `file::src/graphician/analysis/source_excerpts.py::fit_excerpt` (1 edge(s))
