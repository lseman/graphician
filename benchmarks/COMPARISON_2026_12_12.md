# Comparison verification, 2026-12-12

Fresh execution of the existing comparison harness; no extraction changes. Graphician commit `530143728c7e426a8a48a332eeb8a0c823f1dac7`, CodeGraph 1.6.2, Graphify 0.9.65. These installed versions differ from the source checkouts under `repos/`.

| Scope | Tool | Build ms | CLI query median ms | Definitions |
|---|---|---:|---:|---:|
| controlled | graphician | 165 | 140 | 46/75 |
| controlled | codegraph | 291 | 80 | 74/75 |
| controlled | graphify | 135 | 98 | 74/75 |
| requests | graphician | 261 | 156 | 300/320 |
| requests | codegraph | 302 | 78 | 320/320 |
| requests | graphify | 290 | 117 | 299/320 |
| ky | graphician | 247 | 152 | 12/12 |
| ky | codegraph | 348 | 80 | 12/12 |
| ky | graphify | 220 | 116 | 12/12 |

Coverage reproduced the prior baseline exactly: 39/39 shared-language basic definitions, 7/7 extension variants and 13/13 supported-language controlled calls for Graphician; 0/29 definitions across Ruby, PHP, C#, Kotlin, Swift and Lua. Competitors recovered all 29. Graphician recovered 4/5 shared-language inheritance cases, missing C++ struct inheritance. Requests has 320 physical declarations but 300 API identities: Graphician covers every identity while merging overloads. CodeGraph preserves all 320 declarations.

Ky: Graphician recovered 4/4 positive direct-call labels with 0/4 forbidden pairs; CodeGraph 4/4 with 3/4 forbidden pairs; Graphify 3/4 with 3/4 forbidden pairs. Callback ownership explains the forbidden pairs under the direct lexical call contract. This small label set does not establish general precision.

Build timings are single runs including process startup; OS caches may be warm. Graphician skips six controlled languages; Graphify disables clustering. CLI queries use three literals per scope and three fresh processes per literal; Graphify returns a BFS subgraph whereas the others return search hits. Timings do not rank equivalent retrieval quality.

Codebase Memory MCP has no installed executable and was not measured. Its checked-out README reports large-scale indexing, semantic search, type resolution, and daemon support; these are unverified competitor claims here. All nine executed indexing runs succeeded and their input source hashes matched. The five comparison oracle/adapter tests passed. Native artifacts, logs, frozen labels, and sources: `/tmp/graphician-comparison-20261212`. Machine-readable report: `results/alternatives-2026-12-12.json`.

Prioritized work: fix supported-language inheritance and overload preservation; reduce CLI startup and graph load time; expand language breadth; evaluate held-out localization accuracy, incremental updates, peak memory, large builds, and persistent end-to-end latency across all competitors before claiming overall parity.


## Larger Graphician indexes

These measure Graphician querying its own saved indexes of competitor source repositories, not competitor executable speeds. Twelve queries, seven warm repetitions each, 26K–67K nodes and 118K–282K edges.

| Indexed repository | Graph load ms | Warm tool median ms | Warm tool p95 ms |
|---|---:|---:|---:|
| codegraph | 1915 | 5.82 | 58.05 |
| graphify | 862 | 6.14 | 64.93 |
| codebase-memory-mcp | 1937 | 5.22 | 60.30 |

All 15 source/context budget and edge-endpoint checks passed; these establish output validity rather than relevance. Warm tool timings exclude process startup, pipe transport and JSON encoding. Graph loading and first-search initialization add separate cold costs; warm latency alone does not describe the first interaction. Raw results: `results/queries-2026-12-12.json`.
