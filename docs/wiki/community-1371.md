# Community 1371

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| stat | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/interfaces/transport/cache.py::_DbFingerprint::capture` (2 edge(s))
- `file::src/graphician/interfaces/cli/response/__init__.py::_database_stamp::stamp` (1 edge(s))
- `file::tests/test_response_cache_freshness.py::test_cached_query_observes_wal_commit_with_unchanged_main_database` (1 edge(s))
- `file::tests/test_response_cache_freshness.py::test_cached_query_observes_atomic_replacement_with_preserved_mtime` (1 edge(s))
- `file::tests/test_response_cache_freshness.py::test_file_symlink_queries_observe_the_target_databases_wal` (1 edge(s))
- `file::tests/test_watch_extraction_refresh.py::test_busy_watcher_does_not_drain_existing_pending_work` (1 edge(s))
