# Context retrieval comparison, 2026-12-27

Compared Python revisions 0c5ec22 and 528d186 using the same local native
extension, Python 3.12.14 and fresh indexes for Requests, Click and Express.
The [results](results/context-retrieval-2026-12-27.json) include revision pins,
labels, ranked outputs, token estimates and individual timings.

| Development set | First relevant result at rank 1 | Mean recall at 5 | Mean precision at 5 | Mean record tokens |
|---|---:|---:|---:|---:|
| 28 questions, distinct files | 25 → 25 | 96.4% → 96.4% | 19.3% → 19.3% | 1989 → 1989 |
| 28 generated prefixes, qualified names | 19 → 20 | 89.3% → 89.3% | 17.9% → 17.9% | 1985 → 1987 |

The gain came from Click's echo function for the prefix ech. Five remaining
prefix misses put examples first. Some prefixes have several legitimate
completions, and the development labels cover only selected targets.
Precision divides by five even for queries with a single labeled answer.
The question about setting a download attachment header in Express missed
lib/response.js in the first five distinct files.

## Reproduction

Check out the URL and commit in each of the requests, click and express TOML
files under evaluate/configs into a common directory. Follow the build and
run instructions in context_retrieval.py for each revision. Prefixes use the
first 60% of the symbol name rounded up, with a minimum of three characters.
Each run warms all queries once before seven shuffled passes. The timer covers
the in-process minimal_context function in review mode with a 2000-token record
budget. Graph loading, MCP transport and response encoding are excluded.

Run candidate, parent, parent, candidate, then repeat with CPU affinity fixed
to one core. The unpinned question median rose from 3.68 to 4.35 ms while
the pinned median fell from 8.69 to 5.13 ms. Prefix medians also changed
direction. Timing variability prevents a reliable speed claim. Rankings
remained stable across all runs.

## Follow-up on identifier ranking

A [fresh comparison](results/context-ranking-2026-12-27.json) against 528d186
used the same indexes and queries, one warm run per version with seven timed
passes. The candidate ran first. Median prefix latency was 1.41 ms for the
candidate and 1.16 ms for the baseline. Question latency also rose from
3.57 to 4.42 ms despite unchanged question ranking logic. These timings
warrant further measurement under controlled load.

Prefix top-1 accuracy increased from 20/28 to 24/28 (71.4% to 85.7%).
Library definitions displaced examples for resolve_c, form and jso.
Case matching selected sendFile for sendF. No query lost a first-place hit
or changed recall at five. All 28 question rankings stayed identical through
the fifth distinct file.

Four prefix misses remain. The exact example name list outranks listen,
prepare_ and conve match multiple library methods, and iter_con ranks a
line-qualified definition ahead of the labeled symbol. These labels informed
the change, so the gain needs confirmation on independent repositories.

## Independent repository check

Run with `--suite independent` using the flask, ky, gson-context-development
and double-conversion config names for checkout and database paths. These
repositories were outside the three used to tune this ranking change. Their
existing evaluation labels have been used elsewhere in Graphician development.

The [comparison](results/context-independent-2026-12-27.json) uses 528d186
and an isolated copy with only the candidate search.py substituted. Source
hashes and repository pins are included. Each revision used the same native
extension and indexes. Run order was baseline, candidate, candidate, baseline,
with seven warm passes each. A separate one-pass check reproduced the rankings
and collected the collision cases. Its timings are excluded.

| Query set | First-place hits | Recall at 5 | Median ms | p95 ms |
|---|---:|---:|---:|---:|
| Questions | 21/24 → 21/24 | 91.7% → 91.7% | 3.59 → 3.63 | 11.48 → 12.57 |
| Prefixes | 16/25 → 17/25 | 92% → 92% | 1.11 → 1.10 | 2.16 → 2.33 |

Only Gson's stri changed its top five. JsonWriter.string displaced Strictness
at rank one. One gain provides limited evidence for generalization.

