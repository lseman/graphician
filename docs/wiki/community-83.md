# Community 83

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| save_graph_incremental_sqlite | function | graphician-native/src/persistence.rs | 248-506 |
| edges_len | function | graphician-native/src/persistence.rs | 240-244 |
| PersistNode | type | graphician-native/src/persistence.rs | 18-30 |
| save_graph_sqlite | function | graphician-native/src/persistence.rs | 97-238 |

## Execution Flows

- **flow::file::graphician-native/src/persistence.rs::save_graph_incremental_sqlite** (criticality: 0.85, depth: 1)
- **flow::file::graphician-native/src/persistence.rs::save_graph_sqlite** (criticality: 0.85, depth: 1)

## Dependencies

### Outgoing

- `call::map_err` (38 edge(s))
- `call::execute` (3 edge(s))
- `call::iter` (3 edge(s))
- `call::commit` (2 edge(s))
- `call::to_owned` (2 edge(s))
- `call::prepare` (2 edge(s))
- `call::last_insert_rowid` (2 edge(s))
- `call::with_capacity` (2 edge(s))
- `call::transaction` (2 edge(s))
- `call::busy_timeout` (2 edge(s))
- `call::open` (2 edge(s))
- `stub::rust::String` (2 edge(s))
- `stub::rust::Vec` (2 edge(s))
- `stub::rust::Option` (2 edge(s))
- `stub::rust::Duration` (2 edge(s))
