# Community 21

## Overview

- **Size**: 24 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| search | method | src/graphician/evaluation_retrieval.py | 103-131 |
| TestRankedSearch | class | tests/test_analysis_new.py | 191-207 |
| test_exact_match | method | tests/test_analysis_new.py | 192-196 |
| _extract_query_identifiers | function | src/graphician/analysis/search/vocabulary.py | 50-54 |
| .vocabulary | module | . | 1-1 |
| _trigrams | function | src/graphician/analysis/search/trigram_index.py | 36-40 |
| test_substring | method | tests/test_analysis_new.py | 216-219 |
| _get_trigram_index | function | src/graphician/analysis/search/trigram_index.py | 97-130 |
| TestSearchByName | class | tests/test_analysis_new.py | 210-219 |
| _score_tiered | function | src/graphician/analysis/search/trigram_index.py | 233-384 |
| test_no_match | method | tests/test_analysis_new.py | 204-207 |
| _build_search_text | function | src/graphician/analysis/search/trigram_index.py | 43-94 |
| ranked_search | function | src/graphician/analysis/search/search.py | 26-62 |
| token_overlap_search | function | src/graphician/analysis/search/search.py | 287-321 |
| test_exact | method | tests/test_analysis_new.py | 211-214 |
| search_by_name | function | src/graphician/analysis/search/search.py | 65-115 |
| _trigram_candidates | function | src/graphician/analysis/search/trigram_index.py | 133-204 |
| test_substring_match | method | tests/test_analysis_new.py | 198-202 |
| _search_tokens | function | src/graphician/analysis/search/vocabulary.py | 22-35 |
| _extract_query_identifiers | function | src/graphician/analysis/search/fusion.py | 273-287 |
| _normalize_identifier | function | src/graphician/analysis/search/vocabulary.py | 57-89 |

## Execution Flows

- **flow::file::src/graphician/analysis/search/search.py::token_overlap_search** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/evaluation_retrieval.py::_LexicalBaseline::search** (criticality: 0.85, depth: 4)
- **flow::file::tests/test_analysis_new.py::TestRankedSearch::test_exact_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_new.py::TestRankedSearch::test_no_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_new.py::TestRankedSearch::test_substring_match** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_new.py::TestSearchByName::test_exact** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_analysis_new.py::TestSearchByName::test_substring** (criticality: 0.65, depth: 5)

## Dependencies

### Outgoing

- `call::lower` (16 edge(s))
- `stub::python::list` (12 edge(s))
- `call::append` (12 edge(s))
- `call::get` (7 edge(s))
- `file::tests/test_analysis_new.py::_make_graph` (5 edge(s))
- `call::join` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (3 edge(s))
- `call::sort` (3 edge(s))
- `call::startswith` (3 edge(s))
- `call::split` (3 edge(s))
- `file::src/graphician/analysis/search/types.py::SearchHit` (3 edge(s))
- `call::isupper` (3 edge(s))
- `call::strip` (2 edge(s))
- `stub::python::dict` (2 edge(s))

### Incoming

- `file::src/graphician/analysis/source_excerpts.py::fit_excerpt` (4 edge(s))
- `file::src/graphician/analysis/search/fusion.py::fts_ranked_search` (3 edge(s))
- `file::src/graphician/analysis/context_pack.py::_compute_relevance` (2 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (2 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::DocumentationIndex::search` (1 edge(s))
- `file::src/graphician/analysis/search/content.py::_ContentIndex::search` (1 edge(s))
- `file::src/graphician/analysis/search/content.py::content_search` (1 edge(s))
- `file::tests/test_search_context_regressions.py::test_search_cache_tracks_add_merge_rename_and_remove` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::task_aware_search` (1 edge(s))
- `file::src/graphician/interfaces/transport/http.py::GraphicianHTTPHandler::_serve_search` (1 edge(s))
- `file::tests/test_native_engine.py::test_native_ranked_search_matches_python_fallback` (1 edge(s))
