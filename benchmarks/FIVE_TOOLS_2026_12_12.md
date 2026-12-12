# Five-tool comparison, 2026-12-12

Graphician has the strongest labeled structural coverage in these workloads and
the smallest measured application/dependency installation. It is fastest on the
small inputs, but CodeGraph is much faster for fresh queries on the larger input.
Codebase Memory MCP indexes that larger input fastest. Graphify uses less memory
while building and writes the smallest native artifacts. No universal winner is
established.

This pass runs all five tools, including GitNexus and Codebase Memory MCP. Earlier
reports omitted executable runs for those two tools. Existing changes were
preserved; the additional implementation change is filtered edge iteration.

## Versions and method

- Graphician working tree, Python 3.12.14; source hash and base commit are recorded
  in the JSON. The main matrix includes the preceding fuzzy-distance improvement
  and precedes this pass's edge-filter improvement.
- CodeGraph 1.6.7, checkout `9eb93750a29fdb5828935cb4988b71dc7406df75`.
- Graphify 0.9.129, checkout `464e551a0dea57f821965c5b2085ab0aa99dfc53`.
- Codebase Memory MCP 0.13.0, official Linux amd64 release, SHA-256 checked against
  the release checksums. This is the release binary, not the local source build.
- GitNexus 1.6.12 from npm, with `@ladybugdb/core` 0.18.3; its native engine reports
  0.18.1. The install lock hash is recorded. Node 24.16.0 runs both Node tools.

Four frozen scopes: the existing 13-language structural suite plus extension
variants, Requests (19 source files), Ky (31 source files), and an independent
602-file Python standard-library snapshot. Source copies and labels are identical
across tools. Each scope/tool receives three clean builds: **60 builds** total.
Three literal queries per scope run three times in fresh processes: **180 query
attempts**, plus Graphify's explicit disambiguation retries. Build and query order
rotates across repetitions. All original-source hashes and repeated coverage
counts were verified afterward.

`GRAPHICIAN_WORKERS=1` disables Graphician's process pool; its default two parsing
threads remain enabled. Graphify uses `--code-only --no-cluster --max-workers 1`;
GitNexus uses `--index-only --workers 1`. CodeGraph and CBM retain their default
indexing settings. These are configured command comparisons, not an all-defaults
or equal-CPU experiment. No model weights, embeddings or hosted enrichment were
enabled. OS filesystem caches were not flushed. Query contracts differ: search
hits versus contextual graph/flow results. Timings measure command costs, not
matched relevance or agent task success.

## Coverage and direct-call labels

| Measurement | Graphician | CodeGraph | Graphify | CBM | GitNexus |
|---|---:|---:|---:|---:|---:|
| Controlled definitions / 75 | **75** | 74 | 74 | 74 | 71 |
| Controlled direct calls / 19 | **19** | 19 | 19 | 19 | 18 |
| Unexpected controlled calls | 0 | 0 | 0 | 0 | 0 |
| Controlled inheritance / 10 | **10** | 10 | 10 | 9 | 10 |
| Requests physical declarations / 320 | **320** | 320 | 300 | 300 | 305 |
| Ky labeled definitions / 12 | 12 | 12 | 12 | 12 | 12 |
| Ky positive direct-call pairs / 4 | **4** | 4 | 3 | 4 | 4 |
| Ky forbidden direct-call pairs present / 4 | **0** | 3 | 3 | 3 | 3 |
| Stdlib physical declarations / 16,973 | **16,973** | 16,950 | 16,791 | 16,775 | 16,886 |

The declaration oracle uses Python's AST independently of each tool. Location
matching preserves file, case, declaration line and decorator starts, including
separate overload declarations. Native fact adapters preserve original edge
endpoints. GitNexus locations are converted from zero-based coordinates.

All alternatives miss the standalone `.pyi` fixture. GitNexus also skips the three
Lua definitions and their call in this corpus. CBM misses the JavaScript fixture's
inheritance relationship. These are fixture results, not overall language breadth
rankings: competitors support many constructs/languages outside this suite.

The Ky negatives concern calls inside nested callbacks being attached to the
outer factory. They are a small direct lexical-call contract, not a complete
compiler semantic oracle. Existing controlled/Requests/Ky labels are development
labels. Stdlib declaration coverage is independent of the tools, but does not
score call resolution, localization quality or dynamic dispatch.

## Repeated clean builds

Median milliseconds, three clean builds per cell.

| Input | Graphician | CodeGraph | Graphify | CBM | GitNexus |
|---|---:|---:|---:|---:|---:|
| Controlled | **102** | 303 | 165 | 670 | 3,347 |
| Requests | **197** | 406 | 420 | 922 | 2,658 |
| Ky | **170** | 371 | 284 | 920 | 2,986 |
| Stdlib | 6,242 | 3,661 | 13,707 | **1,421** | 20,794 |

