# Five source-inspired improvements, 2026-12-12

Implemented the five requested directions without adding a dependency or changing
the search ranking policy. The strongest measured gains are fresh CLI search and
bounded declaration updates. Some work moves to indexing, and comment-only
updates do not show a meaningful speedup.

## Changes

1. **Database search candidates.** `persistence/search_projection.py` persists the
   lexical scorer's normalized inputs in SQLite. Queries select a superset of
   possible matches and hydrate node properties/source only for scored candidates
   and other retrieval-channel hits. Global IDF, canonical dense node IDs, fuzzy
   refinement, ordering, content fallback and semantic votes remain unchanged.
   Descriptive/subsequence fallbacks can materialize the complete snapshot.
   The direct `search` CLI uses this view; existing in-memory/persistent-server
   graph APIs retain their behavior. Candidate matching and IDF counting still
   scan projection fields in SQLite; this is not a logarithmic search claim.

2. **Selective declaration resolution.** `extraction/incremental.py` derives a
   conservative dependency closure from saved raw interfaces, including unresolved
   names, alias/original import names, forwarding files, wildcard imports and
   public export names. Changed declarations in existing files can reopen affected
   unchanged callers instead of reconstructing every contribution. Other files
   contribute their saved interfaces. The same transactional delta machinery
   applies the resolved difference. File additions/deletions, import/type/export-map
   changes that cannot be proven local, document mentions, mixed-language FFI
   boundaries and closures over 25 files retain the clean-rebuild path. This is
   deliberately bounded support, not universal incremental semantic resolution.

3. **Stage-specific cache identities.** Parser fragments have a separate fingerprint
   from resolved graph output and retrieval projections. Python call/type/cross-
   language resolver changes can replay unchanged raw fragments; query-ranking
   changes do not invalidate parsing. Actual grammar/backend artifacts and parser
   dependencies remain part of the parser identity. The package version alone no
   longer invalidates content-identical parser code. Build/update/watch reuse the
   parser cache on resolver-only changes. Old indexes without parser identity
   migrate through the conservative rebuild path. Mixed parser/resolver modules
   such as `pipeline.py` remain conservative dependencies.

4. **Reusable resolver indexes.** An old/new delta comparison shares import-token,
   scoped-import and receiver-parent indexes when structural evidence agrees.
   These contain strings rather than another graph's node IDs and are read-only
   by resolver contract. A one-shot context is consumed at resolution entry;
   nothing survives into unrelated updates. Graph-specific definition IDs,
   bindings and receiver inference remain local. This is snapshot reuse, not a
   process-global mutable resolver cache.

5. **Less repeated I/O and allocation.** Hashing and native/Python parsers consume
   one scoped immutable byte snapshot in serial/thread extraction. A fallback
   parser sees the same bytes as the native attempt. CLI/watch reuse collected
   hashes, cache replay avoids re-reading unchanged files, and fresh builds do
   not preload the entire source tree merely to test nonexistent cache entries.
   Request buffers are cleared after builds/watch phases. Process workers retain
   their own filesystem reads rather than adding byte-buffer IPC. Native resolver
   transfer now iterates primitive edge IDs, avoiding redundant typed-ID objects.
   No persistent mtime/size shortcut was introduced.

## Correctness boundaries

- SQLite triggers invalidate derived fields for node membership/name/kind/path
  changes. Body/property-only writes leave lexical fields reusable while lazy
  payloads read the current snapshot. Canonical fields are reconstructed after
  invalidation, including ordinal changes caused by sparse/deleted database IDs.
- A private read transaction pins candidate fields, IDF and node bodies to the
  same generation. A publication between preparation and snapshot acquisition
  retries; sustained churn falls back to full loading. Uncommitted caller writes
  use the caller's connection and full view. Very long queries avoid SQLite
  expression limits through the general path. Reusing a query view with another
  query also falls back safely.
- Alias, default-export and forwarding-file regressions compare updates with
  clean builds and assert the expected JavaScript call edges. Import/type/document
  guards and existing native/Python resolver parity tests remain active.

## Measurements

