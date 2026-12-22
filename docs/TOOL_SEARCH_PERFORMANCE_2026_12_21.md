# Faster one-shot tool searches — 2026-12-21

The generic `graphician tool search` path loaded and reconstructed the entire
graph even though its search handler only needed retrieval candidates and node
payloads. The direct `graphician search` command already used a database query
projection. The one-shot tool path now uses that same projection.

A fresh-process profile on the saved 17,492-node / 44,339-edge index recorded
about 0.61 seconds in graph loading, 0.25 seconds in edge decoding, and 0.19
seconds in search under profiling. Those cumulative times overlap; they are not
additive production latencies. The profile identified unnecessary edge loading
as the primary opportunity.

## Behavior and boundaries

One-shot `search` operations use `GraphStore.load_query_graph` and close the
snapshot after response construction, including error paths. Query views never
enter the full-graph process cache. Named `query` and legacy `target` inputs use
the same handler and ranking policy as before. Source bodies, canonical IDs,
IDF, BM25, embedding votes, fuzzy fallbacks, ordering, pagination, and hints are
preserved by the existing query-projection implementation.

Persistent MCP requests retain full-graph loading and reuse. This avoids moving
that cost into later context/traversal calls or slowing repeated distinct-query
workloads. Requests that explicitly include a graph summary also retain the full
graph so real edge counts and other graph statistics remain correct. Unusual
long queries and descriptive/fuzzy fallbacks may materialize all nodes; this
change makes no logarithmic-search claim.

## Measurements

`benchmarks/tool_search_speed.py` copies a saved index into a temporary database,
prepares its lexical projection, and alternates variants over five repetitions
for each of five queries. Every sample runs in a fresh Python process with warm
OS page caches. The baseline is the saved pre-change `_tool_response` function,
evaluated against the same current module dependencies and index. Request timing
excludes interpreter/import startup; Linux `VmHWM` records process peak memory.

All **50 complete JSON responses** matched, including IDs, scores, order,
pagination, freshness metadata, and hints. Error responses and missing literal
targets are rejected as successful timing samples. These queries are performance
workloads, not new blind retrieval-quality labels.

| Query | Before ms | After ms | Before peak MiB | After peak MiB |
| --- | ---: | ---: | ---: | ---: |
| `plan_call_resolution` | 465.0 | 36.8 | 133.1 | 39.6 |
| `ExtractionPipeline` | 416.8 | 20.5 | 132.2 | 37.7 |
| `rebuild_fts` | 443.4 | 29.3 | 132.0 | 37.8 |
| `plncalresoluton` | 532.3 | 281.2 | 142.3 | 77.3 |
| `renew lease deadline` | 529.5 | 275.3 | 142.5 | 77.5 |

Values are per-query medians. This is a local one-shot tool improvement; it does
not claim faster persistent MCP search or an autonomous-agent task speedup.
First-use projection preparation on older indexes is outside these prepared-index
measurements. Full process wall time also includes startup/import overhead.

The raw report pins the prepared database, baseline function, and final response
source hashes: `benchmarks/results/tool-search-speed-2026-12-21.json`. The baseline
function is retained in `benchmarks/baselines/tool_response_2026_12_21.py`.

Reproduce on the same saved index:

```sh
python -m benchmarks.tool_search_speed \
  --database /tmp/graphician-goal-verification.db \
  --output /tmp/tool-search-speed.json
```

An independently built index is also supported; compare the reported input size
and hashes before attributing differences to this change.

## Validation

Regression coverage checks complete tool-response parity with full-graph search
for literal, Unicode, short, typo, descriptive, empty, missing, and long queries,
with and without stored embeddings. It also exercises sparse SQLite IDs,
pagination, graph summaries, new publications, snapshot cleanup on failures, and
persistent search followed by impact analysis using exactly one full graph load.

All **2,491 Python tests passed** (`pytest -q --no-cov`). Targeted Ruff, mypy,
and `git diff --check` passed. The measured response-source hash matches the
final implementation. Existing uncommitted work was preserved; nothing was
committed or pushed.
