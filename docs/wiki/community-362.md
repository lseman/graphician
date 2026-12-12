# Community 362

## Overview

- **Size**: 8 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| visit_ListComp | method | src/graphician/analysis/python_statement_slice.py | 170-171 |
| _Reads | class | src/graphician/analysis/python_statement_slice.py | 122-180 |
| visit_DictComp | method | src/graphician/analysis/python_statement_slice.py | 176-177 |
| visit_GeneratorExp | method | src/graphician/analysis/python_statement_slice.py | 179-180 |
| _comprehension | method | src/graphician/analysis/python_statement_slice.py | 151-168 |
| visit_SetComp | method | src/graphician/analysis/python_statement_slice.py | 173-174 |
| ast.NodeVisitor | class | . | 1-1 |
| _stores | function | src/graphician/analysis/python_statement_slice.py | 25-32 |

## Execution Flows

- **flow::file::src/graphician/analysis/python_statement_slice.py::_Reads::visit_DictComp** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/analysis/python_statement_slice.py::_Reads::visit_GeneratorExp** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/analysis/python_statement_slice.py::_Reads::visit_ListComp** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/analysis/python_statement_slice.py::_Reads::visit_SetComp** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `stub::rust::HashSet` (2 edge(s))
- `call::visit` (1 edge(s))
- `call::add` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::walk` (2 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::reads` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::bind` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::loop` (1 edge(s))
