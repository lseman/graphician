# Community 388

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| new | method | graphician-native/src/analysis/dedup.rs | 18-35 |
| validates_parameters_and_ids | function | graphician-native/src/analysis/dedup.rs | 208-214 |
| splitmix64 | function | graphician-native/src/analysis/dedup.rs | 71-77 |
| dedup_candidate_pairs | function | graphician-native/src/analysis/dedup.rs | 99-184 |
| identical_labels_are_candidates | function | graphician-native/src/analysis/dedup.rs | 191-205 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/dedup.rs::tests::identical_labels_are_candidates** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/analysis/dedup.rs::tests::validates_parameters_and_ids** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/analysis/dedup.rs::MinHash::new** (criticality: 0.75, depth: 1)

## Dependencies

### Outgoing

- `call::iter` (3 edge(s))
- `stub::rust::Iterator` (2 edge(s))
- `stub::rust::Option` (2 edge(s))
- `stub::rust::Vec` (2 edge(s))
- `call::wrapping_mul` (2 edge(s))
- `call::enumerate` (2 edge(s))
- `call::with_capacity` (1 edge(s))
- `stub::rust::Result` (1 edge(s))
- `call::wrapping_add` (1 edge(s))
- `call::jaccard` (1 edge(s))
- `call::or_default` (1 edge(s))
- `call::entry` (1 edge(s))
- `call::to_vec` (1 edge(s))
- `call::iter_mut` (1 edge(s))
- `call::into_iter` (1 edge(s))
