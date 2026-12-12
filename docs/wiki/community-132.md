# Community 132

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_context_pack_and_related_responses_follow_graph_neighborhood | function | tests/test_response_operations_contracts.py | 108-123 |
| _score_match | function | src/graphician/interfaces/cli/response/search.py | 170-198 |
| _ids_match | function | src/graphician/interfaces/cli/response/search.py | 221-225 |
| handle_context_pack | function | src/graphician/interfaces/cli/response/search.py | 37-110 |
| _fuzzy_match | function | src/graphician/interfaces/cli/response/search.py | 201-204 |
| _tokenize | function | src/graphician/analysis/search/vocabulary.py | 45-47 |
| findall | function | - | - |
| test_search_response_scores_exact_prefix_substring_and_fuzzy_matches | function | tests/test_response_operations_contracts.py | 95-105 |
| find_related_json | function | src/graphician/interfaces/cli/response/search.py | 113-164 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/search.py::handle_context_pack** (criticality: 0.90, depth: 6)
- **flow::file::tests/test_response_operations_contracts.py::test_context_pack_and_related_responses_follow_graph_neighborhood** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_response_operations_contracts.py::test_search_response_scores_exact_prefix_substring_and_fuzzy_matches** (criticality: 0.65, depth: 6)
- **flow::file::src/graphician/interfaces/cli/response/search.py::_score_match** (criticality: 0.55, depth: 1)

## Dependencies

### Outgoing

- `call::lower` (3 edge(s))
- `file::tests/test_response_operations_contracts.py::_graph` (2 edge(s))
- `call::startswith` (2 edge(s))
- `call::append` (2 edge(s))
- `call::get` (2 edge(s))
- `call::nodes` (2 edge(s))
- `call::node` (2 edge(s))
- `call::add` (2 edge(s))
- `call::find_by_qname` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::endswith` (1 edge(s))
- `call::keys` (1 edge(s))
- `call::popleft` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/search.py::_in_ids` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/search.py::_out_ids` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/search/search.py::token_overlap_search` (1 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (1 edge(s))
- `file::src/graphician/analysis/search/vocabulary.py::_search_tokens` (1 edge(s))
- `file::src/graphician/evaluation_bm25.py::_terms` (1 edge(s))
- `file::src/graphician/extraction/documents/markdown.py::_extract_markdown_fallback` (1 edge(s))
