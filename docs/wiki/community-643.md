# Community 643

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| graphician.persistence.store | module | . | 1-1 |
| test_adjacent_comments_are_searchable_without_changing_source_spans | function | tests/test_typescript_call_scopes.py | 128-148 |

## Execution Flows

- **flow::file::tests/test_typescript_call_scopes.py::test_adjacent_comments_are_searchable_without_changing_source_spans** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `call::load_graph` (1 edge(s))
- `call::save_graph` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/analysis/search/content.py::content_search` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::tests/test_typescript_call_scopes.py::parse` (1 edge(s))
