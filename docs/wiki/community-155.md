# Community 155

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _percentile | function | src/graphician/evaluation.py | 435-438 |
| fit_excerpt | function | src/graphician/analysis/source_excerpts.py | 51-80 |
| _charged | function | src/graphician/analysis/source_excerpts.py | 18-22 |
| .search.vocabulary | module | . | 1-1 |
| test_escaped_unicode_and_metadata_are_charged_and_source_is_not_mutated | function | tests/test_source_context.py | 97-107 |
| ceil | function | - | - |
| assert_budget | function | tests/test_source_context.py | 24-27 |
| record_tokens | function | src/graphician/analysis/source_excerpts.py | 13-15 |

## Execution Flows

- **flow::file::tests/test_source_context.py::test_escaped_unicode_and_metadata_are_charged_and_source_is_not_mutated** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_source_context.py::assert_budget** (criticality: 0.45, depth: 1)

## Dependencies

### Outgoing

- `stub::python::list` (5 edge(s))
- `call::encode` (3 edge(s))
- `stub::import::json::dumps` (3 edge(s))
- `file::src/graphician/analysis/search/vocabulary.py::_extract_query_identifiers` (2 edge(s))
- `file::src/graphician/analysis/search/vocabulary.py::_normalize_identifier` (2 edge(s))
- `call::join` (1 edge(s))
- `call::get` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `file::src/graphician/analysis/source_excerpts.py::_best_window` (1 edge(s))
- `stub::rust::HashSet` (1 edge(s))

### Incoming

- `file::src/graphician/evaluation.py::_build_performance` (1 edge(s))
- `file::src/graphician/analysis/context_pack.py::_select_diverse` (1 edge(s))
- `file::tests/test_analysis_contracts.py::test_context_pack_helpers_rank_diversity_and_respect_budget` (1 edge(s))
- `file::evaluate/benchmark_source_context.py::benchmark` (1 edge(s))
- `file::src/graphician/analysis/communities/split.py::split_oversized` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_context` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_budgeted_context` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `file::tests/test_source_context.py::test_query_pack_selects_late_relevant_lines_and_preserves_offsets` (1 edge(s))
- `file::tests/test_source_context.py::test_oversized_first_candidate_does_not_starve_smaller_source` (1 edge(s))
- `file::tests/test_source_context.py::test_query_context_tool_returns_source_and_leaves_legacy_target_api_available` (1 edge(s))
