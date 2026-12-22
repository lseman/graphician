# Indexing and persistent MCP comparison — 2026-12-21

This follow-up measures indexing changes against a snapshot of the working
package taken before this optimization pass. The baseline already includes the
previous Leiden and one-shot search improvements. It also compares persistent
MCP workflows against the locally built CodeGraph checkout.

## Implemented changes

- Cache lexical import visibility within each resolution pass. Receiver lookup
  narrows native candidates by receiver type and source file while preserving
  candidate order and the existing namespace checks. Caches never cross passes.
- Transfer only call edges to the native call planner, including already resolved
  calls used as fan-in evidence. Structural indexes travel separately.
- Restore persisted graph records in bulk, preserving duplicate-node merges,
  parallel edges, self edges, insertion order, and normal mutation behavior.
- Publish a small transactional update when complete extracted resolver inputs
  are identical except for file end-line metadata. Changed hashes and fragments
  are saved together; a mismatched stored extent triggers the general rebuild.

The metadata shortcut is deliberately narrow: trailing comments beyond the stored
source excerpt can qualify. Actual source changes, callable coordinate changes,
property changes, and changed edge evidence use the general resolution path.

## Measurement setup

The frozen Python 3.12.14 standard library corpus contains 602 supplied source
files and 10,551,300 bytes. Its manifest SHA-256 is
`f11a60776b74ef1079f23b00ea7081b1f2bb3e939028d2a26f10c7345f43bec6`.
The local manifest and pre-change package snapshot are under
`/tmp/graphician-index-speed-2026-12-21/`. These temporary inputs must be retained
to reproduce this exact comparison; neither is a committed baseline release.

`benchmarks/benchmark_incremental.py` alternates package order. Every clean build
uses a fresh database. Five updates per edit kind use identical source edits.
The declaration run has three clean builds per variant; the other two runs have
one. Graphician uses two parser threads with its process pool disabled via
`GRAPHICIAN_WORKERS=1`. OS caches are warm. Every before/after pair must have an
identical canonical graph digest, including source, properties, locations,
confidence, and parallel-edge multiplicity. Internal IDs and timestamps are
excluded. Timings include process startup and publication.

CodeGraph is pinned to checkout
`6b9839fe13e62d8ea2836f49dbd043b0ef05b398`, package version 1.6.7,
using supported Node v24.16.0. Raw reports retain the built JavaScript hash.
Its concurrency uses defaults; this is not an equal-thread scaling experiment.
Watchers, daemon use, and telemetry are disabled.

## Persistent MCP methodology

`benchmarks/matched_mcp.py` initializes real stdio clients, lists tools, and runs
search → source/context → incoming impact on three source-authored Python cases.
Both tools use identical frozen source files. The source labels and direct call
relationships are checked before requests run. Returned source must match actual
file lines; the known caller must appear in impact results. Protocol errors and
failed evidence checks remain in the report and are excluded from successful
workflow medians.

There are five fresh server processes per tool and four iterations of each case,
with alternating tool order. Handshake, first workflow, and warm workflows are
reported separately. Graphician uses `search_graph`, `context_pack`, and `impact`;
CodeGraph uses `codegraph_search`, `codegraph_node`, and `codegraph_impact`.
These are useful comparable evidence workflows with different output contracts:
a budgeted context pack and a source node with trail do not return identical
content. Three deterministic Python cases cannot establish overall recall or
success rates for autonomous agents. RSS is the server process high-water mark,
not a process-tree measurement.

## Results

Median milliseconds (lower is better):

| Graphician operation | Before | After | Speedup |
|---|---:|---:|---:|
| Clean build (3 samples) | 6448.2 | 6028.8 | 1.07× |
| Declaration update (5 samples) | 1184.7 | 1134.7 | 1.04× |
| Body update (5 samples) | 1034.7 | 978.1 | 1.06× |
| Metadata-only update (5 samples) | 1049.3 | 136.0 | 7.72× |

All clean build and update graph digest comparisons passed. Ordinary code-edit
gains are modest; the large metadata-only gain must not be generalized to body
edits. Raw samples: `benchmarks/results/index-speed-{declaration,body,comment}-2026-12-21.json`.

| Persistent MCP metric | Graphician | CodeGraph |
|---|---:|---:|
| Valid evidence workflows | 60.00 | 60.00 |
| Handshake median, ms | 61.92 | 137.62 |
| First workflow median, ms | 504.31 | 44.10 |
| Warm `_splitparams`, ms | 1.78 | 1.00 |
| Warm `_check_bracketed_host`, ms | 11.15 | 1.04 |
| Warm `message_from_string`, ms | 30.67 | 1.13 |
| Server peak RSS median, MiB | 166.79 | 89.95 |

Both tools passed 60/60 workflows (180 requests each). CodeGraph is faster on
all three warm workflows and uses less server memory in this run. Graphician
finishes the handshake sooner, but its first graph-backed request pays a much
larger loading cost. The previous one-shot search improvement does not remove
this persistent-MCP cost. Raw requests, timings, and checks are preserved in
`benchmarks/results/matched-mcp-2026-12-21.json`.

## Remaining priorities

1. Reduce cold MCP graph materialization; the first workflow is about 504 ms
   versus CodeGraph’s 44 ms. Keep source and caller correctness gates intact.
2. Profile context and impact work for the slower two warm cases before choosing
   another native port or cache. Their combined response contracts differ, so
   measure component costs as well as complete workflows.
3. Reduce the full interface restoration/resolution needed for ordinary updates.
   Current gains leave substantial room for improvement.
4. Extend the source-authored checks to more languages, overloads, aliases, and
   multi-file changes before making broad competitive quality claims.

## Current CLI comparison

Median end-to-end milliseconds on the same supplied files:

| Operation | Graphician after | CodeGraph |
|---|---:|---:|
| Clean build | 6028.8 | 3654.6 |
| Declaration update | 1134.7 | 663.7 |
| Body update | 978.1 | 663.8 |
| Metadata-only update | 136.0 | 666.8 |

CodeGraph indexed 600 of the 602 supplied files on each clean build. Its graph
contains 23,846 nodes; Graphician’s contains 21,109 nodes. Different extraction
contracts make these counts unsuitable as an accuracy ranking. CodeGraph updates
passed changed-file hash publication checks and declaration replacement checks.
These are narrower checks than Graphician’s complete before/after graph parity;
no cross-tool graph equivalence is claimed. Each tool’s timings include its own
CLI startup and indexing/publication work. CodeGraph retains default concurrency.
Three clean builds and five updates per edit kind are preserved in
`benchmarks/results/codegraph-index-speed-2026-12-21.json`; the harness is
`benchmarks/codegraph_index_speed.py`.

## Validation

- Full Python suite: **2,502 passed** in 9.82 seconds.
- Targeted Ruff checks, mypy on all six production files changed in this pass,
  and `git diff --check` passed.
- Regression cases cover pass-local lexical cache lifetime, native call fan-in
  transfer, duplicate and parallel record restoration, normal graph mutations,
  rollback on stored-extent mismatch, and rejection of fabricated MCP source.
- Changes to extraction/core code conservatively invalidate existing extraction
  fingerprints; the normal update path can rebuild an older index once.
- Existing working-tree changes were preserved. Nothing was committed or pushed.
