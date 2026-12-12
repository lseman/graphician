# Community 300

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_filters_file | method | tests/test_analysis_new.py | 268-269 |
| is_rank_noise | function | src/graphician/analysis/centrality.py | 239-271 |
| test_filters_flow | method | tests/test_analysis_new.py | 271-272 |
| test_filters_placeholder | method | tests/test_analysis_new.py | 274-277 |
| test_does_not_filter_function | method | tests/test_analysis_new.py | 279-282 |
| TestIsRankNoise | class | tests/test_analysis_new.py | 267-282 |

## Execution Flows

- **flow::file::tests/test_analysis_new.py::TestIsRankNoise::test_does_not_filter_function** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_new.py::TestIsRankNoise::test_filters_file** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_new.py::TestIsRankNoise::test_filters_flow** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_new.py::TestIsRankNoise::test_filters_placeholder** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `file::src/graphician/core/node.py::Node::new` (4 edge(s))
- `call::endswith` (2 edge(s))
- `call::rsplit` (2 edge(s))
- `call::startswith` (2 edge(s))
- `call::lower` (1 edge(s))
- `call::isdigit` (1 edge(s))
- `stub::python::list` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/analysis_tools.py::find_god_nodes` (1 edge(s))
