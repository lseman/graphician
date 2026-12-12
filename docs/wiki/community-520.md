# Community 520

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| trigram_candidates | function | graphician-native/src/analysis/trigram.rs | 38-108 |
| build_trigram_index | function | graphician-native/src/analysis/trigram.rs | 23-31 |
| trigrams_extract_correctly | function | graphician-native/src/analysis/trigram.rs | 115-123 |
| trigrams | function | graphician-native/src/analysis/trigram.rs | 7-19 |
| trigram_candidates_intersects | function | graphician-native/src/analysis/trigram.rs | 126-144 |
| * | module | - | - |

## Execution Flows

- **flow::file::graphician-native/src/analysis/trigram.rs::tests::trigram_candidates_intersects** (criticality: 0.85, depth: 3)
- **flow::file::graphician-native/src/analysis/trigram.rs::tests::trigrams_extract_correctly** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `call::iter` (3 edge(s))
- `stub::rust::Iterator` (3 edge(s))
- `stub::rust::Vec` (3 edge(s))
- `stub::rust::String` (2 edge(s))
- `file::src/graphician/persistence/store.py::EdgeIdentity::to_string` (2 edge(s))
- `file::graphician-native/src/analysis/core.rs::WorkingGraph::len` (2 edge(s))
- `call::sort_unstable` (1 edge(s))
- `call::into_iter` (1 edge(s))
- `call::sort_by_key` (1 edge(s))
- `call::min` (1 edge(s))
- `call::ceil` (1 edge(s))
- `call::or_default` (1 edge(s))
- `call::entry` (1 edge(s))
- `call::enumerate` (1 edge(s))
- `call::windows` (1 edge(s))
