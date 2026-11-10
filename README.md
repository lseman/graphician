<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lseman/graphician/master/static/logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/lseman/graphician/master/static/logo-light.svg">
    <img src="https://raw.githubusercontent.com/lseman/graphician/master/static/logo-light.svg" alt="Graphician" width="340">
  </picture>
</p>

A **local-first code graph** for navigating, reviewing, and reasoning about a codebase.

Graphician parses source code across multiple languages, builds a typed property graph, and exposes 40+ operations for structural analysis — all running locally with no external dependencies required.

## Pipeline

![Graphician pipeline](https://raw.githubusercontent.com/lseman/graphician/master/static/graphician.svg)

Source code is parsed by tree-sitter into an AST, assembled into a property graph, and exposed through a CLI or JSON tool API for structural analysis.

## Features

- **Multi-language parsing** — C/C++, Rust, Java, TypeScript, JavaScript, Python (via tree-sitter)
- **Code graph** — nodes for functions, classes, modules, calls, imports, data flows, and more
- **Structural analysis** — call graphs, data flows, communities, centrality, cycles, bridges, dead code
- **Change analysis** — git-aware diff detection, risk scoring, affected flows, test coverage gaps
- **Hybrid search** — identifier lookup, metadata BM25 fusion, and source-body/docstring BM25 for descriptive questions; source-backed definitions rank ahead of synthetic variables
- **Embeddings** — local sentence-transformers or external API backends
- **Pattern detection** — framework-level patterns (React, Spring DI, SQLAlchemy, FastAPI, etc.)
- **CLI & tool interface** — structured JSON commands for scripting and agent integration
- **Graph watcher** — incremental rebuilds on file changes

## Installation

### pip / pipx (Recommended)

```bash
# Install via pip
pip install graphician

# Or install via pipx for a standalone, isolated CLI
pipx install graphician
```

### Optional extras

| Extra | Adds |
|-------|------|
| `embeddings` | Local embedding model (`sentence-transformers`) |
| `jedi` | Jedi-based Python call enrichment |
| `dev` | Test and lint tooling |

```bash
pip install graphician[embeddings,jedi,dev]
pipx install "graphician[embeddings,jedi]"
```

### Provider Integrations

Graphician includes pre-configured plugin directories for major AI coding assistants:

| Provider | Plugin Directory | Setup |
|----------|-----------------|-------|
| **Claude Code** | `.claude-plugin/` | Auto-discovers when installed globally |
| **Codex CLI** | `.codex-plugin/` | Configure via `.codex/mcp.json` |
| **Pi (Agent)** | `skills/` | Add to your AGENTS.md |
| **Cursor / VS Code** | Via `graphician install --mcp` | Auto-generates MCP configs |

#### Quick Setup

```bash
# 1. Install graphician
pipx install graphician

# 2. Build your first graph
g graphician build /path/to/your/project

# 3. Install MCP configs for a repository (auto-detects Pi/Claude/Cursor/VS Code)
graphician install --mcp --agents --repo /path/to/your/project
```

#### Pi Integration

Add this to your `AGENTS.md`:

```markdown
# Graphician Agent Instructions

- Start exploration with `graphician tool minimal_context --target "..."`
- Use `impact`, `traverse`, and `review_context` for bounded context
- Use `graphician gaps, bridge_nodes, large_functions` to find risky areas
- Fall back to direct file reads only after Graphician identifies relevant symbols
```

#### Claude Code Integration

1. Install graphician globally: `pip install graphician`
2. Set the database path: `export GRAPHICIAN_DB_PATH=~/graphician/default.db`
3. Claude Code will auto-discover the `.claude-plugin/plugin.json` configuration

## Quick Start

### Build a graph

```bash
graphician build /path/to/project
```

### Inspect the result

```bash
graphician status
graphician flows --top 10
graphician communities
graphician god-nodes --top 10
```

### Search and analyze

```bash
# Hybrid search
graphician search "authentication" --detail standard

# Impact analysis
graphician impact "src/auth.rs::User"

# Caller / callee chains
graphician callers "login"
graphician callees "render"

# Execution paths
graphician paths "main" "process_payment"

# Extraction, call-resolution, connectivity, and test-link coverage
graphician coverage
```

### Review changes

```bash
# Detect what changed since a revision
graphician detect-changes --base HEAD~3

# Risk score for a symbol
graphician risk "src/payment.py::charge"

# Test coverage gaps
graphician test-coverage
```

### Tool interface (JSON)

```bash
graphician tool --operation minimal_context --target "src/main.rs::App" --detail minimal
```

## CLI Reference

| Subcommand | Description |
|------------|-------------|
| `build` | Full extraction and graph build |
| `update` | Incremental update from last build |
| `status` | Graph statistics (nodes, edges, call resolution) |
| `coverage` | Graph extraction and relationship coverage |
| `search` | Hybrid semantic + keyword search |
| `tool` | Generic tool operation interface |
| `impact` | Symbol change blast radius |
| `paths` | Execution paths between two symbols |
| `callers` / `callees` | Caller / callee chains |
| `flows` | Ranked execution flows |
| `architecture` | Communities, coupling, bottlenecks |
| `communities` | Community detection (Louvain, Leiden, Infomap) |
| `bridge-nodes` | Chokepoint / bridge nodes |
| `god-nodes` | Highest PageRank hub nodes |
| `cycles` | Dependency cycles |
| `articulation` | Articulation points |
| `large-functions` | Oversized functions |
| `dead-code` | Unreachable symbols |
| `detect-changes` | Diff-aware change detection |
| `risk` | Change risk scoring |
| `test-coverage` | Test coverage gaps |
| `graph-diff` | Graph-level diff |
| `snapshot-diff` | Snapshot comparison |
| `embed` | Build local embeddings |
| `embed-external` | Fetch embeddings from external API |
| `rebuild-fts` | Rebuild full-text search index |
| `watch` | Watch mode — incremental rebuilds |

## Architecture

```
src/graphician/
├── analysis/          ← Structural analysis: impact, flows, communities, search, changes
│   ├── communities/   ← Louvain, Leiden, Infomap detection
│   ├── search/        ← BM25, fuzzy, fusion, vocabulary
│   ├── changes/       ← Git-aware diff, risk, coverage
│   └── dedup/         ← MinHash, LSH, union-find deduplication
├── core/              ← Graph, Node, Edge, EdgeId, NodeId
├── extraction/        ← Language parsers, pipeline, call resolution
│   ├── documents/     ← HTML, Markdown, SVG parsers
│   ├── languages/     ← tree-sitter language bindings
│   ├── patterns/      ← Framework pattern detection
│   └── flows/         ← Entry point discovery
├── interfaces/        ← CLI, MCP transport, daemon, watcher
└── persistence/       ← SQLite store, embeddings, FTS5 index
```

## Graph Stats

Output from `graphician status` on this repository:

```
Graph stats: 18165 nodes, 39969 edges

Node kinds: 13983 variable, 1360 function, 1090 flow, 752 method, 319 class, 293 module, 231 file
Edge kinds: 14759 data_flow, 11620 member_of, 6849 calls, 2367 defines, 2099 tested_by, 1092 imports, 1090 entry_of
```

## Source-aware search

Descriptive questions search extracted function bodies and docstrings as well as
names and paths. Source retrieval splits camelCase identifiers and uses Porter
stemming, prioritizing complete query-term coverage before partial matches.
Exact identifier lookups retain the metadata search path.

The source FTS index is built lazily in memory, shared across queries, and evicted
when the graph changes. It does not migrate the on-disk database or read source
files during a query. Results depend on stored extraction snippets; refresh the
graph after editing source. Single-term queries fall back to source content when
identifier search finds no candidates.

## Architecture analysis

Architecture views analyze source-backed code and structural dependencies by
default, excluding local variables, execution flows, prose, external stubs, and
unresolved placeholders. The overview uses Louvain community detection rather
than grouping symbols by filename. Responses identify the projection and report
both original and analyzed graph sizes.

Use `graphician architecture --include-synthetic` or the architecture tool's
`include_synthetic: true` parameter to analyze the full graph. Filtered graphs
and native analysis snapshots are cached until the source graph changes.

`community_split` uses Leiden subdivision and preserves original node identities.
Its `threshold` is the maximum group size as a fraction of analyzed nodes;
`min_size` constrains newly created groups. Groups without a valid subdivision
remain intact and appear in `unsplit_communities`, rather than being cut by list
position. Refinement is bounded to four levels.

Compiler evidence ingestion indexes existing edges once, preserves provider
proofs in `compiler_evidence`, and refreshes cached analyses when confidence is
upgraded. Reapplying unchanged evidence does not add duplicate edges or proofs.

## Incremental updates

Code updates re-extract changed files and their transitive reverse dependencies,
so replacing a callee preserves relationships from unchanged callers. Python and
JavaScript dependencies include symbolic module imports and forwarding files;
retargeted re-exports, deleted barrels, and newly available imported modules
invalidate their consumers. Isolated synthetic nodes are removed during update.
CLI builds
reuse file hashes already collected during change detection. Data-flow extraction
runs for affected files; resolution and execution-flow analysis still run globally.
Document and manifest changes trigger a clean rebuild.

## Embedding query compatibility

`GraphStore.semantic_search()` automatically encodes queries only for the built-in
`ariadne-hash-v2` model. For learned or external indexes, pass a `query_vector`
produced by the same encoder. If the database contains multiple embedding models,
also specify `model`. Search checks vector dimensions and never compares different
model spaces. Retrieval streams stored vectors and retains the top results without
materializing and sorting the full score list.

## Bounded agent context

`minimal_context` accepts `limit` (default 50 nodes), `max_edges` (default 200),
and `token_budget` (default 4000). Edges connect returned nodes only. Responses
include `truncated` and `truncation_reasons`. The token budget estimates serialized
node and edge records from JSON bytes / 4; response metadata is additional.
For repeated queries, use `graphician worker` or the MCP server to reuse the
in-process graph and search indexes.

## Benchmarks

Search evaluation uses the same hybrid retrieval function as the CLI and agent
tools. Build-performance results report the first search separately as
`search_cold_ms`; `search_p50_ms` and `search_p95_ms` measure subsequent warm
queries. Embedding generation remains available separately; default hybrid
search does not query embedding vectors.

Run the labeled retrieval smoke benchmark from this checkout:

```bash
graphician build .
graphician eval --repos graphician --benchmarks retrieval_quality --output-dir evaluate/results
```

The config in `evaluate/configs/graphician.toml` contains eight manually labeled
queries. These are smoke tests, not held-out evidence or agent task-success tests.
For another repository, add a config with `name`, `url`, `commit`, and
`[[search_queries]]` entries containing a `query` plus exact `relevant_files`
and/or `relevant_symbols`. Legacy `expected` names are scored only when they
identify one source-backed definition. Missing and ambiguous labels are reported
as skipped, and empty evaluations report no score.

`evaluate/configs/requests.toml` adds twelve source-verified development queries
against a pinned Requests revision, including exact method labels. Reports keep
symbol MRR separate from file MRR and state how many symbol-labeled queries were
evaluated. These queries are development diagnostics, not a held-out benchmark.
Python extraction prefers an overload's implementation body and location over
its typing declarations, so behavior search can retrieve the executable method.
Behavior search also applies the FTS/semantic API's source preferences within
each term-coverage tier: implementation files lead comparable tests, examples,
and generated content unless the query explicitly requests those sources.
Exact symbol lookups and complete term coverage retain priority. The Click
config adds eight further source-verified development queries for comparisons
across repositories.
The Express config adds eight JavaScript file-retrieval queries and required
public symbols. JavaScript extraction recognizes static member assignments,
prototype methods, chained aliases, and function-valued `var`/`let`/`const`
declarations in both native and fallback extraction. Each assigned function
retains its own source body so search can find APIs beyond the file text limit.
Nested helpers and class methods keep their enclosing scope in qualified names.
Anonymous callbacks use line-and-column identifiers, with calls attributed to
their own bodies. Passing a callback defines a nested function without guessing
that it executes; an immediately invoked expression gets a direct call edge.
Call resolution checks receiver ownership before global-name, file-local, or
popularity heuristics. Supported evidence includes annotated types, inherited
methods and overrides, static member assignments, and exact Python module/class
aliases. Unsupported qualified calls remain ambiguous; receiver-based bindings
are reported as inferred rather than extracted facts. Python and JavaScript
supertype edges use source-local imports and declarations, including forwarded
class aliases. Rewiring preserves edge confidence and properties; an unrelated
unique type name does not establish an inheritance relationship. Python generic
bases retain their qualified nominal reference (`pkg.Base[T]` becomes
`pkg.Base` for lookup), including generic Protocol and TypedDict classification.
Factory-produced bases are not guessed into static inheritance targets.
JavaScript import evidence covers ESM named/default/namespace imports and static
CommonJS `require` aliases, property imports, and destructuring. Local imports
resolve through public exports and relative module paths. Built-in or external
imports cannot bind to unrelated project functions with the same name. Binding
evidence survives persistence and respects function scope, parameter shadowing,
and reassigned import aliases. Python package imports follow explicit forwarding
through `__init__.py`. JavaScript barrel modules support named/default re-exports,
local export lists, wildcard forwarding, and namespace re-exports (`export * as ns`). Traversal terminates cycles,
respects explicit-export precedence, and leaves conflicting wildcard bindings
unresolved; multiple paths to the same definition remain resolvable.
TypeScript extraction records named/default/namespace value bindings and
forwarded export aliases in both backends, including exported callable variables.
Type-only imports/exports are excluded from runtime call binding, consistent with
the [TypeScript module reference](https://www.typescriptlang.org/docs/handbook/modules/reference.html#type-only-imports-and-exports).
Typed parameter shadowing keeps unrelated imported functions out of call targets.
Nested TypeScript functions and callbacks own their bodies and parameter-default
calls. Passing a callback defines it without inventing an invocation edge;
direct IIFEs receive an explicit call edge. Callback identities use source byte
coordinates, and their source slices preserve the original text. Module
initializers have file-level call edges, including direct IIFEs, while deferred
object-method and callback bodies retain separate owners.

External calls retain their imported module/symbol identity rather than being
guessed as an unrelated library type. Graph merges preserve parallel import and
call evidence while deduplicating identical facts.

To reproduce the external-repository benchmark from this checkout:

```bash
git clone https://github.com/psf/requests /tmp/graphician-requests
git -C /tmp/graphician-requests checkout 3c7baaa05ab4aa49cc819ce3a819d260de19c157
graphician --db /tmp/graphician-requests/graphician.db build /tmp/graphician-requests --python
graphician eval --repos requests --repo-path /tmp/graphician-requests --configs-dir evaluate/configs --benchmarks retrieval_quality --output-dir evaluate/results/requests
```

`--repo-path` selects one checkout independently of its directory name;
`--configs-dir` makes configs explicit when running from another directory.
Missing configs or indexes fail before reports are written. Retrieval reports
include a SHA-256 corpus fingerprint, changed source files, and unindexed source
files. Check `corpus_matches_indexed_hashes` alongside revision metadata before
comparing scores: a matching commit alone does not establish index freshness.
Retrieval and call-accuracy reports also include node/edge counts and
`definitions_sha256`, a fingerprint of extracted names, kinds, source spans,
source text, and leading comments that is independent of node IDs. Its format is
recorded in the report; it excludes edges, embeddings, and other properties.
Source hashes can match even when extraction is incomplete: an older Express
index had 504 nodes and file MRR `0.770833`, while fresh JavaScript extraction
produced 9,601 nodes and restored `0.916667` on the same source corpus. Inspect
required-symbol coverage and definition fingerprints when comparing runs, and
use `build --force` to refresh extraction after extractor changes.

JavaScript and TypeScript extraction both retain adjacent standalone declaration
comments as searchable metadata, including JavaScript member and chained
assignments. Blank lines and trailing comments on earlier statements stop
attachment; stored source spans remain unchanged. On two fresh Express indexes
with identical 9,601-node/26,647-edge graphs, adding this metadata left file MRR
at `0.916667` and all four call checks passing. This confirms parity without
claiming a measured retrieval gain on those eight file-labeled queries.

The Flask config adds eight queries frozen before its first ranking run at
commit `49943b5a94413a530761350f04e896f76e8d620e`. Current search ranked a labeled
symbol first on all eight. Both graph reranking variants reduced that score.
Its seven call checks exposed dropped private-helper calls; these checks became
regression cases for the extraction fix, so post-fix call results are development
evidence. Python extraction retains leading-underscore calls, including explicit
dunder calls, and leaves binding/suppression decisions to resolution.

The Ky TypeScript config pins commit
`3541888878c4d303a8bc2ad61815f4e048f55a5d` and adds nine source-labeled direct-call
checks plus six retrieval queries. The first run passed all five positive and
four negative call checks with no unavailable symbols. Retrieval ranked the
labeled file first on all six queries, but symbol MRR was only `0.505556`;
`isRequest` was absent from the retrieved symbol candidates for the cross-realm
request question. Correct file retrieval therefore does not imply correct symbol
retrieval. A subsequent fix retains adjacent standalone TypeScript comments as
`leading_comments` metadata and searches them alongside each symbol's body.
Both extraction backends preserve source spans and stop comment attachment at
blank lines or trailing comments on earlier statements. On a fresh Ky extraction,
symbol MRR increased to `0.805556`, with `isRequest` now first for its query; file
MRR and all nine call checks stayed unchanged. Existing indexes require fresh
extraction to acquire this metadata: run `graphician build /path/to/project --force`
(with the same database and language flags used for the original build). These results are development measurements
on the same six queries, not held-out accuracy estimates.
Run either benchmark against the pinned checkout with:

```bash
graphician eval --repos ky --repo-path /path/to/ky --benchmarks call_accuracy,retrieval_quality --output-dir evaluate/results/ky
```

Use `--benchmarks call_accuracy` to evaluate the config's `[[call_checks]]`
tables. Each check names exact `caller` and `callee` qualified names and an
`expected` boolean (default `true`). Negative checks require both source-backed
symbols to be available; missing extraction evidence cannot count as a correct
absence. Reports include matching edge evidence, label/corpus hashes, unavailable
checks, and precision/recall restricted to the configured pairs. These small
development sets do not establish whole-graph precision, recall, or SOTA results.
`call_coverage` separately measures whether functions have actual CALLS edges;
definition and other relationship kinds do not count as calls.

Both retrieval methods use the same source corpus, honoring Git ignores where
available, and return up to 20 distinct files. Hybrid search retrieves up to 100
symbol candidates; the `rg` baseline ranks literal matches by count with stable
path ties. Reports include file Recall/Precision/nDCG@1/5/10/20, reciprocal rank,
retrieval and source-read latency, and estimated JSON context size from complete
source files. Token estimates use UTF-8 bytes / 4, rather than a model tokenizer.
The Python literal-search fallback is named explicitly when `rg` is unavailable.

`search_quality`, `token_efficiency`, and `agent_baseline` are compatibility names
for this same retrieval report. They no longer estimate savings against reading
the whole repository or infer relevance through partial symbol-name matches.
Reports record configured, indexed, and working revisions plus dirty-tree state.
Refresh the graph and check these fields before comparing results.
When a query has explicit file labels in the source corpus, a missing extracted
symbol remains an evaluated retrieval failure rather than being skipped. Reports
list `unavailable_symbols` per query and `queries_with_unavailable_symbols` in the
aggregate; stubs cannot satisfy symbol labels or required-symbol coverage.
Missing symbol-only labels without a source-file label remain unevaluated because
the benchmark cannot establish the intended source file from extraction evidence.

Graph reranking experiments are available separately from production search:

```bash
python evaluate/experiment_graph_reranking.py --config requests --repo-path /tmp/graphician-requests --output evaluate/results/graph-reranking-requests.json
```

This ablation compares baseline ranking with bounded candidate-graph diffusion
and a control that only reorders symbols within each file's existing result
slots. Reports preserve per-query results, corpus/label hashes, checkout
revision, and all strategy parameters. The initial development runs regressed
file ranking with unrestricted reranking. The within-file control improved
Click symbol MRR from 0.610 to 0.710 but slightly regressed Requests (0.6404 to
0.6397), so neither variant changes production defaults. The experiment is
not a reproduction of [RepoGraph](https://github.com/ozyyshr/RepoGraph) or
[RepoHyper](https://arxiv.org/abs/2403.06095), and does not establish SOTA results.

`Edge.score()` combines the confidence class with per-edge evidence: extracted
edges score 1, ambiguous edges score 0, and inferred edges use a finite numeric
`properties["score"]` in `[0, 1]`. Missing or malformed inference scores remain
zero. Paths, impact costs, PageRank, adjacency matrices, transport output, and
SQLite writes use this shared score. A resolved call scored 0.7 therefore passes
a 0.5 confidence threshold and fails a 0.8 threshold. SQLite readers retain
numeric-only legacy inference scores; native and Python connections synchronize
committed changes, and active Python transactions use the same connection.

Native analysis snapshots automatically refresh after an attached edge's kind,
confidence class, or numeric score changes. Observers are weak, graph clones keep independent cache
ownership, and serialized edge evidence excludes observer bookkeeping. Cached
access still uses the graph revision. The extra cold-snapshot cost can be
measured separately:

```bash
python evaluate/benchmark_native_snapshot.py --edges 5000 --repetitions 3
```

The legacy cache in this benchmark is a timing baseline that deliberately stays
stale after edge mutation; it is not a correctness-equivalent alternative.
Allocation figures cover Python memory, excluding native Rust allocations.

Module resolution indexes exact source paths and Python module suffixes instead
of scanning the file corpus for every import. To compare indexed lookup against
the reference scan, including full-build topology checks:

```bash
python evaluate/benchmark_module_resolution.py --size 500 --repetitions 3
python evaluate/benchmark_module_resolution.py --repo-path src/graphician --repetitions 3
```

The first command measures unique lookup latency, with index construction and
memory reported separately. The second measures full builds with one worker.
Both alternate strategy order and verify results; synthetic lookup speedups
should not be interpreted as full-build speedups.

Native (Rust/PyO3) vs. pure-Python implementations, measured on this repository:

| Operation | Python | Native | Speedup |
|---|---:|---:|---:|
| Full CLI build and SQLite save | 2.103 s | 1.866 s (median) | ~1.1x |
| Type resolution (1,500 unique placeholders) | 798.119 ms | 13.720 ms | 58.2x |
| Rust extraction (500 functions) | 35.56 ms | 8.29 ms | 4.29x |
| Call resolution (3,000 ambiguous calls) | 42.252 ms | 22.204 ms | 1.90x |
| Full SQLite load (5K nodes / 15K edges) | 95.731 ms | 78.595 ms | 1.22x |
| Incremental SQLite save (1% nodes changed) | 52.859 ms | 35.874 ms | 1.47x |
| Full SQLite save (5K nodes / 15K edges) | 59.548 ms | 49.563 ms | 1.20x |
| Flow materialization | 0.358 s | 0.180 s | ~2.0x |
| Native snapshot access (10K nodes / 30K edges, reused) | 42.072 ms (cold) | 20.919 ms | 2.01x |

Native extraction is enabled for Rust, TypeScript, JavaScript, Java, and C++, with
automatic fallback to the Python implementation (`GRAPHICIAN_NATIVE_EXTRACTORS=0`
forces the fallback explicitly). The installed wheel loads as `cp311-abi3` across
supported CPython versions.

### Coverage baseline

| Metric | Value |
|---|---:|
| File extraction | 225 / 225 (100%) |
| Definition source locations | 100% |
| Call resolution | 96.25% |
| Functions with callers | 29.87% |
| Functions with callees | 80.11% |
| Static production functions linked to tests | 20.87% |
| Connected graph nodes | 99.94% |

All six supported languages — Python, Rust, TypeScript, JavaScript, Java, and C++
— have parity fixtures requiring complete source-location coverage and resolution
of an unambiguous local call.

## Configuration

Graphician auto-discovers `graphician.db` in the current directory. Store file path:

```bash
graphician --db /custom/path/graphician.db build .
```

## Development

```bash
# Install in editable mode
pip install -e ".[dev,embeddings,jedi]"

# Run tests
pytest

# Native Rust unit tests (link Python for the test executable)
cargo test --manifest-path graphician-native/Cargo.toml --no-default-features --lib

# Lint
ruff check

# Type check
mypy graphician
```

## License

MIT

TypeScript extraction retains named namespaces (including dotted and nested
namespaces) as source-backed module nodes. Namespace initializers and nested
functions own their respective calls; ambient namespace signatures remain
searchable declarations without executable bodies. Namespace-local bindings and
reassignments do not become file-local bindings. Both backends were checked
against four namespace functions in Zod's `v3/helpers/util.ts` and
`v3/helpers/errorUtil.ts` at commit `19c40d2072288b4cafec851e9d056a72a88e5973`.
Both resolvers also resolve the source-verified
`util.getValidEnumValues → util.objectValues` call in those files; the conditional
`objectKeys` binding remains unresolved. Qualified namespace member calls now
require exports at each namespace boundary, including through named barrel
aliases. Parameters shadowing a namespace cannot be overridden by type-name
heuristics. These checks do not establish complete namespace import resolution,
cross-file declaration merging, or external string-named module augmentation
support.

Namespace resolution also follows local publication aliases such as
`namespace API { ... }; export {API as Service}`. Ambient namespaces record
`implicit_exports`: member declarations are public by default, while an explicit
export declaration (including `export {}`) disables that default. Explicit named
exports and aliases then identify the public members. Both extraction backends
retain this evidence, including `export declare namespace` wrappers. This follows
TypeScript's [binder export-context rule](https://github.com/microsoft/TypeScript/blob/v5.9.3/src/compiler/binder.ts#L2306-L2318).

Relative JavaScript/TypeScript imports can fall back to source-backed `.d.ts`
declarations, including directory `index.d.ts` files and `.js` import specifiers.
An indexed implementation takes precedence over its declaration companion.
Declaration-module implicit exports require module syntax; global declaration
scripts are not treated as ES modules, and explicit export declarations disable
the implicit default. This is a source-graph fallback, not full `tsconfig`,
package-exports, or compiler module-resolution emulation.

Dotted namespace shorthand preserves its intermediate scopes: in
`namespace API.Inner.Deep`, `API` binds only `Inner`, and `API.Inner` binds only
`Deep`. The deepest namespace owns the body declarations. Inner dotted names
are exported even when the outer namespace is file-local, matching TypeScript's
[NestedNamespace export flag](https://github.com/microsoft/TypeScript/blob/v5.9.3/src/compiler/utilities.ts#L7232-L7237).

`build` records an `extraction_fingerprint` covering package extraction/core/
analysis Python sources, parser dependency versions, Python version, and the
active native binary. When an existing index has a different or missing token,
plain `build` performs a full extraction even if source hashes match. Matching
source and extraction fingerprints retain the unchanged-file fast path.
`build --force` remains available. Fingerprints are cached within a process;
restart long-running processes after code upgrades. Evaluation reports expose
`indexed_extraction_fingerprint` alongside the extracted-definition fingerprint.
This invalidation token does not attest graph correctness. CLI `update`, hook
`rebuild`, and watcher updates also check it before attempting incremental work.
A mismatch triggers full extraction; only successful persistence stamps the new
fingerprint and indexed revision. Foreground `build` and `update` commands wait
for the project writer lock and hold it through extraction and saving; contention
prints a waiting message. This includes forced and unchanged-file builds.
Watcher and hook rebuilds use that same project lock, retain its inode between runs, leave
pending work queued when busy, and requeue drained paths after failures. This
also covers full rebuilds triggered by extractor changes; a failed extraction
keeps the previous stored graph and fingerprint. Hook rebuilds reject missing
project directories before creating lock or database files. Queue appends and
drains share a separate short lock, preventing a concurrent hook append from
being removed by a drainer. Multiprocess regression coverage checks that all
180 distinct paths from three hook writers are received. These file-lock
concurrency guarantees require `fcntl`; the existing fallback on other platforms
remains a no-op lock. Queued paths are normalized against the discovered and
previously indexed files: known current paths can force a refresh, known removed
paths are deletions, and outside/unknown paths are ignored. Saving an explicit
empty file-hash snapshot clears old hashes, including after the final source is
deleted; omitting the snapshot preserves existing hashes for graph-only saves.
