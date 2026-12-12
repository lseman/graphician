# Community 3

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| path_edge_cost | function | graphician-native/src/analysis/traversal.rs | 238-257 |
| cli-reference | section | doc::/home/seman/logician/ecosystem/graphician/README.md | 390-390 |
| exploration-instructions | section | doc::/home/seman/logician/ecosystem/graphician/notes/session-logs/2026-11-09-handoff.md | 147-147 |
| start_index | function | graphician-native/src/analysis/traversal.rs | 9-15 |
| traverse | function | graphician-native/src/analysis/traversal.rs | 17-55 |
| impact | function | graphician-native/src/analysis/traversal.rs | 328-369 |
| paths | function | graphician-native/src/analysis/traversal.rs | 57-95 |
| top_paths | function | graphician-native/src/analysis/traversal.rs | 120-236 |
| max_depth | function | graphician-native/src/analysis/traversal.rs | 97-117 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/traversal.rs::impact** (criticality: 0.85, depth: 1)
- **flow::file::graphician-native/src/analysis/traversal.rs::max_depth** (criticality: 0.85, depth: 2)
- **flow::file::graphician-native/src/analysis/traversal.rs::paths** (criticality: 0.85, depth: 1)
- **flow::file::graphician-native/src/analysis/traversal.rs::top_paths** (criticality: 0.85, depth: 1)
- **flow::file::graphician-native/src/analysis/traversal.rs::traverse** (criticality: 0.85, depth: 2)

## Dependencies

### Outgoing

- `stub::rust::Vec` (5 edge(s))
- `call::from` (5 edge(s))
- `stub::rust::Option` (4 edge(s))
- `stub::rust::Iterator` (4 edge(s))
- `call::iter` (4 edge(s))
- `call::push_back` (3 edge(s))
- `call::is_some_and` (3 edge(s))
- `call::pop_front` (3 edge(s))
- `stub::rust::Arc` (3 edge(s))
- `call::max` (2 edge(s))
- `file::graphician-native/src/analysis/core.rs::WorkingGraph::len` (2 edge(s))
- `call::sort_by` (2 edge(s))
- `call::as_ref` (2 edge(s))
- `call::expect` (2 edge(s))
- `call::last` (2 edge(s))
