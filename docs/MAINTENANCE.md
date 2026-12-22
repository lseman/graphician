# Repository maintenance

Use the cleanup targets below to keep local development artifacts manageable.

Run `make clean-cache` to remove Python tool caches, coverage reports, and
bytecode under source, tests, benchmarks, and evaluation directories.
Run `make clean` to also remove native build output and Python distributions.
Both preserve graph databases, installed native extensions, the virtual
environment, local repository clones, and benchmark evidence. The next native
build after cleanup recompiles dependencies.

`make build` always invokes Cargo so it can check changes across the complete
Rust crate, including deleted sources and dependency changes, before copying
the extension into the Python package.

## Improvement priorities from the 2026-12-21 review

1. **Make change-review freshness reliable.** The local index reported
   `requires_rebuild: true`; `detect_changes` returned no changed files while
   Git showed extensive working-tree changes. Verify base revision and
   working-tree semantics against a fresh index, and distinguish unavailable
   results from an actual clean review. A `minimal_context` query for `Makefile`
   also resolved generated wiki communities rather than the requested file.
2. **Consolidate framework patterns.**
   `src/graphician/analysis/patterns/builtin.py` and
   `src/graphician/extraction/patterns/framework_patterns.py` contain parallel
   large catalogs, including matching React and Express definitions. Check
   callers and model differences before choosing a shared source of truth.
3. **Separate generated documentation from maintained documentation.**
   `docs/wiki/` contains 1,696 tracked generated Markdown files. Consider
   publishing these as documentation artifacts and excluding them from the
   default code-navigation index. Preserve useful documentation and inbound
   links during any migration.
4. **Align local validation with CI.** `make test` excludes a golden-test file
   and a personalized-bias test, while CI runs pytest without those exclusions.
   Confirm whether the exclusions remain necessary, then document or remove
   them. Consider making `make check` check formatting without rewriting files.
5. **Refactor by responsibility.** The existing index flags the explorer's
   large callback in `static/app.js`, CLI `main`, and native extraction and
   persistence routines. Confirm current sizes and behavior before splitting
   them; catalog construction alone is not a complexity defect.

The folder audit found roughly 5.6 GB in `.venv/` and 3.3 GB in `repos/`.
These were retained because their contents may be needed for active work.
Build output and tool caches accounted for roughly 2 GB of reclaimable space.
Existing source changes, benchmark results, and the graph database were retained.

The review used the existing, stale Graphician index for candidate discovery,
then checked relevant files directly. Structural findings are leads, not a
complete correctness review of the uncommitted implementation changes.
