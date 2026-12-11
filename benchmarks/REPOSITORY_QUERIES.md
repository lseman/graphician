# Repository query regression benchmark

`repository_queries.py` measures local retrieval latency and ranking stability
against existing Graphician indexes. It uses 12 fixed queries: six identifier
lookups, five behavior descriptions, and an unmatched identifier. Each query
has seven measured warm repetitions by default. The first call for each query
is reported separately; only the first query starts with cold graph search
caches. Graph loading is measured separately.

The tool measurements use `tool_response_cached`, the persistent JSONL worker's
query entry point. They include connection setup, dispatch, guardrails and
freshness checking, but exclude process startup, pipe transport and JSON encoding.
The script verifies repeatable results and records indexed commits and a digest
of the file-hash manifest. Comparisons reject different index snapshots or query
sequences. Run before and after against the same databases and interpreter:

```bash
.venv/bin/python -m graphician --db /tmp/graphician-codegraph.db build repos/codegraph
.venv/bin/python -m graphician --db /tmp/graphician-graphify.db build repos/graphify
.venv/bin/python -m graphician --db /tmp/graphician-memory.db build repos/codebase-memory-mcp

.venv/bin/python benchmarks/repository_queries.py \
  --database codegraph=/tmp/graphician-codegraph.db \
  --database graphify=/tmp/graphician-graphify.db \
  --database codebase-memory-mcp=/tmp/graphician-memory.db \
  --output evaluate/results/repo-improvements/before-all.json

# After changing the implementation, reuse the same index snapshots.
.venv/bin/python benchmarks/repository_queries.py \
  --database codegraph=/tmp/graphician-codegraph.db \
  --database graphify=/tmp/graphician-graphify.db \
  --database codebase-memory-mcp=/tmp/graphician-memory.db \
  --output evaluate/results/repo-improvements/after-all.json \
  --compare evaluate/results/repo-improvements/before-all.json \
  --check-context
```

`--check-context` additionally checks the five descriptive queries against
`minimal_context`: nonempty source, exact indexed snippet prefixes, a shared
2,400-token record budget, node/edge limits, and returned edge endpoints. These
checks establish response validity, not relevance or localization accuracy.

## Local results, 2026-12-11

All languages enabled, Python 3.12, using the same saved indexes before and after
the scoring-field cache and question-resolution changes. Extraction fell back
to the in-process path because sandbox restrictions prevented process workers.
No embedding service or external model was used. The baseline package sources
were copied before editing and loaded through `PYTHONPATH` for the before run.

| Repository | Indexed commit | Nodes | Edges |
|---|---|---:|---:|
| codegraph | `0abcff93829acf782654abf05681dedf8e392715` | 58,410 | 256,020 |
| graphify | `d249de367088771edfe9acbc9613583899cafc89` | 25,902 | 117,832 |
| codebase-memory-mcp | `d5e39e5a4838bbc6988dae487dbdb75fa914b64f` | 66,326 | 280,125 |

Warm cached tool latency, aggregated across equal repetitions of all queries:

| Repository | Median before → after | p95 before → after |
|---|---:|---:|
| codegraph | 12.44 → 6.97 ms | 194.51 → 95.96 ms |
| graphify | 10.13 → 7.08 ms | 143.53 → 75.23 ms |
| codebase-memory-mcp | 9.40 → 5.62 ms | 236.77 → 105.41 ms |

Raw warm search medians improved by 2.16×, 1.57× and 1.66× respectively.
The first raw search on each loaded graph fell from 4,773 → 1,637 ms,
2,771 → 1,445 ms, and 4,199 → 2,369 ms respectively. These first-call numbers
exclude graph loading and interpreter startup.

All top-10 result records, including scores and evidence, were identical across
the 36 before/after query pairs. All 15 question-context checks passed. Raw
timings and result records are saved locally under
`evaluate/results/repo-improvements/{before,after}-all.json` (generated, ignored).

This small development workload is not a held-out accuracy benchmark, a claim
about agent task success, or a state-of-the-art comparison. Results depend on
hardware, repository contents and query mix. It does not benchmark incremental
update latency, memory consumption, or competing tools' own query implementations.
