# Community 250

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| assigned_edges_match | function | graphician-native/src/analysis/motifs.rs | 106-119 |
| backtrack | function | graphician-native/src/analysis/motifs.rs | 58-104 |
| matches_directed_typed_pattern | function | graphician-native/src/analysis/motifs.rs | 126-144 |
| motif_matches | function | graphician-native/src/analysis/motifs.rs | 8-55 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/motifs.rs::tests::matches_directed_typed_pattern** (criticality: 0.85, depth: 3)

## Dependencies

### Outgoing

- `call::iter` (3 edge(s))
- `stub::rust::Vec` (2 edge(s))
- `stub::rust::Iterator` (2 edge(s))
- `stub::rust::Option` (2 edge(s))
- `call::unwrap` (2 edge(s))
- `call::all` (1 edge(s))
- `file::graphician-native/src/graph.rs::NativeGraph::new` (1 edge(s))
- `call::into_iter` (1 edge(s))
- `call::new_err` (1 edge(s))
- `call::any` (1 edge(s))
- `file::graphician-native/src/analysis/core.rs::WorkingGraph::len` (1 edge(s))