Python 3.12.14, existing native backend, same saved indexes/source manifests as the
preceding comparison. Source hashes and native artifact hash are in the raw JSON.
Before package: `/tmp/graphician-five-improvements-baseline`. OS caches were not
flushed; “cold” means a fresh process. Timed workloads ran sequentially.

### Fresh-process search on prepared indexes

Three literal queries per scope, seven alternating before/after repetitions:
21 samples per variant per scope, **84 commands total**. All complete JSON
responses, including IDs, scores, order and evidence, are identical.

| Scope | Before median ms | After median ms | Before query RSS MiB | After query RSS MiB |
|---|---:|---:|---:|---:|
| Saved Graphician package | 62.3 | 36.5 | 36.3 | 27.1 |
| Independent 602-file stdlib | 246.3 | 43.5 | 90.1 | 28.7 |

The stdlib literal-query workload is about **5.7× faster** with approximately
**68% lower query-process peak RSS**. These are direct CLI costs, not persistent
MCP transport measurements or held-out retrieval-quality scores. Embedding-channel,
Unicode, typo, description, empty and short-query response parity is additionally
covered by regression tests; the latency table measures literal queries only.

### Preparing an older index

Three fresh copies of the baseline stdlib database, same literal query. Each copy
has no prepared search projection. All before/first/prepared responses match.

| Command state | Median ms |
|---|---:|
| Baseline search | 244.8 |
| First new search, including projection creation | 151.1 |
| Subsequent fresh-process search with projection | 43.0 |

Normal new builds prepare the projection during publication. Existing indexes
pay this preparation cost once, not on every new CLI process.

### Update and indexing costs

Both variants build the same source snapshot, then alternate update order.
Declaration edits add/replace a simple top-level function in `asyncio/tasks.py`;
comment edits append/replace a module comment. Three declaration pairs and five
comment pairs were measured. Complete canonical graph contents match after both
clean-build pairs and after all **16 update commands**: node fields/properties/
source and edge endpoints/kinds/confidence/properties/multiplicity. Internal row
IDs and temporal stamps are excluded.

| Workload | Before median ms | After median ms |
|---|---:|---:|
| Declaration changes | 3,890 | 1,180 |
| Comment-only changes | 1,003 | 1,018 |

Declaration updates are about **3.3× faster** on this workload. Comment changes
are effectively unchanged; no standalone speedup is claimed for shared indexes
or primitive iteration. The suite tests their behavior as part of the combined
implementation rather than attributing the gains to a single micro-optimization.

The two clean-build pairs were 6.01→6.34 s and 5.98→6.40 s. Those are single samples
per experiment, not a repeated build-performance distribution, but expose an
observed **0.3–0.4 s additional indexing cost**. The clean database grows from
about **41.3 to 44.0 MiB**, approximately **2.7 MiB** for derived retrieval data.
No clean-build speedup or universal memory advantage is claimed. These database
sizes omit Git revision stamps because this before/after harness uses a plain
source directory; they should not be compared directly with older Git-initialized
comparison artifacts.

## Validation and reproduction

**2,443 Python tests passed** (`pytest -q --no-cov`). Targeted Ruff and mypy checks
passed. Lock tests now assert extraction/persistence ownership on incremental
paths, rather than assuming every declaration change must invoke a full build.
A forced extraction failure still preserves the previous index and releases the
project lock. Stage-invalidation tests prove resolver-only upgrades do not parse
unchanged files; source-read tests verify scoped bytes and one read per project
file on the tested update path.

Raw reports:

- `results/five-improvements-search-2026-12-12.json`
- `results/five-improvements-declarations-2026-12-12.json`
- `results/five-improvements-comments-2026-12-12.json`
- `results/five-improvements-migration-2026-12-12.json`

Reproduce CLI comparisons with `benchmarks/benchmark_cold_search.py`. Use
`python -m benchmarks.benchmark_incremental --edit-kind declaration` for declaration
changes, or its default comment mode. The report records package/database paths,
all commands, distributions and graph/result hashes. Full logs/indexes remain in
`/tmp/graphician-five-confirmed-search`, `/tmp/graphician-five-release-declarations`,
`/tmp/graphician-five-release-bodies` and `/tmp/graphician-five-release-migration`.
The inputs come from the frozen `/tmp/graphician-five-tool-run/manifest.json`.
