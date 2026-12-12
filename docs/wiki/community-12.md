# Community 12

## Overview

- **Size**: 24 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_compute_relevance_qname_match | method | tests/test_analysis_coverage.py | 242-249 |
| test_count_tokens_short | method | tests/test_analysis_coverage.py | 225-227 |
| _select_diverse | function | src/graphician/analysis/context_pack.py | 160-196 |
| _compute_diversity_penalty | function | src/graphician/analysis/context_pack.py | 222-236 |
| ContextItem | class | src/graphician/analysis/context_pack.py | 25-44 |
| test_compute_relevance_content_match | method | tests/test_analysis_coverage.py | 251-258 |
| graphician.analysis.context_pack | module | . | 1-1 |
| record | method | src/graphician/analysis/context_pack.py | 39-44 |
| test_count_tokens_long | method | tests/test_analysis_coverage.py | 229-231 |
| TestContextItem | class | tests/test_analysis_coverage.py | 304-315 |
| test_count_tokens_empty | method | tests/test_analysis_coverage.py | 221-223 |
| test_context_pack_helpers_rank_diversity_and_respect_budget | function | tests/test_analysis_contracts.py | 112-139 |
| TestContextHelpers | class | tests/test_analysis_coverage.py | 218-301 |
| test_compute_diversity_penalty_both_duplicates | method | tests/test_analysis_coverage.py | 294-301 |
| test_compute_diversity_penalty_file_duplicate | method | tests/test_analysis_coverage.py | 276-283 |
| test_compute_diversity_penalty_kind_duplicate | method | tests/test_analysis_coverage.py | 285-292 |
| test_compute_diversity_penalty_no_penalty | method | tests/test_analysis_coverage.py | 268-274 |
| test_compute_relevance_name_match | method | tests/test_analysis_coverage.py | 233-240 |
| _count_tokens | function | src/graphician/analysis/context_pack.py | 239-241 |
| _get_node_content | function | src/graphician/analysis/context_pack.py | 143-157 |
| test_compute_relevance_no_match | method | tests/test_analysis_coverage.py | 260-266 |
| _compute_relevance | function | src/graphician/analysis/context_pack.py | 199-219 |
| test_context_item_defaults | method | tests/test_analysis_coverage.py | 307-315 |

## Execution Flows

- **flow::file::tests/test_analysis_contracts.py::test_context_pack_helpers_rank_diversity_and_respect_budget** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_relevance_content_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_relevance_name_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_relevance_no_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_relevance_qname_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_diversity_penalty_both_duplicates** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_diversity_penalty_file_duplicate** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_diversity_penalty_kind_duplicate** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_compute_diversity_penalty_no_penalty** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_analysis_coverage.py::TestContextHelpers::test_count_tokens_empty** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `call::lower` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `call::add` (2 edge(s))
- `call::append` (2 edge(s))
- `file::src/graphician/analysis/source_excerpts.py::fit_excerpt` (2 edge(s))
- `call::record` (1 edge(s))
- `call::values` (1 edge(s))
- `call::items` (1 edge(s))
- `stub::import::dataclasses::replace` (1 edge(s))
- `call::rsplit` (1 edge(s))
- `stub::import::dataclasses::field` (1 edge(s))
- `file::tests/test_analysis_contracts.py::_graph` (1 edge(s))
- `call::join` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (1 edge(s))
- `file::src/graphician/analysis/search/vocabulary.py::_extract_query_identifiers` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/context_pack.py::build_context_pack` (1 edge(s))
- `file::src/graphician/analysis/context_pack.py::build_context_pack::add` (1 edge(s))
