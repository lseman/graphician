# Community 103

## Overview

- **Size**: 26 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_simple_path | method | tests/test_control_flow.py | 90-94 |
| test_python_defs_uses | method | tests/test_control_flow.py | 55-60 |
| test_ts_function | method | tests/test_control_flow.py | 45-49 |
| test_rust_function | method | tests/test_control_flow.py | 39-43 |
| TestDefUseChains | class | tests/test_control_flow.py | 52-68 |
| TestCriticalPath | class | tests/test_control_flow.py | 87-100 |
| test_analyze_function_flow | method | tests/test_control_flow.py | 112-123 |
| analyze_all_functions | function | src/graphician/analysis/control_flow.py | 516-550 |
| build_cfg | function | src/graphician/analysis/control_flow.py | 69-118 |
| test_analyze_nonexistent_function | method | tests/test_control_flow.py | 144-147 |
| TestBuildCFG | class | tests/test_control_flow.py | 16-49 |
| test_chains_have_uses | method | tests/test_control_flow.py | 62-68 |
| test_analyze_all_functions | method | tests/test_control_flow.py | 125-142 |
| test_branch_creates_potential_dead_code | method | tests/test_control_flow.py | 80-84 |
| test_python_if_branch | method | tests/test_control_flow.py | 28-31 |
| test_longer_path | method | tests/test_control_flow.py | 96-100 |
| analyze_function_flow | function | src/graphician/analysis/control_flow.py | 470-513 |
| test_simple_function_all_reachable | method | tests/test_control_flow.py | 74-78 |
| find_critical_path | function | src/graphician/analysis/control_flow.py | 431-464 |
| TestGraphIntegration | class | tests/test_control_flow.py | 103-147 |
| analyze_reachable_blocks | function | src/graphician/analysis/control_flow.py | 338-365 |
| compute_def_use_chains | function | src/graphician/analysis/control_flow.py | 299-332 |
| TestReachableBlocks | class | tests/test_control_flow.py | 71-84 |
| test_simple_python_function | method | tests/test_control_flow.py | 19-26 |
| test_python_for_loop | method | tests/test_control_flow.py | 33-37 |

## Execution Flows

- **flow::file::tests/test_control_flow.py::TestBuildCFG::test_python_for_loop** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestBuildCFG::test_python_if_branch** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestBuildCFG::test_rust_function** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestBuildCFG::test_simple_python_function** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestBuildCFG::test_ts_function** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestCriticalPath::test_longer_path** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestCriticalPath::test_simple_path** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestDefUseChains::test_chains_have_uses** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestDefUseChains::test_python_defs_uses** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_control_flow.py::TestGraphIntegration::test_analyze_all_functions** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `stub::python::list` (8 edge(s))
- `call::append` (7 edge(s))
- `file::src/graphician/core/graph.py::Graph` (3 edge(s))
- `file::tests/test_control_flow.py::TestGraphIntegration::_make_fn` (2 edge(s))
- `call::splitlines` (2 edge(s))
- `file::graphician-native/src/analysis/core.rs::LcgRng::next` (2 edge(s))
- `call::get` (2 edge(s))
- `call::keys` (2 edge(s))
- `call::setdefault` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `call::startswith` (1 edge(s))
- `call::strip` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::_build_cfg_edges` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::CFGNode` (1 edge(s))
- `file::src/graphician/analysis/control_flow.py::_skip_block` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::handle_control_flow` (2 edge(s))
