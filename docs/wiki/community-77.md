# Community 77

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| new | method | graphician-native/src/graph.rs | 30-113 |
| trace_flows | function | graphician-native/src/analysis/flows.rs | 8-39 |
| visit | function | graphician-native/src/analysis/structure.rs | 123-152 |
| undirected | function | graphician-native/src/analysis/structure.rs | 66-83 |
| pagerank_concentrates_on_sink | function | graphician-native/src/analysis/centrality.rs | 95-99 |
| articulation_points | function | graphician-native/src/analysis/structure.rs | 114-172 |
| graph | function | graphician-native/src/analysis/centrality.rs | 82-92 |
| personalization_biases_seed | function | graphician-native/src/analysis/centrality.rs | 102-105 |
| core_numbers | function | graphician-native/src/analysis/structure.rs | 85-112 |
| skips_ambiguous_edges_and_placeholders | function | graphician-native/src/analysis/flows.rs | 108-123 |
| pagerank | function | graphician-native/src/analysis/centrality.rs | 8-76 |
| edge_kind_weight | function | graphician-native/src/graph.rs | 266-283 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/centrality.rs::tests::pagerank_concentrates_on_sink** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/centrality.rs::tests::personalization_biases_seed** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/flows.rs::tests::skips_ambiguous_edges_and_placeholders** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/analysis/structure.rs::articulation_points** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/structure.rs::core_numbers** (criticality: 0.85, depth: 3)

## Dependencies

### Outgoing

- `call::iter` (14 edge(s))
- `call::enumerate` (7 edge(s))
- `stub::rust::Iterator` (6 edge(s))
- `stub::rust::Vec` (5 edge(s))
- `stub::rust::Option` (5 edge(s))
- `call::unwrap` (4 edge(s))
- `call::into_iter` (3 edge(s))
- `call::zip` (3 edge(s))
- `call::new_err` (2 edge(s))
- `file::graphician-native/src/analysis/core.rs::WorkingGraph::len` (2 edge(s))
- `call::max` (2 edge(s))
- `call::unwrap_or` (1 edge(s))
- `call::as_ref` (1 edge(s))
- `call::eq_ignore_ascii_case` (1 edge(s))
- `call::any` (1 edge(s))

### Incoming

- `file::graphician-native/src/analysis/community_metrics.rs::tests::computes_cohesion_and_boundary_conductance` (1 edge(s))
- `file::graphician-native/src/analysis/motifs.rs::tests::matches_directed_typed_pattern` (1 edge(s))
