# Community 104

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_checkout_override_rejects_ambiguous_multiple_configs | function | tests/test_eval_reproducibility.py | 72-79 |
| load | function | - | - |
| load_all_configs | function | src/graphician/evaluation.py | 60-63 |
| run_eval | function | src/graphician/evaluation.py | 66-120 |
| load_config | function | src/graphician/evaluation.py | 47-57 |
| test_call_accuracy_is_available_through_eval_runner | function | tests/test_call_accuracy_evaluation.py | 88-96 |
| test_missing_index_fails_before_creating_reports_or_database | function | tests/test_eval_reproducibility.py | 56-64 |

## Execution Flows

- **flow::file::tests/test_call_accuracy_evaluation.py::test_call_accuracy_is_available_through_eval_runner** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_eval_reproducibility.py::test_checkout_override_rejects_ambiguous_multiple_configs** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_eval_reproducibility.py::test_missing_index_fails_before_creating_reports_or_database** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::exists` (3 edge(s))
- `call::write_text` (2 edge(s))
- `stub::import::pytest::raises` (2 edge(s))
- `call::mkdir` (2 edge(s))
- `stub::python::ValueError` (2 edge(s))
- `call::get` (2 edge(s))
- `call::glob` (1 edge(s))
- `call::extend` (1 edge(s))
- `call::rebuild_embeddings` (1 edge(s))
- `call::embedding_stats` (1 edge(s))
- `call::is_file` (1 edge(s))
- `call::join` (1 edge(s))
- `file::src/graphician/evaluation.py::_write_results` (1 edge(s))
- `file::src/graphician/evaluation.py::_search_quality` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/manifests/cargo_toml.py::extract_file` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_eval` (1 edge(s))
- `file::tests/test_eval_reproducibility.py::test_empty_config_directory_does_not_report_success` (1 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (1 edge(s))
- `file::evaluate/experiment_documentation_ranking.py` (1 edge(s))
- `file::evaluate/experiment_graph_reranking.py` (1 edge(s))
- `file::evaluate/experiment_parent_context.py` (1 edge(s))
