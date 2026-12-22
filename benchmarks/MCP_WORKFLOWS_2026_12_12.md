# MCP workflows and first-use accuracy evaluation — 2026-12-12

The real stdio client revealed integration failures that direct Python benchmarks missed. Standard `tools/call` requests failed because the server decoded custom `tool_name`/`params` fields instead of `name`/`arguments`. The CLI also ignored `--db`. Notifications received unsolicited replies, and malformed JSON produced no error response.

These are fixed, preserving the legacy envelopes and the advertised unified `graphician` tool. Supported tool aliases now dispatch to their operations. Six schemas without implementations are hidden from `tools/list` rather than promising working tools. Returned operation errors set MCP `isError`. Fallback operations refresh their graph when the database fingerprint changes.

The first response-backed operation also loaded two full graphs into separate caches. It now uses the response cache directly, with no transport graph load. No new dependency or runtime service was added.

## Measurement

`mcp_workflows.py` launches a real subprocess, initializes MCP, sends the initialized notification, lists tools, then runs search → context pack → inbound impact over stdin/stdout. It records response bytes, elapsed request times, Linux process peak RSS, unsolicited replies, and complete results. It checks exact-name top-1 localization, source inclusion, verbatim source excerpts (allowing parser column boundaries on the first/last lines), context record token accounting, and independently labeled inbound callers when available.

These are deterministic tool workflows, not autonomous agent tasks. The context budget applies to context records; it is not a token cap on the entire MCP response.

The pre-change snapshot includes all five earlier optimizations. Standard-envelope baseline errors are retained separately and are **not** treated as fast successful calls. Successful latency comparisons use the old custom envelope and a `graphician.db` in the server working directory, pointing at the same index as the new server. The index is already built, and OS page caches are warm. A fresh server process is used for each repetition. “First search” measures the first tool request after initialization, excluding process startup and handshake.

The large-index comparison uses five processes per candidate, six workflows per process. Warm medians pool iterations 1–5. The complete raw results include every response so equivalence can be checked, excluding runtime `_index` freshness metadata. No extraction or ranking changes were needed for this evaluation.

The large index contains **21,109 nodes, 60,120 edges and 602 indexed files**. Five-process medians:

| Measurement | Before (working legacy envelope) | After (standard envelope) |
| --- | ---: | ---: |
| First search | 908.8 ms | 482.0 ms |
| First search → context → impact, request time sum | 924.5 ms | 497.8 ms |
| Peak process RSS | 267.9 MiB | 166.4 MiB |
| Warm search | 2.62 ms | 2.62 ms |
| Warm context | 13.87 ms | 13.93 ms |
| Warm impact | 0.72 ms | 0.77 ms |

First-search latency improved **47%**, and peak RSS fell **38%**. Warm differences are small and provide no evidence of an improvement. All 90 tool responses per candidate matched after excluding runtime freshness metadata. These are local measurements, not comparisons against competing tools.

Raw artifacts: [large index](results/mcp-workflows-large-2026-12-12.json), [standard-envelope baseline failures](results/mcp-workflows-before-standard-2026-12-12.json), [working legacy baseline](results/mcp-workflows-before-legacy-2026-12-12.json), [fixed server and held-out checks](results/mcp-workflows-after-2026-12-12.json).

## Accuracy labels

[agent_workflows.json](heldout/agent_workflows.json) was authored from pinned upstream source **before indexing or querying either project**, with source SHA-256 hashes. Packaging 25.0 is pinned to `f58537628042c7f29780b9d33f31597e7fc9d664`; p-limit 6.2.0 to `7d14b3f04aa990f621a853e24e2a4b796baf1ec9`.

All **13 labeled direct-call checks passed**: six positive and seven negative pairs, with every endpoint uniquely available. Missing or ambiguous endpoints fail checks; they are not counted as correct negatives. These are configured-pair results, not whole-graph precision or recall. Both exact-name search targets ranked first; both context packs included the target, preserved source and met the 1,200-token record budget. p-limit's labeled inbound caller was present in impact results. Packaging has no independently labeled inbound caller for its chosen target, so that check is explicitly unavailable.

Both projects were unused for these labels before this run. The labels are now development fixtures. Their narrow scope does not establish semantic-query quality, callback completeness, broad language accuracy, or agent task success. Keep these first-run artifacts and add new blind projects for the next evaluation.

## Reproduction

Clone the two upstream repositories at the commits above into `/tmp/graphician-heldout-packaging` and `/tmp/graphician-heldout-p-limit`, then build `/tmp/graphician-heldout-packaging.db` and `/tmp/graphician-heldout-p-limit.db` using `graphician --db <database> build <repository>`.

```sh
.venv/bin/python benchmarks/mcp_workflows.py --output /tmp/mcp-heldout.json
.venv/bin/python benchmarks/mcp_workflows.py \
  --database /tmp/graphician-mcp-large/graphician.db \
  --repeats 5 --iterations 6 --output /tmp/mcp-large.json
```

For the baseline use `--source /tmp/graphician-mcp-eval-baseline --legacy`; that source directory contains the pre-change `graphician` package. Because the old CLI ignores `--db`, successful baseline runs require the same database at `<server cwd>/graphician.db`. `--cwd` overrides the default database-parent working directory for custom indexes. Omitting `--legacy` reproduces the original standard-envelope failure. Each output records Python version, source-tree hash and label hash; frozen labels also record upstream commits and source hashes.

## Validation

Subprocess regression tests exercise standard envelopes, the selected database, unified-tool compatibility, notification silence, malformed JSON, invalid parameters and error codes. Additional tests cover alias dispatch, hiding unimplemented advertisements, avoiding duplicate loads, refreshing fallback graphs, and benchmark rejection of fabricated source and fast error responses.

Final checks: **2,449 tests passed**; Ruff passed on all files touched in this phase; mypy passed on both MCP modules; `git diff --check` passed. Earlier optimization changes remain in the working tree alongside this work. Nothing from this phase has been committed or pushed.