A separate diagnostic selected exact names shared by library and test or
example definitions using explicit per-project source roots. It excludes
generated callback names. Among 65 names, library-first results rose from
57 to 62. Four test or example results and one other result moved to library
code. All four displaced targets still resolved by qualified name. Three
results remained outside the labeled definitions. Flask and Gson supplied
60 of 65 names. This measures a ranking preference, since a bare name cannot
establish which definition the user wanted.

## Owner-qualified method queries

The benchmark's `owners` output probes labeled symbols with an owner and at
least two indexed file-backed functions or methods sharing the final name.
The [before and after rows](results/context-owner-2026-12-27.json) compare the
production-ranking candidate with the owner-aware version on both suites.
Across 13 targets the number of exact first matches changed as follows.

| Query | Before | After |
|---|---:|---:|
| Bare member | 5 | 5 |
| Owner.member | 10 | 12 |
| Owner::member | 0 | 12 |

Both owner forms returned three qualified choices for Requests'
Response.iter_content, including the labeled definition. The benchmark
counts that as unresolved. Owners come from labels, so this measures lookup
when the caller already knows the owner. All 105 original and independent
question and prefix cases retained their top five results in the rerun.

## Caller context

The benchmark's `callers` output compares bare callee names with the same
queries using each labeled caller as `context_symbol`. It uses only positive
call checks from the existing configs. The [16 cases](results/context-caller-2026-12-27.json)
cover Requests, Flask, Express and Ky. The first result matched 15 labels
without hints and 16 with hints. Five lookups used call evidence, including
the single change from BaseAdapter.send to Session.send for Session.request.
These checks do not measure how often an inferred call is incorrect. The
105 unhinted top-five rankings and 39 owner probe outputs stayed unchanged.

## Native symbol lookup and context discovery

Run `python benchmarks/native_context_lookup.py graphician.db` on the same
Graphician index for each build. The [raw measurements](results/native-context-2026-12-27.json)
use a local snapshot with 6,071 nodes and 32,687 edges. All variants include
the same caller-aware resolution and ranking. The intermediate build uses
the Rust name index with Python traversal. Each cell averages two warm
medians, each based on 40 in-process calls after four warmups. The run order
was Python, both changes, index only, then the reverse.

| Query | Python ms | Index only ms | Index and discovery ms |
|---|---:|---:|---:|
| GraphicianMCP | 1.231 | 0.365 | 0.235 |
| Graph.find_by_name | 2.338 | 0.658 | 0.192 |
| how are function calls resolved | 9.140 | 8.164 | 6.675 |
| Fully qualified Graph.find_by_name | 0.834 | 0.884 | 0.270 |

The response digests matched for 216 combinations of target, mode, direction,
node limit and edge filter. Peak process RSS ranged from 303 to 305 MiB on
Linux, including loading the graph. These timings exclude CLI startup, MCP
transport, cold index construction and SQLite projection loading.

The first two exact-name probes scan node storage and allocate IDs only for
matches. Subsequent lookups share a Rust index independent of edge snapshots.
A rename invalidates name caches across graphs, since nodes can be shared.
SQLite projections retain their own name queries. Rust discovers neighbors
through the graph interface and keeps at most the remaining node allowance
plus one entry per priority tier. Python controls serialized token budgets
and decides which nodes can be expanded.

## Semantic candidate selection and SQLite model discovery

Run `OPENBLAS_NUM_THREADS=1 python benchmarks/semantic_candidates.py graphician.db`
with each build on the same database. The [measurements](results/semantic-candidates-2026-12-27.json)
compare 3748594 and the native selector in baseline, candidate, candidate,
baseline order. Each value averages two run medians. Each run timed 20
repetitions per query for six questions, with warm caches. The model-name
probe used 20 repetitions per run. The database contained 5,433 MiniLM
embeddings and 4,231 local hash embeddings.

