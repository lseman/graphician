# Community 290

## Overview

- **Size**: 18 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| community_detection_infomap | function | graphician-native/src/analysis/core.rs | 1156-1282 |
| compute_lmdl | function | graphician-native/src/analysis/core.rs | 631-660 |
| community_detection_leiden_from_native | function | graphician-native/src/analysis/core.rs | 1357-1477 |
| infomap_refinement | function | graphician-native/src/analysis/core.rs | 892-1012 |
| random_walk_init | function | graphician-native/src/analysis/core.rs | 776-826 |
| precompute_incremental | function | graphician-native/src/analysis/core.rs | 690-720 |
| infomap_local_move | function | graphician-native/src/analysis/core.rs | 828-890 |
| aggregate | function | graphician-native/src/analysis/core.rs | 261-307 |
| len | method | graphician-native/src/analysis/core.rs | 86-88 |
| community_detection_leiden | function | graphician-native/src/analysis/core.rs | 1089-1152 |
| community_detection_louvain_from_native | function | graphician-native/src/analysis/core.rs | 1290-1353 |
| community_detection_infomap_from_native | function | graphician-native/src/analysis/core.rs | 1481-1601 |
| local_move | function | graphician-native/src/analysis/core.rs | 374-437 |
| refinement_phase | function | graphician-native/src/analysis/core.rs | 443-586 |
| community_detection_louvain | function | graphician-native/src/analysis/core.rs | 1020-1085 |
| enforce_connected | function | graphician-native/src/analysis/core.rs | 310-368 |
| levenshtein | function | graphician-native/src/analysis/search.rs | 42-61 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/core.rs::community_detection_infomap** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/core.rs::community_detection_infomap_from_native** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/core.rs::community_detection_leiden** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/core.rs::community_detection_leiden_from_native** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/core.rs::community_detection_louvain** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/analysis/core.rs::community_detection_louvain_from_native** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::iter` (49 edge(s))
- `call::enumerate` (32 edge(s))
- `stub::rust::Iterator` (16 edge(s))
- `stub::rust::Vec` (14 edge(s))
- `stub::rust::Option` (14 edge(s))
- `call::unwrap_or` (12 edge(s))
- `file::graphician-native/src/analysis/core.rs::densify_labels` (8 edge(s))
- `stub::rust::Arc` (8 edge(s))
- `call::entry` (8 edge(s))
- `file::graphician-native/src/analysis/core.rs::relabel` (6 edge(s))
- `call::max` (6 edge(s))
- `call::with_capacity` (6 edge(s))
- `call::into_iter` (6 edge(s))
- `call::or_insert` (5 edge(s))
- `call::into` (3 edge(s))

### Incoming

- `file::graphician-native/src/analysis/flows.rs::trace_flows` (1 edge(s))
- `file::graphician-native/src/analysis/motifs.rs::motif_matches` (1 edge(s))
- `file::graphician-native/src/analysis/structure.rs::undirected` (1 edge(s))
- `file::graphician-native/src/analysis/traversal.rs::traverse` (1 edge(s))
- `file::graphician-native/src/analysis/traversal.rs::max_depth` (1 edge(s))
- `file::graphician-native/src/analysis/trigram.rs::tests::trigrams_extract_correctly` (1 edge(s))
- `file::graphician-native/src/analysis/trigram.rs::tests::trigram_candidates_intersects` (1 edge(s))
- `file::graphician-native/src/analysis/search.rs::ratio` (1 edge(s))
- `file::graphician-native/src/analysis/search.rs::partial_ratio` (1 edge(s))
