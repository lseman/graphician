# Community 159

## Overview

- **Size**: 16 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| NativeGraph | function | - | - |
| test_native_graph_impact_prioritizes_reverse_dependants | function | tests/test_native_engine.py | 123-135 |
| core_numbers | method | graphician-native/src/graph.rs | 211-213 |
| test_native_graph_validates_ids_and_preserves_ambiguous_edges | function | tests/test_native_engine.py | 33-49 |
| traverse | method | graphician-native/src/graph.rs | 144-160 |
| pagerank | method | graphician-native/src/graph.rs | 134-141 |
| test_native_graph_traversal_and_structure_share_snapshot | function | tests/test_native_engine.py | 67-84 |
| impact | method | graphician-native/src/graph.rs | 220-226 |
| test_native_constructor_accepts_explicit_scores_and_preserves_legacy_shape | function | tests/test_edge_confidence_scores.py | 111-119 |
| max_depth | method | graphician-native/src/graph.rs | 182-184 |
| cyclic_components | method | graphician-native/src/graph.rs | 207-209 |
| legacy_snapshot | function | evaluate/benchmark_native_snapshot.py | 22-30 |
| test_native_graph_personalized_pagerank_biases_seed | function | tests/test_native_engine.py | 52-64 |
| paths | method | graphician-native/src/graph.rs | 163-179 |
| articulation_points | method | graphician-native/src/graph.rs | 215-217 |

## Execution Flows

- **flow::file::evaluate/benchmark_native_snapshot.py::legacy_snapshot** (criticality: 0.85, depth: 2)
- **flow::file::tests/test_native_engine.py::test_native_graph_traversal_and_structure_share_snapshot** (criticality: 0.65, depth: 1)
- **flow::file::tests/test_edge_confidence_scores.py::test_native_constructor_accepts_explicit_scores_and_preserves_legacy_shape** (criticality: 0.55, depth: 1)
- **flow::file::tests/test_native_engine.py::test_native_graph_personalized_pagerank_biases_seed** (criticality: 0.45, depth: 1)
- **flow::file::tests/test_native_engine.py::test_native_graph_validates_ids_and_preserves_ambiguous_edges** (criticality: 0.45, depth: 1)
- **flow::file::tests/test_native_engine.py::test_native_graph_impact_prioritizes_reverse_dependants** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `stub::import::pytest::raises` (2 edge(s))
- `call::as_deref` (2 edge(s))
- `call::core_numbers` (1 edge(s))
- `call::traverse` (1 edge(s))
- `call::pagerank` (1 edge(s))
- `call::impact` (1 edge(s))
- `stub::import::pytest::skip` (1 edge(s))
- `call::max_depth` (1 edge(s))
- `call::cyclic_components` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edges` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `call::values` (1 edge(s))
- `stub::import::pytest::approx` (1 edge(s))
- `call::paths` (1 edge(s))
- `call::articulation_points` (1 edge(s))

### Incoming

- `file::evaluate/benchmark_path_hop_boundary.py::benchmark` (1 edge(s))
