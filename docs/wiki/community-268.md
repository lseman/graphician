# Community 268

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestDiffDataClasses | class | tests/test_analysis_coverage.py | 478-509 |
| test_diff_edge_defaults | method | tests/test_analysis_coverage.py | 487-491 |
| test_diff_node_defaults | method | tests/test_analysis_coverage.py | 481-485 |
| graphician.analysis.diff | module | . | 1-1 |
| GraphDiff | class | src/graphician/analysis/diff.py | 44-51 |
| test_community_change_defaults | method | tests/test_analysis_coverage.py | 493-498 |
| test_graph_diff_defaults | method | tests/test_analysis_coverage.py | 500-509 |
| CommunityChange | class | src/graphician/analysis/diff.py | 35-40 |
| DiffEdge | class | src/graphician/analysis/diff.py | 26-31 |
| DiffNode | class | src/graphician/analysis/diff.py | 17-22 |

## Execution Flows

- **flow::file::tests/test_analysis_coverage.py::TestDiffDataClasses::test_graph_diff_defaults** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `stub::import::dataclasses::field` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/diff.py::graph_diff` (4 edge(s))
