# Graphician improvements, 2026-12-12

Implemented broader structural extraction, faster cold search and CLI startup, and C++ inheritance fixes. This is a development regression comparison against the pre-change working tree at `5301437`, not a held-out accuracy evaluation. Existing comparison sources and labels were retained unchanged.

## Changes

- Added built-in Ruby, PHP, C#, Kotlin, Swift and Lua adapters, grammar dependencies, CLI selection flags and extraction fingerprint dependencies. Adapters record definitions, namespace/package scope, static import dependencies, lexical call ownership, closures and base types. Callable parameters are retained as shadowing evidence instead of binding to same-named functions.
- Populated scoring trigram postings on demand rather than materializing every trigram for every node before the first search. Paused cyclic collection during bulk index construction using the existing graph GC context. Cache invalidation and IDF/scoring rules remain unchanged.
- Deferred NumPy, NetworkX and community acceleration imports until their operations execute. A fresh-process regression test prevents simple CLI imports from initializing these runtimes.
- Fixed unnamed C++ base-class clauses in Python and Rust, including class/struct, multiple, qualified and template bases.
- Preferred the native extension bundled with this package over a legacy standalone installation, which previously masked the rebuilt native fixes.

## Coverage

| Controlled measurement | Before | After |
|---|---:|---:|
| Definitions | 46/75 | 75/75 |
| Direct function calls | 13/19 | 19/19 |
| Unexpected function-call pairs | 0 | 0 |
| Inheritance | 4/10 | 10/10 |

Requests retains 300/300 API identities and 300/320 physical declarations; overload merging remains. Ky retains 12/12 labeled definitions, 4/4 positive direct calls and 0/4 forbidden direct-call pairs. Competitor runs remain available in the raw report: CodeGraph and Graphify each recover 74/75 controlled definitions. New independent regression cases cover callback owners in all six added languages, callable parameter shadowing, namespace headers, imports, Unicode, language filtering and persistence.

## Small-repository command timings

Each build is one fresh process. Queries use three literals per scope, each in three fresh processes; values below are medians across the nine query processes. OS caches may be warm.

| Input | Build before → after | CLI query before → after |
|---|---:|---:|
| controlled | 165 → 109 ms | 140 → 74 ms |
| requests | 261 → 211 ms | 156 → 87 ms |
| ky | 247 → 176 ms | 152 → 81 ms |

Graphician now parses six more languages in the controlled build. Graphify uses `--code-only --no-cluster`; competitors return different query output contracts, so these numbers are command costs rather than equivalent-quality retrieval rankings. Codebase Memory MCP has no installed executable and remains unmeasured.

## Repeated isolated cold search and memory

Three alternating before/after pairs, each in a fresh Python process, on the same saved CodeGraph-source index (58,415 nodes, 256,028 edges), literal query `search`, limit 10. All six complete result hashes match. These measurements include graph loading and the first search separately; they exclude interpreter startup. Peak RSS covers the whole process, including imports and graph loading.

| Measurement | Before median (range) | After median (range) |
|---|---:|---:|
| Graph load ms | 1878.8 (1868.3–1894.4) | 1781.3 (1772.3–1781.4) |
| First search ms | 1588.9 (1575.8–1598.4) | 523.3 (521.0–527.5) |
| Peak RSS MiB | 693.2 (693.1–693.7) | 623.8 (623.3–624.1) |

The median first search is about 3× faster and peak RSS about 10% lower. Graph loading still takes roughly 1.8 seconds; this remains a meaningful cold-start cost.

## Broader query regression

The unchanged three saved indexes span 26K–67K nodes and 118K–282K edges. Twelve queries per index, seven warm repetitions per query. All 36 top-10 records (including scores and evidence) match the baseline, and all 15 source/context-budget/edge-endpoint checks pass. Final warm tool medians are 5.2–6.5 ms; no warm-query speedup is claimed. These entry-point timings exclude pipe transport and JSON encoding.

This broader harness measured first searches at 97–221 ms after the change versus 1,502–2,332 ms before. Its imports and allocation/GC history differ from the isolated workload above; use the repeated isolated result for the conservative cold-search claim.

## Validation and limits

Python suite: 2,403 tests passed. Rust library suite: 39 tests passed. Targeted Ruff and mypy checks passed. Native release extension rebuilt with Maturin.

The added adapters provide structural support, not compiler-level type inference or comprehensive dynamic dispatch/import binding resolution. Overloads still merge. Large full builds, incremental-update performance, held-out localization, persistent transport overhead and competitor memory usage remain outside this measurement. The controlled labels are now implementation regression targets and cannot be used as evidence of general accuracy.

Raw reports: `results/improvements-2026-12-12-{alternatives,queries,cold}.json`. Complete comparison input manifests, native indexes and per-query output: `/tmp/graphician-improvements-verified`. The preserved before package is `/tmp/graphician-improve-baseline/graphician`; the repeated cold measurement script is `/tmp/graphician-cold-measure.py`.
