# Community 140

## Overview

- **Size**: 9 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| graph_freshness | function | src/graphician/interfaces/cli/git.py | 53-89 |
| list_snapshots | method | src/graphician/persistence/store.py | 1167-1171 |
| get_metadata | method | src/graphician/persistence/store.py | 937-940 |
| extraction_freshness | function | src/graphician/interfaces/cli/git.py | 44-50 |
| status | method | src/graphician/persistence/store.py | 1263-1282 |
| ..git | module | . | 1-1 |
| _freshness | function | src/graphician/interfaces/cli/response/__init__.py | 848-852 |
| ...extraction.fingerprint | module | . | 1-1 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_freshness** (criticality: 0.85, depth: 5)

## Dependencies

### Outgoing

- `call::fetchall` (3 edge(s))
- `call::execute` (3 edge(s))
- `call::fetchone` (3 edge(s))
- `call::keys` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::is_dir` (1 edge(s))
- `file::src/graphician/interfaces/cli/git.py::git_commit_hash` (1 edge(s))
- `file::src/graphician/interfaces/cli/git.py::collect_file_hashes` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::get_file_hashes` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `file::src/graphician/extraction/fingerprint.py::extraction_fingerprint` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::_refresh_stored_graph` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_tool_response` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_status` (1 edge(s))
- `file::tests/test_index_extraction_freshness.py::test_extraction_changes_cannot_be_reported_as_fresh` (1 edge(s))
- `file::src/graphician/evaluation_calls.py::evaluate_calls` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::evaluate_retrieval` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_update_locked` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::matches_update_marker` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::load_graph_at` (1 edge(s))
- `file::src/graphician/evaluation.py::_build_performance` (1 edge(s))