All 60 clean build commands succeeded. GitNexus builds include the failed FTS
installation attempt and finish with degraded search capabilities; it does not do
all of the work of a fully functional search index in this environment.

## Fresh-process query cost

Median milliseconds across nine literal-query processes per scope.

| Input | Graphician | CodeGraph | Graphify | CBM | GitNexus |
|---|---:|---:|---:|---:|---|
| Controlled | **32** | 67 | 76 | 421 | unavailable |
| Requests | **37** | 67 | 91 | 421 | unavailable |
| Ky | **35** | 69 | 82 | 421 | unavailable |
| Stdlib | 248 | **68** | 593 | 420 | unavailable |

GitNexus's native FTS extension installer requests a URL that returns HTTP 404:
`https://extension.ladybugdb.com/v0.18.1/linux_amd64/fts/libfts.lbug_extension`.
Its supported `analyze --repair-fts` command also fails. Normal `query` returns
empty results with an explicit FTS warning. All **36** degraded attempts are
retained and excluded from usable-query medians; they are not scored as fast
successful retrieval. The other **144** query commands succeeded. Graphify's
ambiguous stdlib `create_task` lookup is retried with its qualified path, retaining
both attempts and including both costs.

CBM CLI calls start/join a temporary daemon. These are fresh CLI lifecycle costs,
not persistent MCP-server timings. A warm shared-server comparison remains open
for every tool.

## Process memory, including detached workers

The wrapper's normal `ru_maxrss` counter cannot account for CBM's detached daemon
and worker. **Do not use the main JSON's CBM CLI-only RSS to rank memory usage.**
A separate stdlib run samples all processes inheriting a unique benchmark marker,
including detached descendants, using `/proc/*/environ` and `smaps_rollup`. Each
cell below is one sampled run; memory sampling perturbs execution, so these runs
are excluded from latency medians.

| Tool | Build peak summed RSS MiB | `create_task` peak summed RSS MiB | Max build processes |
|---|---:|---:|---:|
| Graphician | 201 | 91 | 1 |
| CodeGraph | 1,226 | 181 | 4 |
| Graphify | **154** | 105 | 1 |
| CBM | 693 | **56** | 3 |
| GitNexus | 2,667 | 409* | 3 |

*GitNexus's query is degraded/empty and is not equivalent work. Summed RSS counts
shared mappings more than once. PSS samples, process counts and raw commands are
also retained. Samples are approximately 10 ms apart plus sampling overhead;
short peaks can be missed. PSS also apportions mappings shared with unrelated
processes, so it is not a process-independent allocation measure.

Graphician is substantially below CodeGraph/CBM/GitNexus for this build sample,
but Graphify wins build memory and CBM wins query-process memory in this sample.
There is no general memory superiority claim.

## Installation and index footprint

Logical regular-file bytes, converted to MiB, including application dependencies.
Python and Node language runtimes and standard OS shared libraries are excluded.
CodeGraph is packed from its tested checkout and installed with production
 dependencies only. Graphician uses a fresh wheel installation with core
 dependencies. Graphify's editable environment plus referenced package files are
counted. GitNexus is the actual isolated npm installation without model weights.
CBM is its standalone release binary. Filesystem allocated blocks and downloads
are different measurements.

| Tool | Application + dependencies MiB | Stdlib native artifact MiB |
|---|---:|---:|
| Graphician | **88** | 48.2 |
| CodeGraph | 140 | 55.1 |
| Graphify | 165 | **37.6** |
| CBM | 336 | 74.5 |
| GitNexus | 1,323 | 151.9 |

The shared Node executable is another 117.7 MiB; Python interpreter/stdlib space
is likewise not included. CBM does not need a separate language runtime. The tools
ship different grammar counts/features, so package size is not equivalent-feature
efficiency. Runtime parse caches and metadata are included in index artifacts;
benchmark exports and normalized fact dumps are excluded.

NumPy and its native libraries account for roughly 53 MiB of Graphician's installed
filesystem blocks. Making numerical acceleration optional is a useful packaging
experiment, but requires working fallbacks for its graph-analysis operations.
GitNexus's installation includes ONNX/transformer runtimes even though embeddings
were not enabled. Graphician's smaller installation does not imply its indexes
are smallest: Graphify wins the stdlib artifact measurement.

## Refreshes after committed one-file edits

Separate lifecycle experiment, three successive edits per tool on a fresh stdlib
index. Adding a function changes the public interface; changing its constant
return body preserves the interface. Commands are Graphician `update`, CodeGraph
`sync`, Graphify repeat `extract` (reuses its manifest), and the normal CBM/
GitNexus indexing commands. Exact commands are recorded.

| Tool | Added-definition median ms | Body-only median ms | Successful refreshes |
|---|---:|---:|---:|
| Graphician | 4,330 | 1,072 | 6/6 |
| CodeGraph | **680** | **672** | 6/6 |
| Graphify | 4,036 | 4,036 | 6/6 |
| CBM | 1,422 | 1,671 | 6/6 |
| GitNexus | 5,884* | 5,941* | **4/6** |

