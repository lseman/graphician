# Community 874

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| items | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/extraction/manifests/cargo_toml.py::extract_file` (7 edge(s))
- `file::src/graphician/analysis/python_statement_slice.py::_Analysis::try_flow` (5 edge(s))
- `file::src/graphician/analysis/communities/split.py::split_oversized` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::clone` (4 edge(s))
- `file::src/graphician/extraction/library_stubs/__init__.py::_build_stub_lookup` (4 edge(s))
- `file::src/graphician/persistence/delta.py::apply_delta` (4 edge(s))
- `file::src/graphician/analysis/communities/nodes.py::compute_centrality` (3 edge(s))
- `file::src/graphician/analysis/communities/quality.py::community_quality` (3 edge(s))
- `file::src/graphician/analysis/coverage.py::graph_coverage` (3 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_corpus_provenance` (3 edge(s))
- `file::src/graphician/extraction/incremental.py::graph_delta` (3 edge(s))
- `file::src/graphician/extraction/manifests/package_json.py::extract_file` (3 edge(s))
- `file::src/graphician/interfaces/cli/response/architecture.py::_community_summaries` (3 edge(s))
- `file::evaluate/audit_entity_flow.py::audit` (2 edge(s))
- `file::evaluate/audit_statement_query.py::audit` (2 edge(s))
