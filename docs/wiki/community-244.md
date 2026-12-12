# Community 244

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _graph_diff | function | src/graphician/interfaces/cli/response/__init__.py | 863-874 |
| handle_control_flow | function | src/graphician/interfaces/cli/response/__init__.py | 945-960 |
| ..wiki | module | . | 1-1 |
| _wiki | function | src/graphician/interfaces/cli/response/__init__.py | 938-943 |
| _motifs | function | src/graphician/interfaces/cli/response/__init__.py | 877-906 |
| _limit_param | function | src/graphician/interfaces/cli/response/__init__.py | 100-101 |
| _required_str | function | src/graphician/interfaces/cli/response/__init__.py | 104-108 |
| _call_neighbors | function | src/graphician/interfaces/cli/response/__init__.py | 810-836 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/__init__.py::handle_control_flow** (criticality: 0.90, depth: 4)
- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_call_neighbors** (criticality: 0.85, depth: 2)
- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_graph_diff** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_wiki** (criticality: 0.85, depth: 6)

## Dependencies

### Outgoing

- `call::get` (6 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_resolve_node` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::get_metadata` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/temporal.py::graph_diff_json` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_base_param` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::analyze_all_functions` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::analyze_function_flow` (1 edge(s))
- `file::src/graphician/interfaces/cli/wiki.py::_generate_wiki` (1 edge(s))
- `call::to_dict` (1 edge(s))
- `call::factory` (1 edge(s))
- `file::src/graphician/analysis/motifs/engine.py::find_motifs` (1 edge(s))
- `stub::python::ValueError` (1 edge(s))
- `call::sort` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::_minimal_context` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_motifs` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_data_flow_slice` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/statement_slice.py::handle_statement_slice` (1 edge(s))
