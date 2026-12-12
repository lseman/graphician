# Community 6

## Overview

- **Size**: 20 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| git_commit_hash | function | src/graphician/interfaces/cli/git.py | 30-41 |
| graphician.evaluation | module | . | 1-1 |
| _search_quality | function | src/graphician/evaluation.py | 166-167 |
| _agent_baseline | function | src/graphician/evaluation.py | 347-349 |
| test_eval_cli_accepts_external_checkout_and_configs_from_another_cwd | function | tests/test_eval_reproducibility.py | 39-53 |
| _token_efficiency | function | src/graphician/evaluation.py | 134-138 |
| benchmarks | section | doc::/home/seman/logician/ecosystem/graphician/README.md | 519-519 |
| _stamp_git_head | function | src/graphician/interfaces/cli/watch.py | 218-225 |
| is_ancestor_fn | function | src/graphician/interfaces/cli/response/temporal.py | 277-284 |
| run | function | - | - |
| _source_files | function | src/graphician/evaluation.py | 370-420 |
| subprocess | module | . | 1-1 |
| test_motif_cli_uses_builtin_dispatch | function | tests/test_embedding_search_regressions.py | 62-72 |
| test_architecture_cli_exposes_filtered_and_full_views | function | tests/test_architecture_compiler_regressions.py | 152-163 |
| test_source_corpus_prunes_generated_directories_without_git | function | tests/test_retrieval_evaluation.py | 114-122 |
| test_source_corpus_respects_git_ignores | function | tests/test_retrieval_evaluation.py | 100-111 |
| _call_accuracy | function | src/graphician/evaluation.py | 731-732 |
| is_ancestor_fn | function | src/graphician/interfaces/cli/response/temporal.py | 355-362 |
| get_git_head | function | src/graphician/interfaces/cli/rebuild.py | 215-229 |

## Execution Flows

- **flow::file::src/graphician/evaluation.py::_agent_baseline** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/evaluation.py::_call_accuracy** (criticality: 0.85, depth: 6)
- **flow::file::src/graphician/evaluation.py::_token_efficiency** (criticality: 0.85, depth: 6)
- **flow::file::tests/test_architecture_compiler_regressions.py::test_architecture_cli_exposes_filtered_and_full_views** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_embedding_search_regressions.py::test_motif_cli_uses_builtin_dispatch** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_retrieval_evaluation.py::test_source_corpus_prunes_generated_directories_without_git** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_retrieval_evaluation.py::test_source_corpus_respects_git_ignores** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_eval_reproducibility.py::test_eval_cli_accepts_external_checkout_and_configs_from_another_cwd** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `call::write_text` (5 edge(s))
- `stub::import::json::loads` (3 edge(s))
- `call::strip` (2 edge(s))
- `call::is_file` (2 edge(s))
- `call::lower` (2 edge(s))
- `call::mkdir` (2 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `call::rglob` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::set_metadata` (1 edge(s))
- `stub::import::contextlib::suppress` (1 edge(s))
- `call::append` (1 edge(s))
- `call::split` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `stub::import::os::walk` (1 edge(s))
- `stub::import::shutil::which` (1 edge(s))

### Incoming

- `file::evaluate/experiment_graph_reranking.py::experiment` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_refresh_stored_graph` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_build_full` (1 edge(s))
- `file::src/graphician/interfaces/cli/git.py::graph_freshness` (1 edge(s))
- `file::src/graphician/evaluation.py::run_eval` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_update_locked` (1 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (1 edge(s))
- `file::src/graphician/analysis/quality_baseline.py::changed_files` (1 edge(s))
- `file::src/graphician/evaluation.py::_impact_accuracy` (1 edge(s))
- `file::src/graphician/evaluation.py::_impact_accuracy_learned` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_LexicalBaseline::search` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `file::src/graphician/extraction/jedi/__init__.py::enrich_jedi_calls` (1 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_detect_changes` (1 edge(s))
- `file::evaluate/experiment_documentation_ranking.py::experiment` (1 edge(s))
