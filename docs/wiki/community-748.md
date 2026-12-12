# Community 748

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_mixed_singletons | method | tests/test_analysis_coverage.py | 110-122 |
| community_quality | function | src/graphician/analysis/communities/quality.py | 72-175 |
| graphician.analysis.communities.quality | module | . | 1-1 |
| test_single_community | method | tests/test_analysis_coverage.py | 95-108 |
| test_empty | method | tests/test_analysis_coverage.py | 86-93 |
| test_resolution_scaling | method | tests/test_analysis_coverage.py | 124-133 |
| CommunityQuality | class | src/graphician/analysis/communities/quality.py | 14-26 |
| TestCommunityQuality | class | tests/test_analysis_coverage.py | 83-133 |

## Execution Flows

- **flow::file::tests/test_analysis_coverage.py::TestCommunityQuality::test_empty** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_coverage.py::TestCommunityQuality::test_mixed_singletons** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_coverage.py::TestCommunityQuality::test_resolution_scaling** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_analysis_coverage.py::TestCommunityQuality::test_single_community** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (3 edge(s))
- `file::src/graphician/core/node.py::Node::new` (3 edge(s))
- `call::items` (3 edge(s))
- `call::get` (2 edge(s))
- `call::values` (2 edge(s))
- `call::append` (1 edge(s))
- `call::edges` (1 edge(s))
- `call::node_count` (1 edge(s))
- `call::community_quality_metrics` (1 edge(s))
- `file::src/graphician/analysis/communities/core.py::WorkingGraph::len` (1 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_cohesion` (1 edge(s))
- `file::src/graphician/analysis/native.py::native_graph` (1 edge(s))
- `stub::import::collections::defaultdict` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (1 edge(s))

### Incoming

- `file::tests/test_native_engine.py::test_native_community_quality_matches_python_fallback` (1 edge(s))
