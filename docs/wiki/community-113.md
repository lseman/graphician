# Community 113

## Overview

- **Size**: 16 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| Mock | function | - | - |
| test_fusion_rewards_agreement_and_ignores_raw_score_scales | function | tests/test_rank_fusion_regressions.py | 34-44 |
| test_fallback_to_ranked_search | method | tests/test_analysis_new.py | 286-289 |
| boost_multi_hit_sources | function | src/graphician/analysis/search/fusion.py | 334-376 |
| TestFtsRankedSearch | class | tests/test_analysis_new.py | 285-289 |
| test_fts_semantic_api_is_invariant_to_retriever_score_scales | function | tests/test_rank_fusion_regressions.py | 76-89 |
| test_equal_scores_have_stable_order_across_retriever_order | function | tests/test_rank_fusion_regressions.py | 55-57 |
| test_public_search_ignores_duplicate_and_stale_fts_candidates | function | tests/test_rank_fusion_regressions.py | 99-108 |
| fts_ranked_search | function | src/graphician/analysis/search/fusion.py | 51-168 |
| reciprocal_rank_fusion | function | src/graphician/analysis/search/fusion.py | 26-48 |
| test_diversity_preserves_strongest_hit_regardless_of_insertion_order | function | tests/test_rank_fusion_regressions.py | 60-73 |
| test_empty_or_nonpositive_search_does_no_retrieval | function | tests/test_rank_fusion_regressions.py | 93-96 |
| apply_source_saturation | function | src/graphician/analysis/search/fusion.py | 171-193 |
| test_duplicate_candidates_cannot_vote_or_displace_other_symbols | function | tests/test_rank_fusion_regressions.py | 47-52 |

## Execution Flows

- **flow::file::tests/test_analysis_new.py::TestFtsRankedSearch::test_fallback_to_ranked_search** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_rank_fusion_regressions.py::test_diversity_preserves_strongest_hit_regardless_of_insertion_order** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_rank_fusion_regressions.py::test_duplicate_candidates_cannot_vote_or_displace_other_symbols** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_rank_fusion_regressions.py::test_empty_or_nonpositive_search_does_no_retrieval** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_rank_fusion_regressions.py::test_equal_scores_have_stable_order_across_retriever_order** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_rank_fusion_regressions.py::test_fts_semantic_api_is_invariant_to_retriever_score_scales** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_rank_fusion_regressions.py::test_fusion_rewards_agreement_and_ignores_raw_score_scales** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_rank_fusion_regressions.py::test_public_search_ignores_duplicate_and_stale_fts_candidates** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::append` (9 edge(s))
- `file::tests/test_rank_fusion_regressions.py::make_hits` (6 edge(s))
- `call::values` (5 edge(s))
- `call::items` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (3 edge(s))
- `file::src/graphician/core/id.py::NodeId` (3 edge(s))
- `stub::import::pytest::approx` (2 edge(s))
- `stub::import::collections::defaultdict` (2 edge(s))
- `call::setattr` (2 edge(s))
- `call::split` (2 edge(s))
- `file::src/graphician/analysis/search/types.py::SearchHit` (2 edge(s))
- `file::tests/test_analysis_new.py::_make_graph` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
- `call::startswith` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
