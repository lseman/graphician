# Competitiveness check, 2026-12-12

**Verdict:** Graphician is competitive on these structural coverage and indexing workloads. CodeGraph has the strongest fresh-process query latency. Graphician has neither universal coverage parity nor a universal memory advantage.

Our tool is the Graphician working tree in this repository. Two executable matrices were measured: installed CodeGraph 1.6.2 / Graphify 0.9.65, and the supplied source checkouts CodeGraph 1.6.7 / Graphify 0.9.129. The main tables below use the newer checkout versions. Graphician and checkout Graphify use Python 3.12.14; checkout CodeGraph uses the same Node 24.16.0 runtime as the installed distribution.

## Method

- Four frozen source scopes: the controlled language suite, Requests source package (19 files), Ky source (31 files), and the current Graphician Python package (195 files, 1,912,666 bytes). This package is a larger development input, not an independent held-out project.
- Three clean builds per tool per scope. Tool order rotates across repetitions. Every tool receives identical source copies. Coverage is checked for stability across builds, and every input source hash is verified again after all queries.
- Three literal queries per scope, each in three fresh processes: nine samples per tool per scope. Seven additional `--help` processes per tool provide a bare command-startup proxy.
- Wall time is measured around the actual command inside a separate Python wrapper; wrapper startup is excluded. Linux child peak RSS measures the largest waited process, not simultaneous process-tree memory.
- Filesystem caches are not flushed. “Cold” means a new process, not a cold machine. The startup proxy does not include graph loading; fresh-query costs include startup, loading, search and output encoding.
- Graphician uses one extraction worker; Graphify uses `--code-only --no-cluster`. Work and query outputs differ: Graphify returns a budgeted BFS subgraph, whereas Graphician and CodeGraph return search hits. Latency is not an equal-quality retrieval comparison.

## Coverage

| Measurement | Graphician | CodeGraph 1.6.7 | Graphify 0.9.129 |
|---|---:|---:|---:|
| Controlled definitions | 75/75 | 74/75 | 74/75 |
| Controlled direct calls | 19/19 | 19/19 | 19/19 |
| Unexpected controlled call pairs | 0 | 0 | 0 |
| Controlled inheritance | 10/10 | 10/10 | 10/10 |
| Requests physical declarations | 300/320 | 320/320 | 300/320 |
| Requests unique API identities | 300/300 | 300/300 | 300/300 |
| Ky labeled definitions | 12/12 | 12/12 | 12/12 |
| Ky positive direct calls | 4/4 | 4/4 | 3/4 |
| Ky forbidden direct-call pairs present | 0/4 | 3/4 | 3/4 |
| Larger Python physical declarations | 1,615/1,615 | 1,615/1,615 | 1,614/1,615 |

The controlled suite covers 13 language cases plus extension variants. Both competitors miss the standalone `.pyi` fixture. This does not establish overall language breadth parity: the alternatives support languages outside this suite. Graphician and Graphify merge Requests overload declarations; CodeGraph keeps them separate. Graphify misses the nested `_Candidate` declaration inside `graphician/analysis/paths.py::find_top_paths`.

Under the explicit direct lexical call contract, Ky callback-body calls must not be attached to the containing factory. The three forbidden pairs remain present in the newer competitor checkouts. These few labels cannot establish whole-project precision, and broader reachability summaries serve a different purpose. Requests/Ky call labels and the controlled cases are development labels; no held-out retrieval relevance, compiler semantic accuracy or agent task success was scored.

## Repeated clean builds

Milliseconds; median of three runs.

| Input | Graphician | CodeGraph | Graphify |
|---|---:|---:|---:|
| controlled | 104 | 301 | 165 |
| requests | 199 | 402 | 419 |
| ky | 172 | 369 | 281 |
| medium_python | 1164 | 1363 | 3190 |

Graphician is fastest on these default-build scopes, including the larger Python scope. This does not establish a large-repository scaling advantage; the largest source input here is only about 1.9 MB. Graphify clustering is disabled, and no optional LLM enrichment or learned embedding services are configured.

## Fresh-process latency

