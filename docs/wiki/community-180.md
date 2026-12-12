# Community 180

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| experiment | function | evaluate/experiment_documentation_ranking.py | 84-104 |
| _budgeted_context | function | src/graphician/evaluation_retrieval.py | 142-170 |
| test_symbol_mrr_uses_only_valid_symbol_labeled_queries | function | tests/test_retrieval_symbol_metrics.py | 11-27 |
| test_budget_packing_never_skips_oversized_files_or_uses_gold_labels | function | tests/test_bm25_evaluation.py | 58-64 |
| _context | function | src/graphician/evaluation_retrieval.py | 134-139 |
| test_required_symbol_coverage_is_independent_of_query_scores | function | tests/test_eval_reproducibility.py | 107-118 |
| evaluate_retrieval | function | src/graphician/evaluation_retrieval.py | 223-376 |
| test_real_queries_report_recall_baseline_cost_and_latency | function | tests/test_retrieval_evaluation.py | 34-58 |
| test_source_edits_are_detected_even_when_indexed_revision_matches | function | tests/test_eval_reproducibility.py | 82-93 |
| test_budget_packing_matches_serialized_context_at_exact_boundaries | function | tests/test_bm25_evaluation.py | 46-55 |

## Execution Flows

- **flow::file::tests/test_bm25_evaluation.py::test_budget_packing_matches_serialized_context_at_exact_boundaries** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_bm25_evaluation.py::test_budget_packing_never_skips_oversized_files_or_uses_gold_labels** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_eval_reproducibility.py::test_required_symbol_coverage_is_independent_of_query_scores** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_eval_reproducibility.py::test_source_edits_are_detected_even_when_indexed_revision_matches** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_retrieval_evaluation.py::test_real_queries_report_recall_baseline_cost_and_latency** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_retrieval_symbol_metrics.py::test_symbol_mrr_uses_only_valid_symbol_labeled_queries** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::write_text` (6 edge(s))
- `call::append` (5 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (4 edge(s))
- `call::encode` (3 edge(s))
- `stub::import::json::dumps` (3 edge(s))
- `stub::python::list` (3 edge(s))
- `stub::import::math::ceil` (3 edge(s))
- `call::strip` (3 edge(s))
- `stub::python::ValueError` (2 edge(s))
- `call::read_text` (2 edge(s))
- `file::src/graphician/evaluation_retrieval.py::ranking_metrics` (2 edge(s))
- `call::glob` (2 edge(s))
- `stub::import::time::perf_counter` (2 edge(s))
- `call::get` (2 edge(s))
- `call::resolve` (2 edge(s))

### Incoming

- `file::evaluate/experiment_documentation_ranking.py` (1 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (1 edge(s))
- `file::evaluate/experiment_parent_context.py::experiment` (1 edge(s))
- `file::src/graphician/evaluation.py::_search_quality` (1 edge(s))
- `file::tests/test_eval_reproducibility.py::test_added_sources_are_reported_as_unindexed` (1 edge(s))
- `file::tests/test_eval_reproducibility.py::test_required_symbols_validate_labels` (1 edge(s))
- `file::tests/test_retrieval_evaluation.py::test_legacy_labels_do_not_accept_similar_names_or_ambiguous_symbols` (1 edge(s))
- `file::tests/test_retrieval_evaluation.py::test_definition_provenance_detects_changed_extraction_with_identical_source` (1 edge(s))
- `file::tests/test_retrieval_evaluation.py::test_explicit_file_labels_count_missing_extraction_as_symbol_retrieval_failure` (1 edge(s))
