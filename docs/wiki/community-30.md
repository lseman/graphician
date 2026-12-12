# Community 30

## Overview

- **Size**: 35 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| locked_build | function | tests/test_hook_rebuild_lock.py | 47-50 |
| locked_save | function | tests/test_watch_extraction_refresh.py | 52-55 |
| test_watcher_refreshes_under_lock_then_preserves_no_change_fast_path | function | tests/test_watch_extraction_refresh.py | 39-69 |
| locked_build | function | tests/test_watch_extraction_refresh.py | 44-48 |
| _file_lock | function | src/graphician/interfaces/cli/rebuild.py | 122-153 |
| locked_update | function | tests/test_hook_rebuild_lock.py | 42-45 |
| get_context | function | - | - |
| test_multiple_hook_processes_and_a_drainer_preserve_every_path | function | tests/test_pending_change_queue.py | 53-77 |
| close | method | tests/test_jsonl_worker.py | 74-80 |
| locked_update | function | tests/test_foreground_index_lock.py | 43-46 |
| suppress | function | - | - |
| locked_save | function | tests/test_hook_rebuild_lock.py | 52-55 |
| locked_build | function | tests/test_foreground_index_lock.py | 38-41 |
| test_failed_hook_update_requeues_drained_paths | function | tests/test_hook_rebuild_lock.py | 65-81 |
| locked_save_incremental | function | tests/test_foreground_index_lock.py | 53-56 |
| paused_read | function | tests/test_pending_change_queue.py | 23-28 |
| test_queued_deletion_removes_previously_indexed_symbols | function | tests/test_watch_extraction_refresh.py | 116-123 |
| flock | function | - | - |
| _run_update | function | src/graphician/interfaces/cli/watch.py | 121-140 |
| queue_pending_changes | function | src/graphician/interfaces/cli/rebuild.py | 36-52 |
| test_append_during_drain_is_returned_now_or_remains_queued | function | tests/test_pending_change_queue.py | 16-44 |
| test_foreground_writer_waits_then_extracts_under_project_lock | function | tests/test_foreground_index_lock.py | 21-78 |
| rebuild_lock | function | src/graphician/interfaces/cli/rebuild.py | 108-118 |
| test_busy_watcher_does_not_drain_existing_pending_work | function | tests/test_watch_extraction_refresh.py | 88-102 |
| ThreadPoolExecutor | function | - | - |
| drain_pending_changes | function | src/graphician/interfaces/cli/rebuild.py | 55-78 |
| Event | function | - | - |
| test_failed_refresh_requeues_pending_paths_and_preserves_old_index | function | tests/test_watch_extraction_refresh.py | 72-85 |
| test_hook_holds_rebuild_lock_during_extraction_and_persistence | function | tests/test_hook_rebuild_lock.py | 32-61 |
| test_unrelated_queued_paths_do_not_abort_project_updates | function | tests/test_watch_extraction_refresh.py | 105-113 |
| boost_thread | class | <cpp-stdlib:boost_thread> | 0-0 |
| locked_save | function | tests/test_foreground_index_lock.py | 48-51 |
| test_busy_hook_queues_work_without_starting_another_update | function | tests/test_hook_rebuild_lock.py | 84-95 |

## Execution Flows

- **flow::file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock::locked_build** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock::locked_save** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock::locked_save_incremental** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_foreground_index_lock.py::test_foreground_writer_waits_then_extracts_under_project_lock::locked_update** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_hook_rebuild_lock.py::test_busy_hook_queues_work_without_starting_another_update** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_hook_rebuild_lock.py::test_failed_hook_update_requeues_drained_paths** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_hook_rebuild_lock.py::test_hook_holds_rebuild_lock_during_extraction_and_persistence** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_hook_rebuild_lock.py::test_hook_holds_rebuild_lock_during_extraction_and_persistence::locked_build** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_hook_rebuild_lock.py::test_hook_holds_rebuild_lock_during_extraction_and_persistence::locked_save** (criticality: 0.65, depth: 3)

## Dependencies

### Outgoing

- `call::setattr` (7 edge(s))
- `call::load_graph` (6 edge(s))
- `call::find_by_qname` (5 edge(s))
- `call::get_metadata` (4 edge(s))
- `call::build` (3 edge(s))
- `call::save` (3 edge(s))
- `call::write_text` (3 edge(s))
- `call::mkdir` (3 edge(s))
- `stub::rust::diesel` (3 edge(s))
- `stub::import::pathlib::Path` (3 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore` (3 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::main` (3 edge(s))
- `stub::import::pytest::raises` (3 edge(s))
- `call::result` (3 edge(s))
- `call::append` (2 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/watch.py::_queue_file_changes` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::cmd_rebuild` (2 edge(s))
- `file::src/graphician/interfaces/cli/__init__.py::_cmd_rebuild_locked` (2 edge(s))
- `file::src/graphician/extraction/parallel.py::extract_in_processes` (1 edge(s))
- `file::evaluate/reproduce_sqlite_interop.py::reproduce` (1 edge(s))
- `file::src/graphician/_extract/extractors.py::_parse_properties` (1 edge(s))
- `file::src/graphician/extraction/suppress_list.py::SuppressList::__init__` (1 edge(s))
- `file::src/graphician/extraction/suppress_list.py::SuppressList::add_pattern` (1 edge(s))
- `file::src/graphician/interfaces/cli/postinstall.py::main` (1 edge(s))
- `file::src/graphician/interfaces/cli/rebuild.py::apply_resource_limits` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_stamp_git_head` (1 edge(s))
- `file::src/graphician/persistence/store.py::GraphStore::__del__` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::cmd_watch` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_watch_event_driven` (1 edge(s))
- `file::src/graphician/interfaces/cli/watch.py::_watch_polling` (1 edge(s))
