# Community 65

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_with_underscore | method | tests/test_adjacency_and_dedup.py | 161-162 |
| sub | function | - | - |
| test_uppercase | method | tests/test_adjacency_and_dedup.py | 157-159 |
| normalize_label | function | src/graphician/analysis/dedup/normalize.py | 9-25 |
| test_empty_string | method | tests/test_adjacency_and_dedup.py | 164-165 |
| test_preserves_numbers | method | tests/test_adjacency_and_dedup.py | 167-169 |
| TestNormalizeLabel | class | tests/test_adjacency_and_dedup.py | 154-169 |

## Execution Flows

- **flow::file::tests/test_adjacency_and_dedup.py::TestNormalizeLabel::test_empty_string** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_adjacency_and_dedup.py::TestNormalizeLabel::test_preserves_numbers** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_adjacency_and_dedup.py::TestNormalizeLabel::test_uppercase** (criticality: 0.35, depth: 2)
- **flow::file::tests/test_adjacency_and_dedup.py::TestNormalizeLabel::test_with_underscore** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `call::strip` (1 edge(s))
- `call::lower` (1 edge(s))

### Incoming

- `file::src/graphician/evaluation_bm25.py::_terms` (1 edge(s))
- `file::src/graphician/extraction/documents/document_utils.py::normalize_for_match` (1 edge(s))
- `file::src/graphician/persistence/fts.py::build_fts5_query` (1 edge(s))
- `file::src/graphician/analysis/dedup/union_find.py::deduplicate_nodes` (1 edge(s))
- `file::tests/test_analysis_contracts.py::test_dedup_primitives_and_pipeline_group_near_duplicate_labels` (1 edge(s))
