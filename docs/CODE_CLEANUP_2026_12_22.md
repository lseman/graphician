# CLI cleanup — 2026-12-22

Argument definitions now live in `interfaces/cli/arguments.py`; command execution
remains in `interfaces/cli/__init__.py`. This reduces the main module from 1,327
to 917 lines without introducing command classes, a plugin system, or another
registration layer.

`interfaces/cli/refresh.py::scan_sources` now performs the file scan shared by
build, update, hook rebuilds, and the watcher. It clears previous extraction
inputs, hashes discovered files, and retains changed bytes for extraction.
Hook rebuilds now reuse those bytes too. The existing store method compares the
hashes in all four paths, replacing the duplicate comparison loops.

Removed the unused CLI `_node_to_dict` and `_hash` helpers, the watcher's unused
`_file_hash` helper, the redundant hidden-directory filter, and a store-opening
branch whose outcomes were identical. The watcher documentation now describes
its required OS event backend rather than the deleted polling implementation.

The undocumented argv rewriting for the former Rust command hierarchy is gone.
Use the documented flat commands, for example `graphician update`,
`graphician impact`, and `graphician install`; `graphician build update` and
`graphician analysis impact` are no longer accepted aliases.

Validation: the complete Python suite passes 1,938 tests; Ruff and mypy pass.
Two source-scan regression tests cover repeated scans, changed-byte retention,
deletion, and files disappearing after discovery. Existing tests cover builds,
updates, hooks, watcher refresh, locks, and MCP installation.
