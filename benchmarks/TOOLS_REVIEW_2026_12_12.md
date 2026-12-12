# Tools review and exact fuzzy-search optimization

Reviewed 2026-12-12. Existing uncommitted implementation and benchmark work was
preserved. This report describes the additional change in this pass.

## Comparison and priorities

| Tool | Evidence inspected | Implication for Graphician |
|---|---|---|
| CodeGraph | Checkout `9eb93750a29fdb5828935cb4988b71dc7406df75`, `src/ui-server/api/search.ts`, existing executable comparison | Its palette combines bounded substring/FTS candidates and exact-name definitions. Prior stdlib measurements show roughly 69 ms versus Graphician's 249 ms. Avoiding full-node materialization is the highest-priority performance experiment. |
| Graphify | Checkout `464e551a0dea57f821965c5b2085ab0aa99dfc53`, `graphify/serve.py` trigram construction and intersection | Cached field projections and candidate filtering are already reflected in Graphician. Graphify eagerly constructs postings; Graphician's existing scoring path constructs requested postings lazily. Preserve deterministic ordering and full-scan parity when changing either. |
| Codebase Memory MCP | Checkout `b3668897a457032cb0217a8e2fe6dd534016201f`, README architecture and resolution descriptions | Shared watchers, native storage queries, runtime trace ingestion and broader language/type-resolution coverage deserve evaluation. These are documented capabilities, not executable performance or accuracy results from this pass. |
| GitNexus | [README](https://github.com/abhigyanpatwari/GitNexus), [hybrid search implementation](https://github.com/abhigyanpatwari/GitNexus/blob/main/gitnexus/src/core/search/hybrid-search.ts), retrieved 2026-12-12 | Uses BM25 and semantic reciprocal-rank fusion and exposes execution-flow query, context, impact, trace and diff tools. Graphician already has these broad retrieval channels and graph operations. Flow-aware ranking and matched agent-task evaluation are more useful next investigations than adding another fusion layer. GitNexus was source-reviewed, not installed or benchmarked. |

The older competitiveness report predates the existing lightweight search loader
and CLI entrypoint. Use `GAP_FIXES_2026_12_12.md` for the more recent baseline:
roughly 69 ms on Graphician's package, 249 ms on the independent stdlib scope.
None of these reports establishes universal parity or superiority.

Next experiments, in order:

1. Persist candidate indexes and fetch source/node records only for candidates.
   Preserve short-query, typo, IDF, content and semantic-channel behavior; compare
   complete responses before accepting a faster path. The current loader still
   reconstructs every node on each fresh-process search.
2. Add an executable GitNexus adapter and Codebase Memory MCP runs on the same
   frozen source copies, recording version, input hashes and output contracts.
3. Measure incremental edits and persistent-server latency separately from CLI
   startup, including process-tree memory and watcher freshness.
4. Use held-out localization and change-impact tasks with negative call labels,
   especially callbacks, ambiguous dispatch and language constructs absent from
   the existing structural fixtures. Feature lists do not demonstrate accuracy.

## Implemented in this pass

Profiling the current lightweight CLI on the saved package index found repeated
scalar edit-distance work in fuzzy candidate scoring. Replaced the nested-loop
Levenshtein implementation with Myers bit vectors using Python arbitrary-precision
integers. This computes the same Unicode code-point distance, including strings
longer than a machine word. No dependency, schema or retrieval policy changed.

The test oracle independently computes scalar dynamic programming. It checks all
14,641 pairs of strings of lengths zero through four over `abé`, and seeded
Unicode/NUL inputs around 32-, 64- and 128-bit boundaries through length 256.
Existing native/Python signal parity and complete search-response tests also pass.

## Fresh-process measurements

Seven alternating before/after repetitions for each of three literal queries per
scope: 21 samples per variant per scope, 168 processes total. Identical saved
indexes isolate this pass from the earlier extraction changes. All 168 complete
JSON responses matched their workload/query baseline, including scores and order.
The before package was copied from the working tree immediately before this edit.
OS caches were not flushed. Times include command startup and JSON output.

| Saved scope | Before median ms | After median ms |
|---|---:|---:|
| Graphician package | 70.0 | 62.4 |
| Requests | 37.3 | 36.3 |
| Ky | 34.8 | 34.6 |
| Independent stdlib | 250.6 | 248.3 |

The package sample improves about 11%; small-scope and stdlib differences are
minor and do not support a broad speedup claim. No memory reduction was observed.
The stdlib result confirms full-node loading/scanning remains a significant gap.
Competitors were not rerun in this pass; historical timings are context only.

Validation: 2,419 Python tests passed (`pytest -q --no-cov`), targeted Ruff and
mypy passed, and `git diff --check` passed. Raw samples and commands are in
`results/fuzzy-search-2026-12-12.json` and
`results/fuzzy-search-stdlib-2026-12-12.json`. Reproduce using
`benchmark_cold_search.py` with a preserved baseline package and the database
paths recorded in those reports.