*GitNexus medians use its two successful samples in each workload; the failed
sample is preserved separately, not silently removed. Each second refresh failed
with a LadybugDB buffer-pool exhaustion error at its automatically selected
319 MiB pool. The next refresh succeeded and recovered both pending definitions.
The suggested pool-size override was not applied to the comparison.

Every successful added-definition refresh was checked against native facts for
all definitions added so far. The body-only experiment measures command cost;
body retention is not independently scored in every competitor format. Source
edits are isolated from the frozen primary matrix.

Graphician intentionally rebuilds when file interfaces change. Its body-preserving
path is faster, but still resolves two interface graphs and repeatedly traverses
many irrelevant edges. This explains part of its incremental gap.

## Implemented optimization and validation

Added `Graph.edges_of_kind` and used it in import, inheritance and Python fallback
call-resolution scans. It filters raw edges before allocating typed node/edge ID
objects. Ordering, IDs, confidence, multiplicity and resolver rules are preserved.
The existing unfiltered iterator and its cost are unchanged. No new dependency
or persistent schema was added.

On the same 602-file stdlib snapshot, seven alternating before/after pairs of
interface-preserving comment edits reduced median refresh cost from **1,074 to
1,022 ms**, about **4.8%**. Complete canonical graph contents matched after the two
clean builds and after every edit: node kinds/names/locations/properties/source
bodies and all edge endpoints/kinds/confidence/properties/multiplicity. Internal
row IDs and temporal stamps are omitted from the comparison. This is a modest
improvement on one workload, not a solution to the large-query or interface-change
gaps. Single clean-build samples are retained but do not support a build-speed
claim. Memory improvement is not claimed.

Validation: **2,423 Python tests passed**, including native/Python resolver parity
and the new sparse-ID/order/mutation iterator test. Targeted Ruff and mypy passed;
`git diff --check` passed. Benchmark adapter tests cover zero-based locations,
case preservation and degraded-search detection. The initial GitNexus offline
fact export needed a larger adapter buffer; that export was rerun outside the
timed commands. It is distinct from GitNexus's actual incremental pool failures.

## Next engineering priorities

1. **Database-backed search candidates.** The stdlib fresh-query gap is 248 versus
   68 ms. Profiling attributes most cost to reconstructing every node and building
   scoring projections. Persist normalized candidate fields, hydrate bounded
   results, and retain typo/short-query, IDF, content and semantic-channel parity.
2. **Incremental interface changes.** Adding one definition currently falls back
   to rebuilding Graphician's graph. Preserve unaffected file contributions and
   re-resolve only affected symbol/import components, retaining safe fallback for
   ambiguous bindings, document mentions and duplicate-definition winners.
3. **Optional numerical acceleration.** Reduce core installation size only after
   verifying graph algorithms, embeddings and community fallbacks without NumPy.
4. **Matched agent workloads and warm servers.** Measure held-out localization,
   call precision and change impact, plus shared persistent-server transport and
   watcher freshness. Present data does not establish whole-product parity.

## Reproduction and artifacts

Main harness: `python -m benchmarks.five_tool_check --help`. It writes frozen
source manifests, command logs, normalized native facts and a scored report.
`--rescore` repairs fact exports without rerunning timed operations.
`export_gitnexus.mjs` reads native LadybugDB facts after timing; CBM facts come from
its native SQLite database. The adapters do not change either tool's extractor.

Recorded configurations and paths are in:

- `results/five-tools-2026-12-12.json`: all build/query measurements, versions,
  source hashes, repeated coverage, failures and command arguments.
- `results/five-tools-lifecycle-2026-12-12.json`: detached-process memory and
  added-definition refreshes.
- `results/five-tools-body-2026-12-12.json`: body-only refreshes.
- `results/five-tools-footprint-2026-12-12.json`: exact filesystem roots/bytes.
- `results/edge-filter-2026-12-12.json`: optimization timings and graph hashes.
- `results/gitnexus-{fts-repair,refresh-failure}-2026-12-12.log`: failure evidence.

Full manifests, native indexes and stdout/stderr remain in
`/tmp/graphician-five-tool-run`, `/tmp/graphician-five-tool-lifecycle` and
`/tmp/graphician-edge-filter-check`. Installations, package locks, verified release
checksums and install logs are under `/tmp/graphician-tool-bench`. The preserved
pre-optimization package is `/tmp/graphician-edge-filter-baseline`.

The auxiliary reproducible commands are `python -m benchmarks.tool_lifecycle`,
`python -m benchmarks.body_refresh`, `python -m benchmarks.tool_footprint`, and
`python -m benchmarks.benchmark_incremental`, each with `--help`. All runtime
installations and benchmark edits are isolated from user configuration and the
comparison source checkouts.