| Operation | Before (ms) | After (ms) |
|---|---:|---:|
| List model names | 0.184 | 0.003 |
| MiniLM top 450 | 0.357 | 0.134 |
| Local hash top 450 | 0.358 | 0.115 |
| In-process minimal_context | 4.364 | 3.914 |

SQLite now seeks successive distinct model keys. The statistics API still
computes counts on request. NumPy computes cosine scores as before. Rust
reads each score block, drops nonfinite and below-threshold rows, and breaks
ties by original row position. Only the final matches become Python objects.

All four runs produced the same digest of model names, scored results at
limits 20, 150 and 450, and complete context responses. The semantic timings
use precomputed query vectors. The context timing includes cached query
encoding and ranking but excludes graph loading and MCP transport. The seven
repository checks also reproduced all 105 question and prefix results, 39
owner probes, 16 caller cases and 65 name collisions.

## Hybrid ranking and allocation reduction

Run `OPENBLAS_NUM_THREADS=1 python benchmarks/hybrid_ranking.py graphician.db --expected-source src`
with the matching Python environment. When comparing source trees, point
both PYTHONPATH and --expected-source at each build's src directory. The
[results](results/hybrid-ranking-2026-12-27.json) compare the preceding
semantic optimization with the fusion changes and an experimental Rust
identifier scorer. The builds ran in that order and then in reverse with
verified imports. Each cell averages two warm medians, each from 15 calls per
query for six questions or six identifiers. Each call requested 50 hits.

| Query and channels | Semantic baseline (ms) | Fusion (ms) | Experimental scorer (ms) |
|---|---:|---:|---:|
| Questions with embeddings | 3.649 | 2.469 | 2.410 |
| Questions without embeddings | 2.477 | 1.468 | 1.423 |
| Identifiers with embeddings | 1.535 | 1.391 | 1.362 |
| Identifiers without embeddings | 1.021 | 0.968 | 0.925 |

All builds returned the same digest for complete hybrid responses and raw
tiered scores. The retained implementation reuses query-local hits, combines
sorting passes, and caches immutable name terms and source-path penalties.
The public fusion helper still copies its inputs. The experimental scorer
saved 0.06 ms on questions with embeddings, so the additional binding was
removed. These are warm timings on the local index. Cold caches and other
query distributions can produce different results.

## Fresh-process loading and memory

The [raw results](results/cold-loading-2026-12-27.json) compare the preceding
fusion build with the loading changes on Python-only indexes of pytest 8.4.2
and Django 5.2.1. Both builds read copies of the same databases. Each number
is the median of six fresh Python processes in two batches of three per
build. The second batch reversed the build order. The OS file cache was warm.

| Repository | Nodes | Edges | Full load (ms) | Peak RSS (MiB) | CLI lookup (ms) |
|---|---:|---:|---:|---:|---:|
| pytest | 8,086 | 35,135 | 138.3 → 104.7 | 86.2 → 79.4 | 92.9 → 82.5 |
| Django | 48,695 | 203,712 | 1,023.0 → 777.2 | 386.7 → 333.8 | 93.5 → 83.5 |

To reproduce on Linux, check out the pinned commits, build each database
with `graphician --db <database> build <checkout> --python`, then run
`python benchmarks/cold_graph_loading.py <database> <target> --verify --repeats 3`
using the qualified targets in the results file. Set PYTHONPATH to the
desired build's src directory, including its matching native extension.

Full load measures opening the database and loading the graph after imports.
Peak RSS comes from VmHWM before verification. The separate CLI measurement
includes interpreter startup and uses an already prepared SQLite projection.
The verification pass hashed all ordered node fields, IDs, edge endpoints,
kinds, confidence classes, properties and validity ranges. Graph digests
matched, as did CLI response digests after excluding index freshness metadata.

The loader shares repeated paths and revisions within each load. Edge fields
use slots, so use dataclasses.asdict(edge) for field inspection. vars(edge)
only includes dynamically attached attributes. The Rust normalizer handles
ASCII identifiers and each Python caller retains its previous Unicode rules.
