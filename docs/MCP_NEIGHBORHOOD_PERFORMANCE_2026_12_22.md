# Faster snapshot-backed MCP retrieval — 2026-12-22

The measured first search → context → incoming-impact workflow falls from
495.6 ms to 23.2 ms. Twelve workflows per server fall from 671.4 ms to 176.9 ms
in total request time. Server peak RSS falls from 165.0 MiB to 39.1 MiB.
The first two repeated-query cases incur small regressions; those remain visible
in the results below. This change targets local retrieval, not all graph analysis.

## Implementation

Profiling found that the persistent response path materialized the entire graph
before a search, decoding 21,111 nodes and 60,099 edges. Source/context and
incoming-impact requests then reused that graph even when they needed very few
of its records.

The existing SQLite search projection now has a neighborhood view. Search,
context packs, impact, minimal context, and caller/callee lookups can read the
required records directly. A private read transaction pins node bodies, edge
records, lexical fields, and canonical IDs to the same database snapshot.
Neighbor and edge order match a full load, including parallel edges and loops.
Bare-name resolution uses an exact SQL lookup instead of hydrating every node.
Neighborhood reads defer lexical candidate selection until retrieval needs it.

A bounded memo keeps lexical candidates, IDF values, and their scoring index for
up to eight queries, with at most 2,048 candidates per entry. It stores no node
bodies, edges, live SQLite connections, or completed tool responses. A generation
identifier is published transactionally whenever the derived lexical projection
is rebuilt. That generation and database path identify each memo entry; direct
node-name/path changes invalidate the projection through its existing triggers.
Source-only and edge-only edits remain visible through each new read snapshot.

ASCII normalization uses compiled regex scans instead of a Python character
loop. Unicode keeps its existing character-class rules. Twenty thousand seeded
ASCII/Unicode comparisons match the frozen pre-change implementation exactly.

Graph-wide analyses and explicit graph-summary requests retain full loading and
the existing database/WAL-validated graph cache. If one already loaded a full
graph, subsequent local requests can reuse it. Unusually long queries or an
uncommitted write use the complete canonical read when a projection cannot
represent the request. Descriptive source-content retrieval can still hydrate
all nodes; it does not discard that retrieval channel to make timings smaller.

## Measurement

The same frozen Python 3.12 standard-library corpus supplies 602 files and
10,551,300 bytes. Manifest SHA-256:
`f11a60776b74ef1079f23b00ea7081b1f2bb3e939028d2a26f10c7345f43bec6`.
The modern pre-change package is frozen under
`/tmp/graphician-mcp-speed-before-2026-12-22/src`. Its canonical database graph
and the freshly built current graph have identical digests. No retired runtime
backend was introduced for this comparison.

Each variant starts five fresh real MCP stdio servers and performs four
iterations of three independently source-authored search → source/context →
incoming-impact workflows. Variant order alternates. Every workflow checks the
expected search target, actual source lines, and known caller. Complete decoded
Graphician responses also match before/after: 180 workflow responses plus nine
additional minimal-context pairs. Errors do not count as fast successful samples.

Python is 3.12.14. The local CodeGraph package is 1.6.7 at commit
`6b9839fe13e62d8ea2836f49dbd043b0ef05b398`, running Node v24.16.0.
CodeGraph watchers, daemon, and telemetry are disabled. These use prepared
indexes and warm filesystem caches. The derived projection refresh took
110.5 ms before the measured server runs; normal graph publication prepares it.
The changed core source conservatively invalidates extraction fingerprints, so
an existing installation can require a one-time normal index rebuild.

## Persistent workflow results

Medians in milliseconds, except memory:

| Metric | Before | After | CodeGraph |
|---|---:|---:|---:|
| MCP handshake and tool discovery | 65.89 | 65.70 | 141.63 |
| First `_splitparams` workflow | 495.62 | 23.24 | 45.28 |
| Twelve workflows, sum of request times | 671.39 | 176.85 | 62.59 |
| Warm `_splitparams` workflow | 1.64 | 2.49 | 0.98 |
| Warm `_check_bracketed_host` workflow | 11.08 | 13.22 | 1.11 |
| Warm `message_from_string` workflow | 18.59 | 17.83 | 1.23 |
| Server peak RSS, MiB | 164.96 | 39.09 | 90.00 |
| Valid evidence workflows | 60/60 | 60/60 | 60/60 |

The first workflow is about 21 times faster, and the twelve-workflow request
sequence is about 3.8 times faster. Handshake time is excluded from these request
measurements and shown separately. Including both median handshake and median
request-sequence phases gives roughly 737 ms before versus 243 ms after; those
sums are an approximation, not a separately sampled combined median.

The measured first workflow and server memory now beat this pinned CodeGraph
run. CodeGraph retains a substantial warm-query lead. Two Graphician warm cases
regress by roughly 0.9 ms and 2.1 ms because repeated requests access SQLite
instead of traversing the previously loaded complete graph. The third improves
slightly. The gain is earlier useful results and a smaller server, with this
explicit repeated-query tradeoff.

## First minimal-context request

Three fresh processes per variant and case, after MCP initialization/tool listing.
All nine before/after response pairs match completely. Source is included under
a 1,200-token budget:

| Target form | Before ms | After ms |
|---|---:|---:|
| Qualified `_splitparams` name | 434.99 | 17.14 |
| Bare `_splitparams` name | 445.68 | 19.53 |
| Descriptive `split params url` question | 805.07 | 505.72 |

The descriptive query still performs broader source retrieval. These results
must not be generalized into a claim that every context request takes 20 ms.

## Validation and limits

- 1,975 Python tests pass; Ruff, full-source mypy, and whitespace checks pass.
- Regression tests compare full responses and canonical records with a complete
  graph, including sparse IDs, ambiguous names, parallel edges, loops,
  confidence/evidence, source budgets, and incoming/outgoing traversal.
- Snapshot tests retain old sources/edges across WAL commits while fresh queries
  observe publication. Memo tests cover node-body mutations, live source/edge
  edits, bounded eviction, and oversized candidate sets. Response failures close
  snapshots for every newly optimized operation.
- The raw report records source/database/native/CodeGraph hashes, exact commands,
  protocol responses, all timings, and all correctness gates.
- Three deterministic Python workflows do not establish overall recall,
  autonomous-agent success, or performance on large/multilingual repositories.
  Context packs and CodeGraph source-with-trail responses have different contracts.
- Peak RSS is the server process high-water mark, not process-tree memory.
  Broad descriptions can use more memory than the literal-query workflow table.
- Index build and ordinary update latency were not optimized or remeasured here.

Raw report: `benchmarks/results/neighborhood-speed-2026-12-22.json`.
Reproduction scripts are retained in
`/tmp/graphician-neighborhood-benchmark-2026-12-22/`; run them from this repository
with `PYTHONPATH=.` and the workspace interpreter. They depend on the retained
frozen package, manifest, source corpus, and indexes recorded in the report.
`benchmarks/matched_mcp.py --graphician-source PATH` also supports explicitly
selecting a frozen package for ordinary paired MCP runs. Temporary baselines are
not committed release artifacts and must be retained for exact reproduction.