Milliseconds; query medians across nine fresh processes per scope.

| Input | Graphician | CodeGraph | Graphify |
|---|---:|---:|---:|
| controlled | 71 | 67 | 76 |
| requests | 82 | 69 | 91 |
| ky | 78 | 68 | 81 |
| medium_python | 154 | 69 | 188 |
| Bare `--help` startup proxy | 69 | 55 | 34 |

CodeGraph is faster on every fresh-query scope. On the larger input, Graphician is about 2.2× slower (154 vs 69 ms), while faster than Graphify (188 ms). The bare startup proxy also shows remaining Graphician startup overhead. Larger Graphician-only saved-index measurements from the preceding iteration found graph loading near 1.8 seconds and an isolated first search near 0.52 seconds on 58K nodes; those are not competitor comparisons and are excluded from this table.

## Query-process peak memory

MiB; median largest-process peak RSS across the same nine query processes. Build peak memory is not measured.

| Input | Graphician | CodeGraph | Graphify |
|---|---:|---:|---:|
| controlled | 34.8 | 95.3 | 37.8 |
| requests | 38.1 | 95.6 | 40.5 |
| ky | 37.4 | 95.1 | 38.8 |
| medium_python | 63.3 | 95.8 | 55.5 |

Graphician uses less query-process memory than CodeGraph throughout this matrix. Its small-scope memory is also lower than Graphify, but Graphify wins the larger Python scope (55.5 vs 63.3 MiB). Different graph content and returned context sizes matter; this is not an equivalent-work memory-efficiency proof.

## Installed-version cross-check

The installed matrix shows why versions and packaging matter. On the larger Python scope:

| Installed executable | Clean build median ms | Fresh query median ms | Physical declarations |
|---|---:|---:|---:|
| graphician | 1162 | 156 | 1615/1615 |
| codegraph | 854 | 85 | 1615/1615 |
| graphify | 2199 | 232 | 1611/1615 |

Installed CodeGraph is faster to index this scope than Graphician. Source-build and installed distributions differ in version, packaging and runtime environment; differences between these matrices should not be called version regressions. Graphify 0.9.129 recovers all Requests API identities, correcting the missing API observed in 0.9.65.

## Priority gaps

1. Reduce full graph loading and fresh CLI query overhead; CodeGraph remains the clear competitor to beat here.
2. Preserve overload declarations separately while keeping canonical implementations for resolution.
3. Evaluate languages and projects outside the development fixtures, especially those outside our 13 adapters.
4. Add matched end-to-end persistent-server, incremental-update, build-memory and large-project benchmarks. Existing warm Graphician query-entry measurements are not comparable to fresh competitor CLI processes.

Codebase Memory MCP remains outside this executable comparison. No overall superiority, complete semantic coverage or held-out task-success claim is supported. All 72 indexing runs succeeded (36 per matrix); all 216 query commands and 42 startup commands succeeded; sources remained unchanged and repeated coverage was stable. The five common oracle/adapter regression tests and targeted Ruff passed.

## Artifacts and reproduction

Raw reports: `results/competitive-checkouts-2026-12-12.json` and `results/competitive-installed-2026-12-12.json`. Both include all timing samples, ranges, p95, versions, source hashes, per-run missing declarations, query commands and source-checkout commits. Full manifests, indexes and stdout/stderr remain in `/tmp/graphician-{checkout-competitiveness,competitiveness-check}`.

```bash
.venv/bin/python benchmarks/competitive_check.py \
  --workspace /tmp/new-competitive-check \
  --requests /tmp/graphician-comparison-requests \
  --ky /tmp/graphician-comparison-ky
```

For the checkout matrix, CodeGraph was built with `npm ci --ignore-scripts` and `npm run build` in `repos/codegraph`, then launched using Node 24.16.0 and its `dist/bin/codegraph.js`. Graphify was installed editable into `/tmp/graphify-checkout-env`. Wrappers in `/tmp/graphician-competitor-checkout-bin` select these tools without replacing the installed commands. Reproduce with that directory first on `PATH`, or construct equivalent wrappers around the pinned source checkouts. Source commits are recorded in the raw reports.
