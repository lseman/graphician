# Community 409

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| mean | function | graphician-native/src/analysis/community_metrics.rs | 129-135 |
| computes_cohesion_and_boundary_conductance | function | graphician-native/src/analysis/community_metrics.rs | 142-157 |
| community_quality_metrics | function | graphician-native/src/analysis/community_metrics.rs | 20-127 |
| QualityMetrics | type | graphician-native/src/analysis/community_metrics.rs | 6-18 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/community_metrics.rs::tests::computes_cohesion_and_boundary_conductance** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::unwrap_or_default` (4 edge(s))
- `call::or_default` (4 edge(s))
- `call::entry` (4 edge(s))
- `call::sum` (3 edge(s))
- `call::iter` (3 edge(s))
- `stub::rust::Vec` (2 edge(s))
- `call::max` (2 edge(s))
- `call::min` (2 edge(s))
- `call::unwrap` (1 edge(s))
- `file::graphician-native/src/graph.rs::NativeGraph::new` (1 edge(s))
- `call::fold` (1 edge(s))
- `call::sqrt` (1 edge(s))
- `call::map_or` (1 edge(s))
- `call::with_capacity` (1 edge(s))
- `call::enumerate` (1 edge(s))
