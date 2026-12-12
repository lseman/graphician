# Community 23

## Overview

- **Size**: 32 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| security_audit_motif | function | src/graphician/analysis/motifs/builtins.py | 10-18 |
| TestMotifNode | class | tests/test_motif_dsl_and_paths.py | 114-128 |
| TestMotif | class | tests/test_motif_dsl_and_paths.py | 135-251 |
| validate | method | src/graphician/analysis/motifs/dsl.py | 94-104 |
| test_duplicate_node_id | method | tests/test_motif_dsl_and_paths.py | 151-155 |
| MotifBuilder | class | src/graphician/analysis/motifs/dsl.py | 107-127 |
| test_builder_node_regex | method | tests/test_motif_dsl_and_paths.py | 224-230 |
| test_builder_node_contains | method | tests/test_motif_dsl_and_paths.py | 208-214 |
| builder | method | src/graphician/analysis/motifs/dsl.py | 91-92 |
| test_builder_with_nodes | method | tests/test_motif_dsl_and_paths.py | 178-186 |
| MotifNode | class | src/graphician/analysis/motifs/dsl.py | 68-73 |
| MotifEdge | class | src/graphician/analysis/motifs/dsl.py | 77-81 |
| diamond_inheritance_motif | function | src/graphician/analysis/motifs/builtins.py | 21-34 |
| test_edge_from_missing_node | method | tests/test_motif_dsl_and_paths.py | 157-163 |
| add_edge | method | src/graphician/analysis/motifs/dsl.py | 122-124 |
| test_builder_node_name | method | tests/test_motif_dsl_and_paths.py | 200-206 |
| doc_function_triangle | function | src/graphician/analysis/motifs/builtins.py | 37-48 |
| test_empty_motif | method | tests/test_motif_dsl_and_paths.py | 138-141 |
| test_builder_empty | method | tests/test_motif_dsl_and_paths.py | 173-176 |
| test_builder_node_glob | method | tests/test_motif_dsl_and_paths.py | 216-222 |
| build | method | src/graphician/analysis/motifs/dsl.py | 126-127 |
| test_default_values | method | tests/test_motif_dsl_and_paths.py | 117-122 |
| test_builder_node_min_degree | method | tests/test_motif_dsl_and_paths.py | 232-238 |
| test_edge_to_missing_node | method | tests/test_motif_dsl_and_paths.py | 165-171 |
| test_with_values | method | tests/test_motif_dsl_and_paths.py | 124-128 |
| test_builder_with_edges | method | tests/test_motif_dsl_and_paths.py | 188-198 |
| test_valid_motif | method | tests/test_motif_dsl_and_paths.py | 143-149 |
| add_node | method | src/graphician/analysis/motifs/dsl.py | 114-120 |
| Motif | class | src/graphician/analysis/motifs/dsl.py | 85-104 |
| test_builder_complex_motif | method | tests/test_motif_dsl_and_paths.py | 240-251 |

## Execution Flows

- **flow::file::src/graphician/analysis/motifs/dsl.py::MotifBuilder::add_node** (criticality: 0.65, depth: 1)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestMotif::test_duplicate_node_id** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestMotif::test_edge_from_missing_node** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestMotif::test_edge_to_missing_node** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestMotif::test_valid_motif** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/analysis/motifs/builtins.py::diamond_inheritance_motif** (criticality: 0.55, depth: 2)
- **flow::file::src/graphician/analysis/motifs/builtins.py::doc_function_triangle** (criticality: 0.55, depth: 2)
- **flow::file::src/graphician/analysis/motifs/builtins.py::security_audit_motif** (criticality: 0.55, depth: 2)
- **flow::file::src/graphician/analysis/motifs/dsl.py::MotifBuilder::build** (criticality: 0.55, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestMotif::test_empty_motif** (criticality: 0.55, depth: 2)

## Dependencies

### Outgoing

- `call::add_node` (20 edge(s))
- `call::build` (12 edge(s))
- `call::add_edge` (10 edge(s))
- `stub::python::list` (6 edge(s))
- `call::matches` (5 edge(s))
- `call::append` (2 edge(s))
- `file::src/graphician/analysis/motifs/dsl.py::NamePattern::exact` (1 edge(s))
- `call::f` (1 edge(s))
- `file::src/graphician/analysis/motifs/dsl.py::MotifNodeBuilder` (1 edge(s))
- `stub::import::dataclasses::field` (1 edge(s))
- `call::validate` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/motifs/engine.py::find_motifs` (1 edge(s))
- `file::tests/test_native_engine.py::test_native_motif_matching_matches_python_fallback` (1 edge(s))
