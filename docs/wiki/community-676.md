# Community 676

## Overview

- **Size**: 5 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _entropy_term | function | src/graphician/analysis/communities/infomap.py | 60-67 |
| ranking_metrics | function | src/graphician/evaluation_retrieval.py | 25-38 |
| _infomap_lmdl_delta | function | src/graphician/analysis/communities/infomap.py | 446-511 |
| test_metrics_deduplicate_and_use_all_relevant_labels | function | tests/test_retrieval_evaluation.py | 13-19 |
| log2 | function | - | - |

## Execution Flows

- **flow::file::tests/test_retrieval_evaluation.py::test_metrics_deduplicate_and_use_all_relevant_labels** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `file::graphician-native/src/analysis/core.rs::LcgRng::next` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::python::dict` (1 edge(s))
- `call::get` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/communities/infomap.py::_compute_lmdl` (1 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::_precompute_incremental` (1 edge(s))
- `file::evaluate/compare_issue_localization.py::compare` (1 edge(s))
- `file::evaluate/experiment_explicit_file_paths.py::experiment` (1 edge(s))
- `file::evaluate/experiment_graph_reranking.py::experiment` (1 edge(s))
- `file::evaluate/experiment_issue_title.py::experiment` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_budgeted_context` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `file::src/graphician/analysis/communities/infomap.py::_infomap_local_move` (1 edge(s))
- `file::src/graphician/analysis/dedup/normalize.py::shannon_entropy` (1 edge(s))
- `file::src/graphician/evaluation.py::_impact_accuracy_learned` (1 edge(s))
