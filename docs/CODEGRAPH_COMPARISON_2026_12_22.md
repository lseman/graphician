# Current Graphician versus local CodeGraph — 2026-12-22

Follow-up: [snapshot-backed MCP retrieval](MCP_NEIGHBORHOOD_PERFORMANCE_2026_12_22.md)
subsequently improves cold MCP latency and memory. The tables below preserve the
pre-optimization comparison; indexing results remain applicable.

Graphician is responsive on the measured interactive workloads, but CodeGraph
still leads overall. The first graph-backed MCP workflow and ordinary source
updates offer more useful optimization targets than further CLI organization.

## Setup

Both tools received the same frozen Python 3.12 standard-library corpus:
602 supplied files, 10,551,300 bytes. The manifest SHA-256 is
`f11a60776b74ef1079f23b00ea7081b1f2bb3e939028d2a26f10c7345f43bec6`.
This measures the current working tree after the modern-runtime, MCP-install,
and CLI cleanup changes.

CodeGraph is the local package 1.6.7 checkout at
`6b9839fe13e62d8ea2836f49dbd043b0ef05b398`, running Node v24.16.0.
This is not a comparison with an independently checked latest upstream release.
OS caches are warm. Graphician uses `GRAPHICIAN_WORKERS=1` (no parser process
pool); CodeGraph uses its default concurrency. Watchers, daemons, and CodeGraph
telemetry are disabled. No production runtime changes were made for these runs.

## Indexing

Three fresh builds per tool alternate tool order. Five edits of each kind also
alternate order. Every update must publish a changed file hash; declaration
updates must replace the prior benchmark declaration. All three Graphician clean
builds have the same canonical graph digest. Update checks do not establish
complete graph correctness or cross-tool graph equivalence.

Median end-to-end CLI milliseconds, including process startup:

| Operation | Graphician | CodeGraph |
|---|---:|---:|
| Clean build | 5711.6 | 3645.5 |
| Declaration update | 1091.4 | 664.5 |
| Body update | 941.8 | 663.0 |
| Trailing-comment metadata update | 139.8 | 664.0 |

CodeGraph is approximately 1.57 times faster at clean builds and 1.42–1.64 times
faster at ordinary edits. Graphician is approximately 4.75 times faster on this
narrow metadata-only update. Do not generalize that win to ordinary code edits.
Graphician indexed all 602 supplied files with 21,111 nodes; CodeGraph indexed
600 files with 23,846 nodes. Different graph contracts mean node counts are not
an accuracy ranking.

## Persistent MCP

The existing `benchmarks/matched_mcp.py` harness starts five fresh server
processes per tool, alternating order. Each process runs four iterations of
three search → source/context → incoming-impact cases. Initialization and tool
listing are timed separately from the first workflow. Source lines and a known
caller are checked against the supplied files. Both tools pass 60/60 workflows,
comprising 180 tool calls each.

Median milliseconds unless otherwise labeled:

| Metric | Graphician | CodeGraph |
|---|---:|---:|
| Handshake and tool discovery | 63.66 | 134.42 |
| First workflow, after handshake | 493.01 | 42.62 |
| Warm `_splitparams` workflow | 1.75 | 1.02 |
| Warm `_check_bracketed_host` workflow | 11.13 | 1.04 |
| Warm `message_from_string` workflow | 18.84 | 1.21 |
| Server peak RSS, MiB | 165.38 | 89.95 |

The first workflow is approximately 11.6 times slower in Graphician. Warm
workflows are approximately 1.7–15.6 times slower, although all three remain
under 20 ms at the median. Memory is the server process high-water mark, not
process-tree memory. The first workflow excludes handshake time; combined
startup and first-request latency must include both phases.

These are three deterministic Python evidence workflows, not autonomous agent
completion rates, overall recall, or a guarantee about larger repositories.
Graphician returns a budgeted context pack; CodeGraph returns source with a
trail. The workflows check useful common evidence but have different output
contracts. The practical assessment of responsiveness has no product SLO behind
it; latency requirements should determine whether these numbers are sufficient.

## Next priorities

1. Reduce the first graph-backed request's graph-loading cost while retaining
   source and caller checks.
2. Profile the slower warm context/impact workflows before adding caches or
   native implementations.
3. Reduce the graph reconstruction and resolution performed for ordinary edits.
4. Expand the benchmark to larger repositories and additional languages.

## Artifacts

- `benchmarks/results/indexing-codegraph-2026-12-22.json`: every build and edit,
  commands, source hash, pinned CodeGraph identity, checks, and medians.
- `benchmarks/results/matched-mcp-2026-12-22.json`: raw MCP responses, checks,
  timings, commands, and summaries.
- `/tmp/graphician-compare-2026-12-22-1fuf867h/`: source copies, indexes, logs,
  and `measurement_script.py`. The temporary corpus and logs must be retained
  to repeat this exact run; they are not committed benchmark inputs.

MCP reproduction while those temporary inputs remain available:

```sh
.venv/bin/python -m benchmarks.matched_mcp \
  --manifest /tmp/graphician-index-speed-2026-12-21/manifest.json \
  --graphician-root /tmp/graphician-compare-2026-12-22-1fuf867h/graphician-0 \
  --graphician-db /tmp/graphician-compare-2026-12-22-1fuf867h/graphician-0.db \
  --codegraph-root /tmp/graphician-compare-2026-12-22-1fuf867h/codegraph-0 \
  --codegraph-cli "$PWD/repos/codegraph/dist/bin/codegraph.js" \
  --node /home/seman/.codegraph/versions/v1.6.2/node \
  --repeats 5 --iterations 4 --output /tmp/matched-mcp-rerun.json
```
