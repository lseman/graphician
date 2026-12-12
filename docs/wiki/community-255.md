# Community 255

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestSplitOversized | class | tests/test_analysis_coverage.py | 139-172 |
| test_invalid_split_options_are_rejected | function | tests/test_community_splitting_regressions.py | 75-77 |
| test_subdivision_maps_temporary_ids_back_to_noncontiguous_originals | function | tests/test_community_splitting_regressions.py | 45-71 |
| test_split_small_graph | method | tests/test_analysis_coverage.py | 150-158 |
| graphician.analysis.communities.split | module | . | 1-1 |
| split_oversized | function | src/graphician/analysis/communities/split.py | 18-94 |
| builtins | class | <python-stdlib:builtins> | 0-0 |
| test_same_file_groups_follow_connections_instead_of_insertion_order | function | tests/test_community_splitting_regressions.py | 33-42 |
| test_split_returns_expected_keys | method | tests/test_analysis_coverage.py | 160-172 |
| test_split_empty_graph | method | tests/test_analysis_coverage.py | 142-148 |

## Execution Flows

- **flow::file::tests/test_analysis_coverage.py::TestSplitOversized::test_split_empty_graph** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_analysis_coverage.py::TestSplitOversized::test_split_returns_expected_keys** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_analysis_coverage.py::TestSplitOversized::test_split_small_graph** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_community_splitting_regressions.py::test_invalid_split_options_are_rejected** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_community_splitting_regressions.py::test_same_file_groups_follow_connections_instead_of_insertion_order** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_community_splitting_regressions.py::test_subdivision_maps_temporary_ids_back_to_noncontiguous_originals** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph` (6 edge(s))
- `call::append` (6 edge(s))
- `call::items` (4 edge(s))
- `file::src/graphician/analysis/communities/core.py::WorkingGraph::len` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (2 edge(s))
- `file::tests/test_community_splitting_regressions.py::add_group` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (2 edge(s))
- `file::src/graphician/core/node.py::Node::new` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `stub::import::pytest::raises` (1 edge(s))
- `call::setattr` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::remove_node` (1 edge(s))
- `call::values` (1 edge(s))
- `call::popleft` (1 edge(s))
- `file::src/graphician/analysis/communities/leiden.py::leiden_with_options` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/architecture.py::community_split_json` (1 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::execute` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::verify_reference` (1 edge(s))
- `file::evaluate/check_statement_slice_paths.py::check` (1 edge(s))
- `file::src/graphician/analysis/architecture.py` (1 edge(s))
- `file::src/graphician/analysis/centrality.py` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_join` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::reads` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::_expression` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::bind` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::loop` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::try_flow` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::match_flow` (1 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::walk` (1 edge(s))
