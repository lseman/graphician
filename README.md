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

> **Modern-only runtime:** the bundled Rust extension is required. Retired Python/Numba
> backends, polling, the unified MCP `graphician` tool, and old database migrations
> have been removed. See [supported paths and breaking changes](docs/MODERN_ONLY_2026_12_21.md).
> Older benchmark/changelog sections below describe the implementations measured
> at the time; their fallback comparisons are historical, not runtime options.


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
| `minilm` | Lightweight CPU queries against cached MiniLM weights |
| `embeddings` | Local embedding model (`sentence-transformers`) |
| `jedi` | Jedi-based Python call enrichment |
| `dev` | Test and lint tooling |

```bash
pip install graphician[embeddings,jedi,dev]
pipx install "graphician[embeddings,jedi]"
```

### Provider Integrations

The Claude Code and Codex plugin lives in [`plugins/graphician/`](plugins/graphician/).
It bundles the MCP server configuration and the agent skills.

| Provider | MCP setup |
|----------|-----------|
| **Logician** | `graphician install --client logician --build` |
| **Codex CLI** | `graphician install --client codex --build` |
| **Claude Code** | `graphician install --client claude --build` |
| **Cursor** | `graphician install --client cursor --build` |
| **VS Code** | `graphician install --client vscode --build` |
| **Pi (Agent)** | Use `plugins/graphician/skills/` and add guidance to your AGENTS.md |

#### Quick Setup

```bash
pipx install graphician
cd /path/to/your/project

# Build the project's index and register it as a Logician MCP server.
graphician install --client logician --build

# Preview another registration without changing files.
graphician install --client codex --dry-run
```

Repeat `--client` to select several clients, or use `--client all`. `--mcp`
selects only the project configs for Claude Code, Cursor and VS Code. Existing
settings and other servers are preserved. A different existing server entry
requires `--force`; an identical entry is left unchanged.

Each registration serves one project's index. Logician and Codex registrations
are user-wide; use `--name graphician-other` for an additional project's server.
`--repo` selects another project and `--db` selects an existing index. The
registered command pins this installation's Python environment and an absolute
index path, so it works when the client starts in a different directory.

MCP installation does not require Git and does not change hooks or AGENTS.md.
Add `--agents` for a managed instructions block or `--hooks` for Git rebuild
hooks. See [MCP installation](docs/MCP_INSTALL.md) for config paths, overrides,
validation and examples. Plugin installation remains available below for bundled
skills as well as MCP.

#### Pi Integration

Add this to your `AGENTS.md`:

```markdown
# Graphician Agent Instructions

- Start exploration with `graphician tool minimal_context --target "..."`
- Use `impact`, `traverse`, and `review_context` for bounded context
- Use `graphician gaps, bridge_nodes, large_functions` to find risky areas
- Fall back to direct file reads only after Graphician identifies relevant symbols
```

#### Claude Code and Codex Plugin

The plugin needs the `graphician` command on your `PATH` and a POSIX `sh`.
From a clone of this repository:

```bash
# Claude Code
claude plugin marketplace add ./plugins
claude plugin install graphician@graphician

# Codex CLI
codex plugin marketplace add ./plugins
codex plugin add graphician@graphician
```

The MCP server reads the database named by `GRAPHICIAN_DB_PATH`, or
`~/.graphician/default.db` if the variable is unset. Build your graph into that
database:

```bash
graphician --db "${GRAPHICIAN_DB_PATH:-$HOME/.graphician/default.db}" build /path/to/project
```

## Quick Start

### Build a graph

```bash
graphician build /path/to/project
```

Larger builds parse files in up to eight worker processes. Set
`GRAPHICIAN_WORKERS=1` to extract in a single process.

Discovery includes Python `.py`/`.pyi`, TypeScript `.ts`/`.tsx`/`.mts`/`.cts`,
and JavaScript `.js`/`.jsx`/`.mjs`/`.cjs`. Companion `.pyi` and TypeScript
declaration files remain queryable; import resolution prefers their matching
implementation when both exist.

Ruby (`.rb`, `.rake`), PHP (`.php`), C# (`.cs`), Kotlin (`.kt`, `.kts`),
Swift (`.swift`) and Lua (`.lua`) also have structural tree-sitter extraction:
definitions, lexical call ownership, static imports and base types where the
language has them. Select these with `--ruby`, `--php`, `--csharp`, `--kotlin`,
`--swift` or `--lua`; default builds include all languages. These adapters do not
provide compiler type inference or complete dynamic dispatch resolution.

Python overload signatures, conditional definitions and property accessors retain
separate source records. Additional declarations use `@LINE` qualified-name
suffixes and reference their canonical API through `canonical_qname`; call
resolution continues to use the canonical callable. Importable source packages
named `env` or `venv` are included when they contain `__init__.py` and no virtual
environment markers. Explicit exclusions and repository ignore rules still apply.

Root ignore rules preserve their leading-slash scope: `/app` does not hide
`src/app/`. Trailing-slash rules match directories, and single-star globs stay
within path components. `.graphicianignore` rules override `.gitignore` rules.
Ignored directories are pruned when there are no negation rules; with negations,
discovery keeps traversing so explicitly restored source files can be included.

`graphician update` parses only changed files. When edits leave a file's
definitions, imports and inheritance as they were, only the rows those files
affect are rewritten. Other changes, such as new, renamed or deleted symbols and
files, or edited documents, resolve the whole repository again. Set
`GRAPHICIAN_INCREMENTAL=0` to always do that.

Updates do not keep the previous graph. To compare revisions with `graph-diff`,
update with `--snapshot` or set `GRAPHICIAN_SNAPSHOTS=1`.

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

Test coverage here is static. A symbol counts as tested when a test calls it, or
reaches it through at most five calls. The two cases are reported apart as
`direct` and `indirect`, because an indirect call may depend on a condition the
test never meets. `coverage` also breaks test links down by language. Risk scores
and knowledge gaps use the same links; an indirectly tested symbol scores
between an untested one and one with a single direct test.

### Source excerpts for a task

```bash
graphician tool context_pack --params '{"query":"how are authorization headers removed on redirects","token_budget":2000,"max_items":10}'
```

Query-based context packs return indexed source excerpts with `line_start`,
`line_end`, relationship evidence, and `source_truncated`. Complete definitions
are preferred when they fit; oversized items use query-relevant whole-line
windows. Selection skips items that cannot fit and avoids overlapping ranges.
Indexed fragments that end mid-line before the declared symbol end are omitted.

The budget counts each excerpt's serialized ASCII JSON record, including
metadata, using bytes / 4 rounded up. The response envelope is excluded; this is
an estimate rather than a model tokenizer. Source is the indexed snapshot, so
rebuild after editing files. Extractors may omit indentation on a definition's
first line. `context_pack` requires `query`; target-only file-list responses are
no longer supported.

### Entity data-flow queries

`data_flow_slice` traces variable, parameter, or return dependencies within one
function owner. Data flow is computed from the function's indexed source when you
query it; builds do not store it. Name a flow entity as `var::`, `param::`, or
`return::` followed by the owner:

```bash
graphician tool data_flow_slice --params '{"target":"return::file::app.py::work","direction":"backward","max_hops":8,"token_budget":1000}'

# Or name the owner and variable directly
graphician tool data_flow_slice --params '{"target":"file::app.py::work","variable":"renamed","include_evidence":true,"max_hops":8}'
```

Directions are `backward`, `forward`, and `both`. Nodes and edges share the
serialized-record budget used by `minimal_context`; response metadata is excluded.
The response declares entity-level may-flow semantics. It does not represent
individual statement definitions, control dependencies, or a complete program
slice. Function hubs and variables belonging to other owners are excluded.
Receiver-field paths are owner-local entities; heap aliases are not resolved.
Global and nonlocal bindings are not modeled as local variables in this query.
Set `include_evidence` to return stored first-site source excerpts on supported
flow edges. Evidence shares the record budget; omissions are reported as
`evidence_budget`. These excerpts are supporting sites, not an exhaustive list
of definitions. Absolute locations require a matching owner-source snapshot;
otherwise locations refer to lines within the analyzed snippet.
If a parameter and local entity share a name, use `variable_kind` (`parameter`,
`local`, or `return`) to disambiguate; automatic lookup reports candidates.
Python owners also retain `analysis` diagnostics: snippet hash, parser-recovery
status, and known construct limits such as exception control flow or loop exits.
`analysis_status: unavailable` means diagnostics were not recorded. Available
diagnostics and an empty construct-limit list do not prove complete analysis;
the entity-level limitations still apply.
Simple loops without nested loops or early-exit constructs close modeled
loop-carried entity dependencies in at most two passes. More complex loops keep
the `loop_fixed_point` construct limit. This is not definition-versioned or
general control-flow analysis.
When the hop limit leaves eligible dependencies unexplored, the response sets
`truncated` and includes `max_hops` in `truncation_reasons`.

### Experimental statement slices

Analyze the definitions contributing to explicit return values in a stored Python
function snapshot:

```bash
graphician tool statement_slice --params '{"target":"file::app.py::work","token_budget":4000}'
```

Set `criterion_line` to a snippet-relative statement start line to slice a
particular assignment, import, iteration binding, or return instead. This works
without an explicit return and preserves separate overwritten definitions:

```bash
graphician tool statement_slice --params '{"target":"file::app.py::work","criterion_line":3,"token_budget":4000}'
```

All modeled sites starting on that line become roots. An unmodeled or unreachable
line returns an error. `criterion_node_ids` identifies the roots; response limits
can still truncate the returned records.

Set `criterion_column` alongside `criterion_line` to select an exact site start
when multiple sites share a line. Columns are zero-based UTF-8 byte offsets in
the original stored snippet, including its indentation. Returned nodes expose
`column_start` and exclusive `column_end`; for multiline sites, the end column
belongs to `line_end`. The analyzer maps columns back after dedenting its parser
input, so callers do not need to normalize indentation.

Use `direction: "forward"` with `criterion_line` to follow consumers of that
definition. Forward slices include the selected sites and their downstream uses;
they do not pull in the uses' other prerequisites. Overwrites stop propagation
from earlier definitions. The default direction remains `backward`.

```bash
graphician tool statement_slice --params '{"target":"file::app.py::work","criterion_line":3,"direction":"forward","token_budget":4000}'
```

Alternatively, select a formal input by `criterion_parameter`. Parameter and line
criteria are mutually exclusive. Forward slicing requires one of them.

```bash
graphician tool statement_slice --params '{"target":"file::app.py::work","criterion_parameter":"source","direction":"forward","allow_partial":true}'
```

Expression statements such as `send(value)` appear as `expression_use` sites,
with dependencies on their arguments and receiver. They retain the
`expression_effects` unsupported tag: observing a call's inputs does not model its
mutations or propagate values through its effects. Such results require explicit
partial-result opt-in.

`if` and `while` predicates appear as `condition_use` sites. Their source and
locations cover the predicate expression, so a multiline condition may start
after the `if` or `while` keyword. While predicates include reaching definitions
from normal and `continue` backedges; `break` exits bypass reevaluation. These
sites track values read by conditions. They do not add control-dependency edges
from conditions to guarded statements.

Explicitly requested partial analyses trace `with`/`async with` bodies and
left-to-right context bindings. `With`/`AsyncWith` remain unsupported tags:
context-manager entry/exit effects and exception suppression are not modeled.

Partial slices also expose `raise_use` sites for exception and explicit cause
inputs, and `assertion_use` sites for assertion tests and optional messages.
Assertions record possible reads of their messages; message evaluation depends
on failure and assertions may be optimized away. The `Assert` and
`exception_control_flow` unsupported tags remain explicit.

Partial `try` analysis traces the body, handlers, `else`, and `finally`. Handlers
may see lexical definitions from any body prefix; exception matching and implicit
exception effects are not resolved. Exception targets are cleared on handler
exit. A `finally` block that always returns or raises overrides pending return
roots. The `Try` unsupported tag remains, so these results require partial-result
opt-in and may overapproximate feasible handler paths.

Partial `match` analysis traces subjects, pattern bindings, guards, and case
bodies. Sequence/star, mapping/rest, class, OR, and AS patterns contribute
binding sites. Failed-pattern bindings remain conservative; a capture binds
before its guard is evaluated. An unguarded irrefutable case ends the unmatched
path. `Match` remains unsupported because matching protocols, side effects, and
precise case feasibility are not resolved. See the
[Python matching reference](https://docs.python.org/3/reference/compound_stmts.html#the-match-statement).

Fixed literal unpacking keeps component-specific definitions. For example,
`left, right = first, second` links `right` only to `second`. All RHS reads use
the entry environment before target writes, preserving swaps and repeated-target
assignment order. Nested literal shapes and chained assignments are supported;
unknown shapes and starred RHS expansions retain conservative grouping. Separate
binding records can share a statement span; `defines` identifies each binding.

Starred targets also project fixed literal shapes: in
`head, *rest, tail = first, second, third, fourth`, `rest` depends only on
`second` and `third`. Empty captures have no parameter inputs. Nested captures
and repeated target names preserve the same simultaneous-read/write ordering.

Whole-expression assignment expressions create `assignment_expression` sites
in direct `if`/`while` conditions, `for` iterables, assignment RHSs, and returns.
Nested whole captures evaluate from the inside out. A loop-test capture binds
even when the test is false; iterable captures bind before zero or more loop
iterations. Boolean `and`/`or` and conditional expressions also propagate capture
bindings through separate execution, skip, and branch states. Later Boolean
operands see earlier evaluated captures; skipped captures preserve incoming
bindings. This is a conservative may-flow analysis without truth-value constant
propagation. Captures inside remaining unmodeled expression forms retain
`assignment_expression_flow` and require partial-result opt-in.

Eager binary/unary operators, comparison chains, attribute/subscript receivers,
slice bounds, and call expressions also propagate captures in evaluation order.
Named augmented assignments load the old target before evaluating the RHS.
Calls evaluate the callee, positional/starred arguments, then keyword values,
following the [Python call rules](https://docs.python.org/3.12/reference/expressions.html#calls).
This traces lexical inputs and bindings; operator protocols, heap access effects,
and callee bodies remain unmodeled. Captures in unhandled comprehension/deferred
forms still require partial-result opt-in.

Tuple, list, set, and dict literals evaluate captures in element order, with
dictionary keys before their values. Unpacking evaluates the complete RHS before
writing targets and caches only the component reads needed for projection. This
preserves earlier reads even when a later RHS capture rebinds the same name,
including nested and starred unpacking.

`criterion_status` distinguishes a matched site from `no_explicit_returns` and
`no_analyzed_return_sites`. The latter means return syntax exists in the owner
but no return site was analyzed, for example inside unsupported syntax or after
an unconditional raise. `syntactic_return_count` excludes nested functions;
`analyzed_return_count` reports the return sites modeled by this analyzer.
A matched criterion can still have no returned records when the response budget
is exhausted; that case is reported as truncation.

This experimental operation distinguishes overwritten assignments and follows
structured branches and loops. Local imports contribute binding definitions,
including aliases and dotted imports; import execution effects are not modeled.
Unsupported constructs are rejected by default;
`allow_partial: true` explicitly permits a partial result. Capped or incomplete
stored snippets are rejected. Locations are snippet-relative, with the stored
function's starting line reported separately.

In partial results, deleting a lexical name removes its prior definitions.
Deletion remains unsupported because unbound-name exceptions and heap deletion
are not modeled.

`token_budget` bounds returned node and edge records; response metadata is outside
that estimate. `limit`, `include_source`, and `source_char_limit` control detail.
`max_analysis_nodes` and `max_analysis_steps` bound analysis and return an error
on exhaustion. The operation excludes heap aliases, interprocedural effects, and
control dependencies, and does not change the indexed entity graph.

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
| `compact` | Shrink the index file by reclaiming unused space |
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
Graph stats: 5261 nodes, 27554 edges

Node kinds: 2999 function, 838 method, 536 module, 373 file, 332 class, 91 section, 44 concept, 18 package, 14 type, 7 diagram, 7 document, 2 variable
Edge kinds: 17261 calls, 3857 tested_by, 3556 defines, 2673 imports, 120 mentions, 46 illustrates, 23 depends_on, 18 inherits
```

Execution flows and data flow are not stored: they are computed when queried.

## Source-aware search

Descriptive questions search extracted function bodies and docstrings as well as
names and paths. Source retrieval splits camelCase identifiers and uses Porter
stemming, prioritizing complete query-term coverage before partial matches.
Exact identifier lookups retain the metadata search path.

When the index holds learned embeddings (see [MiniLM](#fast-first-query-with-minilm)),
descriptive questions blend them with the source ranking by weighted reciprocal
rank, so a semantic match can move ahead of a symbol with more matching words.
Scores for these queries are blended rank scores, comparable only within one
response. The built-in hash model is excluded from the blend.

On the labeled development queries, symbol MRR rose from 0.723 to 0.776 (34
queries) while file MRR fell from 0.948 to 0.927 (42 queries). On 334 commit subjects from six other
repositories, using changed files as labels, file MRR rose from 0.559 to 0.600
and the top-5 file hit rate was effectively unchanged (0.772 to 0.769).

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

### Index size

SQLite keeps deleted pages for reuse, so an index stays large after a project
shrinks. Builds and updates rewrite the file when at least 16 MiB and a quarter
of it are unused. Run `graphician compact` to do this at any time; it also
converts embeddings stored as float64 by earlier versions to float32. Older rows
remain searchable without conversion. Versions before this change ignore float32
rows, so restart running servers after upgrading.

## Embedding query compatibility

`GraphStore.semantic_search()` automatically encodes queries only for the built-in
`ariadne-hash-v2` model. For learned or external indexes, pass a `query_vector`
produced by the same encoder. If the database contains multiple embedding models,
also specify `model`. Search checks vector dimensions and never compares different
model spaces. Retrieval streams stored vectors and retains the top results without
materializing and sorting the full score list.

### Fast first query with MiniLM

For databases indexed with `all-MiniLM-L6-v2`, install
`pip install "graphician[minilm]"` or `pipx inject graphician huggingface-hub safetensors tokenizers`.
The lightweight encoder reads the local Hugging Face cache for
`sentence-transformers/all-MiniLM-L6-v2` at revision
`1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. It requires the original
`model.safetensors` and `tokenizer.json` and never downloads files.
It uses float32 NumPy inference with an approximate GELU, so near-tied
similarities may change order. To force the reference encoder, set
`GRAPHICIAN_MINILM_BACKEND=sentence-transformers` before starting the server.

Use the `embeddings` extra to build learned embeddings or load other revisions
and models. When the lightweight path is unavailable, Graphician tries
Sentence Transformers if installed, then other indexed models such as
`ariadne-hash-v2`. The MCP server defaults to at most four OpenMP threads
when neither `OMP_NUM_THREADS` nor `MKL_NUM_THREADS` is set; one-shot CLI
queries default to one, which is as fast and uses far less CPU.

## Bounded agent context

`minimal_context` accepts `limit` (default 50 nodes), `max_edges` (default 200),
and `token_budget` (default 4000). Edges connect returned nodes only. Responses
include `truncated` and `truncation_reasons`. The token budget estimates serialized
node and edge records from JSON bytes / 4; response metadata is additional.
For repeated queries, use `graphician worker` or the MCP server to reuse the
in-process graph and search indexes.

Targets can also be natural-language questions or ambiguous bare names:

```bash
graphician tool minimal_context --params '{"target":"how are function calls resolved","seed_limit":3,"include_source":true,"token_budget":3000}'
```

Exact qualified names, node IDs, and unique names retain their direct-resolution
behavior. Other targets use hybrid search to select up to `seed_limit` source-backed
roots (default 3, maximum 10), admitted before their neighbors. Responses expose
`query`, `resolution_method`, and `resolved_seeds` with scores and search evidence;
these are ranked candidates rather than a claim of unique symbol resolution.
All roots share the node, edge, and token limits. Unknown qualified names and node
IDs still return an error. `include_source` remains opt-in, and snippets come from
the indexed snapshot. Resolution metadata is outside the node-and-edge budget.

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

Python method calls are resolved by inferring the receiver's type from project
evidence: constructors, annotations, return values, attributes, `with` and `for`
targets, `super()` and pytest fixtures. When the evidence is missing or allows
several methods, the rules below apply. Measured as the share of in-project
targets that the graph links, before and after this inference:

| Project | Reference | Before | After | Links that agree |
|---|---|---:|---:|---:|
| Graphician | calls executed by its tests | 0.80 | 0.90 | 99.8% |
| requests | jedi, method calls | 0.67 | 0.98 | 100% |
| flask | jedi, method calls | 0.65 | 0.98 | 99.1% |
| httpx | jedi, method calls | 0.84 | 0.98 | 99.2% |
| rich | jedi, method calls | 0.76 | 0.95 | 100% |
| click | jedi, method calls | 0.86 | 0.95 | 99.9% |
| jinja | jedi, method calls | 0.88 | 0.94 | 100% |
| attrs | jedi, method calls | 0.46 | 0.78 | 96.3% |

Calls that jedi could not resolve are not scored. Subclass overrides are linked to
the declared type's method. An edit that changes an attribute's type, or what a
special method returns, rebuilds the graph instead of patching it.

Python calls into a PyO3 module link to the Rust function, method or `#[new]`
constructor they run. The link needs an import of the compiled module, directly,
through a re-export or `import_module("...")`, and a matching `#[pymodule]`
registration; a shared name is not enough. A `.pyi` stub supplies types and then
leads to the Rust code. Of the 80 native calls executed by Graphician's tests, 77
are linked.

A Python function passed as an argument is linked to the function that calls the
parameter: after `helper(work)`, a `helper` that runs `fn()` calls `work`. Defaults,
forwarding helpers and nested wrappers are followed. Both ends must resolve to one
project function. A parameter given more than ten functions gets no links, nor does
project code given a function from a test. Functions stored on an object, or passed
to a library such as `executor.submit(work)`, are not followed.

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

The bundled Rust extension is required for Python, Rust, TypeScript, JavaScript,
Java, C++, and Go extraction and graph analysis. Missing or incompatible native
code raises an import error. The wheel uses the `cp312-abi3` ABI. See the
[native engine guide](graphician-native/README.md) for build instructions and
the current snapshot and path query APIs.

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

# Explorer JavaScript checks (Node 22; no npm install required)
node --check static/app.js
node --test tests/js/*.test.cjs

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

Class method and constructor signatures remain searchable declaration nodes in
both extraction backends. An overload implementation replaces its signature's
stored source and retains its executable calls. Method fallback also respects
implementation precedence when a partial graph lacks the implementation method.
Both backends extracted all ten class method signatures from EventEmitter3's
[`index.d.ts`](https://github.com/primus/eventemitter3/blob/b0144e940ace8add8f335a8adfbed9284eb419f3/index.d.ts)
without attributing runtime calls to the signatures. Ky's nine configured call
checks still pass on a fresh index; these are development checks, not whole-graph
accuracy measurements.

TypeScript abstract classes and abstract method signatures are retained in both
backends, including namespace-local classes. Class names enter lexical binding
metadata even when tree-sitter represents them as `type_identifier`; signature
parameters do not leak into the enclosing module. Abstract methods carry
`is_declaration` and `is_abstract`, while concrete methods retain their bodies and
calls. Source checks against Zod's pinned `v3/types.ts` verify `ZodType`, its
abstract `_parse` signature, and the concrete `_getType -> getParsedType` call.
This validates those extraction records, not complete abstract dispatch.
TypeScript class `extends`/`implements` and interface `extends` clauses now emit
heritage edges from the declaration rather than searching its body. Generic
arguments are erased from static qualified references; computed class bases stay
unresolved. Type resolution uses TypeScript source-local declarations and value
import aliases instead of globally guessing a same-named class. Two source-backed
checks against Zod verify `ZodString -> ZodType` and `ZodStringDef -> ZodTypeDef`
with both extractors and resolution paths. Direct named, inline, and namespace
type-only imports now resolve for `implements` and interface `extends`, using
separate `type_imported_symbols` evidence. Runtime calls and class `extends`
continue to use value bindings. Explicit type-alias nodes can be heritage
targets without becoming runtime base classes. A source-backed Zod check verifies
`ParseInputLazyPath implements ParseInput` through the inline type-only imported
object alias in `helpers/parseUtil.ts`, across both extractors and resolution
paths. Type-only named, wildcard, namespace, and local re-exports now forward in
the type resolver through separate export metadata. Runtime resolution keeps its
value-only export view. Regression checks cover cyclic barrels and conflicting
wildcard exports; conflicts remain unresolved. Source-backed checks verify Ky's
public `Options` and `NormalizedOptions` type exports through `source/index.ts`
in both backends, while the same names remain unavailable as runtime exports.

Python control-flow suites retain imports and nested definitions in their
enclosing lexical scope in both backends, including `try`, `if`, loops, `with`,
and `match`. Nested callable bodies keep their own call ownership. Source checks
against Requests' `compat.py` retain both `simplejson`/`json` import alternatives
and their exception imports; extraction does not establish which branch runs.
Call resolution requires alternative import bindings to agree on their source
targets. A missing or conflicting alternative keeps the call unresolved;
alternatives that converge through re-exports can still resolve.
Supertype resolution applies the same agreement rule to conditional imports.
An unindexed fallback cannot make the indexed alternative a definite base class;
converging aliases can still resolve. Regression checks cover named and qualified
Python bases with both extraction backends and both resolution paths.
Fresh Requests and Ky indexes pass their original 3 and 9 labeled call checks
after these changes, with corpus hashes matching the indexed files. The separate
`requests-conditional` config adds two source-verified checks for Requests'
[`SOCKSProxyManager` fallback](https://github.com/psf/requests/blob/3c7baaa05ab4aa49cc819ce3a819d260de19c157/src/requests/adapters.py#L62-L67):
its direct `InvalidSchema` call is retained, and an unrelated imported `RetryError`
is not attributed to it. Both checks pass. These development pairs do not measure
whole-graph precision or recall.

`evaluate/compare_python_backends.py` compares source-backed Python definitions
(including line ranges and stored-source hashes), raw call ownership/receivers,
and import ownership/bindings. It requires the native extension and records the
checkout revision, per-file hashes, and extraction fingerprint. It exposed and
helped fix native overloads retaining their first signature and native source
text being sliced twice with absolute line numbers. The repaired backends agree
across 60 source files in the pinned Requests, Click, and Flask checkouts: 1,342
definition records, 3,525 call records, and 970 import records. Comparison uses
sets and does not check duplicate counts, resolved calls, or data flow; agreement
is not an independent accuracy oracle.
The same comparison also agrees on Graphician's 179 Python source files (1,442
definitions, 8,747 call records, and 1,210 import records in the development
snapshot).
Call-record comparison includes per-call comprehension shadowing evidence, so
otherwise identical calls with different lexical bindings remain distinct.

Python module initializers now own their direct call records in both backends.
Function/class bodies and deferred lambda bodies do not leak their calls
into the module; enclosing functions also exclude deferred lambda-body calls.
Lambda default-argument calls belong to the creation scope, including nested
lambda defaults; lambda bodies are not represented as separate callable nodes.
The `requests-module-init` config verifies two module-level calls and one negative
ownership pair against pinned Requests source; all three pass on a fresh index.
Conditional initialization calls represent static possibilities, not observed
execution.
Named function defaults also belong to their creation scope. Class base and
metaclass expressions belong to the enclosing scope, while class-body
initializers and method defaults belong to the class node. Annotation evaluation
is not modeled by this change. The separate `flask-class-init` config checks
Flask's class-body construction of `SecureCookieSessionInterface` and verifies
that the containing module does not duplicate that direct call; both checks pass
on a fresh index of the pinned Flask checkout.

Python comprehension targets now constrain individual call records. List, set,
dictionary, and generator comprehensions do not reuse same-named imports for
their local targets. The first iterable retains the enclosing binding, including
when nested inside another comprehension. Both project-call resolution and
library-stub resolution honor this evidence; the enclosing function's imports
remain available outside the comprehension. This does not create separate
callable graph nodes for comprehension bodies or infer iterable element types.

```bash
python evaluate/compare_python_backends.py /path/to/requests \
  --source-dir src/requests --output /tmp/requests-backend-parity.json
```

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

Self-index validation on the current working tree uses a separate database.
The existing eight-query Graphician smoke set initially scored file MRR
`0.463542` with 22,885 nodes and 68,770 edges; this is development evidence and
shows remaining retrieval gaps. A subsequent call-attribution fix keeps Python
and JavaScript call/subscript receivers unresolved in the library-stub fallback
instead of inventing imported members such as `json.dumps(...).encode`.
Direct imported calls preserve their module and alias identities. Native Python
imports now retain binding/loaded-module metadata and lexical owners, and the
single-file adapters retain structural-edge properties. Direct function-local
imports are also retained by the pure Python adapter. A fresh self-index after
these changes contained no imported-member stub names with call/subscript syntax;
this check does not establish whole-graph call accuracy.

A documentation-weight ablation is available without changing production search:

```bash
python evaluate/experiment_documentation_ranking.py --config requests --repo-path /path/to/requests --db /path/to/requests/graphician.db --output evaluate/results/documentation-ranking-requests.json
```

It adds a separately weighted FTS field from stored Python AST docstrings and
leading declaration comments. Incomplete stored Python snippets omit the AST
docstring. Runs require matching source/index hashes and assert that the
extracted-definition fingerprint stays identical across variants. At weight 4:

| Development set | Baseline file MRR | Documentation file MRR | Baseline symbol MRR | Documentation symbol MRR |
| --- | ---: | ---: | ---: | ---: |
| Graphician (8) | 0.463542 | 0.539930 | unlabeled | unlabeled |
| Requests (12) | 0.958333 | 0.916667 | 0.640377 | 0.536147 |
| Click (8) | 0.937500 | 0.937500 | 0.610227 | 0.594407 |
| Ky (6) | 1.000000 | 1.000000 | 0.805556 | 0.805556 |

The gain on Graphician did not transfer consistently. Production ranking stays
unchanged; these are development ablations, not held-out or agent-success results.

The Python native batch adapter honors `file_qns` and `source_paths`, including
files with identical basenames in different directories. Single and batch native
results pass through one metadata-preserving converter; synthetic import nodes
remain source-less. The raw native batch API accepts an optional `file_qn` per
record and reports missing required fields as `ValueError`. Older extensions
that ignore requested identities trigger single-file fallback before any wrong
batch identities enter the graph. Existing native batch default path-based names
are preserved.

Python adapters attach compiler symbol-table evidence for local and reassigned
names, including parameters, imports, global/nonlocal writes, and generic type
parameters. Call resolution uses that evidence to block stale import identities;
method lookup skips class-local bindings, while comprehension targets remain in
their own scope. The analysis uses `symtable` without executing project code and
supports both the pure and native Python adapters. If the running compiler cannot
analyze the source syntax, AST extraction remains available without this binding
evidence. The scoped behavior follows Python's
[symbol-table API](https://docs.python.org/3/library/symtable.html).

A fresh retrieval run after the Python source/ownership fixes preserved Requests'
file/symbol MRR at 0.958333/0.640377 and Click's at 0.937500/0.610227 on unchanged
queries, labels, and corpus hashes. Extraction correctness gains did not improve
these retrieval scores.

`evaluate/experiment_parent_context.py` tests a separate enclosing-class
documentation field for methods. Original source fields remain unchanged and
each variant verifies identical graph-definition and corpus fingerprints. The
following are development results, not held-out or agent-success measurements:

| Dataset | Baseline symbol MRR | Parent weight 0.25 | Parent weight 1 | Parent weight 2 |
| --- | ---: | ---: | ---: | ---: |
| Requests (12 queries) | 0.640377 | 0.636806 | 0.636806 | 0.636806 |
| Click (8 queries) | 0.610227 | 0.547727 | 0.663889 | 0.726389 |
| Flask (8 queries) | 1.000000 | 0.737500 | 0.719853 | 0.615686 |

Weight 2 improves Click's file MRR from 0.937500 to 1.000000, while Flask's falls
from 1.000000 to 0.770833. Requests' file MRR stays 0.958333. Parent documentation
helps some type-conversion methods but also promotes unrelated methods that
share the same class context. Production ranking is unchanged.

```bash
python evaluate/experiment_parent_context.py --config click \
  --repo-path /path/to/click --db /path/to/click/graphician.db \
  --output /tmp/click-parent-context.json
```

TypeScript-only import/export indexes for supertype resolution are built lazily,
when the planner first encounters type-context heritage. Python-only graphs avoid
that extra index work. On the same loaded Requests graph (4,398 nodes, 16,892
edges), an alternating-order comparison measured median planning time of 34.06 ms
before and 20.06 ms after. Ky (18,616 nodes, 38,854 edges), which needs the type
indexes, measured 87.94 ms before and 88.67 ms after. Each variant used 11 samples
after warmup; canonical constraint fingerprints matched for both graphs. These
are local planner-only measurements, not end-to-end indexing benchmarks. The
captured planner source and timing samples are in the development result
`evaluate/results/type-constraints-lazy-indexes.json`.

Tool responses for indexed repositories now include compact `_index` metadata
when the persisted extraction fingerprint is missing or differs from the running
extractor: `extraction_state` is `missing` or `changed`, and `requires_rebuild` is
true. This applies to one-shot and cached queries, including `no_hints` requests.
Queries remain available and do not walk repository files for this check.
The explicit `freshness` operation checks source hashes as well and reports
`state: stale` when extraction compatibility requires a rebuild, even if all
source bytes still match. Its `extraction` field includes the indexed/current
fingerprints. A matching extraction fingerprint alone does not establish source
freshness. As with build invalidation, long-lived processes must restart after
upgrading extraction code because the running fingerprint is cached per process.

Cached tool queries fingerprint the main database and nonempty WAL using file
identity, size, and nanosecond modification/change timestamps. They reload after
WAL-only commits or atomic database replacement, including replacement that
preserves modification time. A graph loaded while the fingerprint changes is
not cached under the newer stamp; the completed query may return its older
snapshot, and the next query reloads. Empty WAL creation/removal does not defeat
cache reuse. Regression checks isolate this cache protocol with one SQLite
driver.

`evaluate/reproduce_sqlite_interop.py` exposed a mixed SQLite handle failure in
the Python 3.12 environment: Python used SQLite 3.53.1 while the native extension
used SQLite 3.54.0. SQLite documents that [separate library copies do not share
same-process lock bookkeeping](https://www.sqlite.org/howtocorrupt.html).
Native persistence now requires matching SQLite versions and the same
`sqlite3_libversion` entry-point address. If identity cannot be established
(including a hidden built-in Python SQLite or an older extension without the
probe), GraphStore uses canonical Python persistence. Native extraction and graph
algorithms remain available. This may trade persistence speed for compatibility
in those environments.

The temporary-database reproducer now passes with a pinned Python reader and an
open writer in both tested runtimes: Python 3.12 uses Python persistence with zero
native load dispatches, while Python 3.14 shares SQLite 3.54.0 and performs a
native load. Both observe the committed graph update and pass `integrity_check`.

The worker's graph cache retains at most four recently used database graphs.
Cache hits refresh recency; older entries are evicted and reload from their
unchanged databases when needed. Invalidated entries are released even if a
subsequent reload fails, without evicting a newer entry installed by another
query. The limit bounds retained graph count, not bytes per graph or snapshots
still in use by active queries. Lifecycle regressions verify graph collection,
recent-query cache hits, and correct reloading after eviction.
Database-file symlinks use the canonical target path for both the cache key and
WAL fingerprint, so committed WAL updates remain visible through aliases.

`evaluate/compare_extraction_backends.py` extends the comparison to Python,
JavaScript, and TypeScript. Format version 2 includes type/namespace definitions,
declaration flags, stored-source hashes, raw calls, import/re-export bindings,
and heritage edges. `compare_python_backends.py` remains a compatible entry point.
The comparison exposed two source-evidence bugs: native TypeScript declarations
included unrelated statements sharing their lines, and the generic adapter
assigned source paths to synthetic base types. Native TypeScript now stores exact
AST spans with the existing UTF-8-safe 10KB cap and preserves CRLF text. Synthetic
nodes without source locations no longer acquire the importing file's path.

The JavaScript comparison also exposed early native filtering of calls named
`set`, `trim`, `concat`, and other names from the cross-language suppression list,
as well as underscore-prefixed project functions. JavaScript now retains these
raw call records and lets scoped resolution decide their targets. Regression
checks verify private and builtin-named project functions in both resolution
engines.

The revised comparison agrees across Ky's 31 TypeScript source files (247
definitions, 596 call records, 99 import records, 11 heritage records), Express's
six JavaScript library files (112 definitions, 311 calls, 57 imports), and
Requests' 19 Python source files (300 definitions, 823 calls, 214 imports, 56
heritage records). This is backend agreement on pinned development sources, not
an independent accuracy measurement. Fresh indexes still pass Express's four and
Ky's nine existing call checks; Express file MRR remains 0.916667 and Ky
file/symbol MRR remains 1.000000/0.805556 on their frozen development queries.

```bash
python evaluate/compare_extraction_backends.py /path/to/ky \
  --language typescript --source-dir source --output /tmp/ky-backend-parity.json
```

JavaScript and TypeScript callable records now identify arrows' lexical `this`
binding. Receiver inference follows enclosing arrows to a method/class owner,
while a regular function stops that lexical chain. Assigning an arrow to an
object property does not bind `this` to that object. Regression checks cover the
previous false property-owner target, missing method targets inside arrows,
nested arrows, and regular-function boundaries. This models lexical method/class
ownership; it does not establish general runtime rebinding or constructor-function
inference. Backend comparison includes the new binding evidence.

The separate `express-assigned-methods` config verifies `app.enable -> app.set`,
`app.disable -> app.set`, and the absence of a direct `app.disable -> app.enable`
call on pinned Express source. All three new development pairs pass, alongside
Express's four and Ky's nine original call checks on fresh matching-corpus
indexes. These are configured source-verified checks, not whole-graph accuracy.

The TypeScript fallback now selects the TSX grammar for logical `.tsx` and `.jsx`
source paths, including staged files whose physical names lack those suffixes.
This preserves JSX attribute callback scopes and separates deferred event-handler
calls from component execution. Regressions cover Unicode JSX, explicit callback
ownership, and logical source-path mapping.

Source checks use Zustand commit `9fed2eb2f3af672da9f7bf694b996df3831fc207` without
executing its code. Backend comparison agrees across the two starter source files
and 16 TypeScript test files. In `tests/shallow.test.tsx`, the old-grammar ablation
loses the enclosing `describe` callback in the inline event handler's qualified
scope; selecting TSX restores the native extractor's ownership. The starter's
named-definition and raw-call inventories are unchanged in that ablation. These
are source/extraction checks, not browser execution or whole-graph accuracy;
JSX-implied component invocation is not modeled as an explicit call edge.

All seven language adapters (including TSX input) now report tree-sitter
recovery through `parse_has_errors`, `parse_error_count`, and at most eight
`parse_error_samples`. Counts include ERROR and inserted MISSING nodes; samples
use one-based lines and UTF-8 byte columns, without copying source fragments.
Partial extraction remains available and retains successfully parsed definitions.

`tool status` includes a `parsing` summary with checked/unchecked file counts,
files with recovery errors, error-node counts, and at most five affected file
paths. Files from older indexes or unsupported diagnostic paths remain explicitly
unchecked. These are syntax-tree diagnostics, not compiler/type-check results:
recovery may reflect a grammar limitation, and a clean parse does not prove the
source compiles.

Backend comparison format 3 also compares recovery metadata and records affected
or unchecked files. Both backends report no recovery errors across Ky's 31 source
files. On the pinned Zustand checkout, both report two recovery nodes in
`tests/ssr.test.tsx`, at commas in generic `vi.importActual<typeof import(...)>`
calls. This shared recovery case was invisible to backend-agreement checks alone.
A temporary CLI build with a valid function followed by malformed TypeScript
preserves the function and reports the affected file through `status`.

File nodes now cover the complete input in all seven language adapters, in both
backends: ranges start at line 1 and end at the one-based EOF row, including a
terminal empty row after a trailing newline. Stored source snippets retain the
existing UTF-8-safe 10,000-byte cap independently of the range.

Go import extraction now walks import specs directly instead of relying on a
native query that failed silently. Grouped, renamed, blank, dot, and raw-string
imports retain module dependency edges; this does not establish package binding
or call-target resolution. A development check against `google/uuid` at
`2d3c2a9cc518326daf99a383f07c4d3c44317e4d` found identical native/fallback import
edges across 23 Go files (58 edges). The repository's code was not executed;
backend agreement alone is not an accuracy benchmark.

Go methods retain receiver-qualified identities for value, pointer, and generic
receivers (`Box.Save`, `(*Box).Save`, and `Box[T].Save` share the `Box` owner).
Type declarations are visited before methods so an inferred receiver cannot hide
a real declaration later in the same file. Receivers without a local declaration
remain source-less inferred nodes; this does not resolve package-wide type
identity. The pinned `google/uuid` check above also yields 34 matching method
identities across backends, including `UUID.String`.

Go extraction also retains syntactic calls with builtin-like, generic, or
underscore-prefixed names until binding resolution. Local declarations named
`print`, `len`, `open`, `get`, `write`, `parse`, and `_helper` remain resolvable in
both backends and both resolution engines. On the same pinned `google/uuid`
checkout, the backends agree on 491 distinct raw caller/callee pairs; the former
fallback name filter would discard 158 of these. This measures retained syntax,
not 158 newly correct project targets: builtin/external calls still require
resolution. Synthetic call placeholders have no source location.

Go source-backed definitions now store exact function/method or type/variable
spec spans, preserving CRLF and applying the UTF-8-safe snippet cap. Same-line
neighbors are excluded. Grouped declarations retain every non-blank variable
name. On the pinned `google/uuid` checkout, both backends agree on identities,
kinds, ranges, and snippet hashes for 209 source-backed definitions across 23
files. This is a development parity check, not independent accuracy evidence.

Parentheses around a Go call target preserve extraction, including nested
parentheses and selector targets. The fallback body walker uses an explicit
stack; a 1,500-level regression checks that call extraction does not depend on
Python's recursion limit. Indexed function values remain unresolved.
Generic Go calls remain a known gap: the current grammar can represent
`Convert[int](value)` as a type conversion and `Convert[int]()` as indexing.
Recovering those targets requires binding information to distinguish generic
functions from type conversions and indexed function values.

Native JavaScript, TypeScript, Go, Rust, Java, and C++ parsers consume the original
source bytes. Lossy UTF-8 decoding is reserved for display text, so replacement
characters cannot shift AST byte offsets relative to extraction buffers. Tests
cover invalid bytes inside comments before declarations and calls, both on the
same line and on preceding lines. This preserves extraction offsets; it does
not establish that a compiler accepts the file's encoding.

The reusable backend comparator supports all seven languages: Python,
JavaScript, TypeScript, Go, Rust, Java, and C++. Format 4 records whether variable definitions are included (currently
Go and Rust), alongside the source corpus hashes, Git commit/dirty state, extractor
fingerprint, and parsing findings:

```bash
python evaluate/compare_extraction_backends.py /path/to/go/repo \
  --source-dir . --language go --output /tmp/go-backends.json
```

The pinned `google/uuid` run matches on 209 definitions, 491 raw call pairs,
58 import records, and 23 parsing records. A TypeScript compatibility check on
the pinned Ky source also matches (247 definitions, 596 call pairs, 99 imports,
11 heritage records, 31 parsing records). These compare backend agreement, not
held-out extraction or resolution accuracy.

Go selector calls preserve their receiver expression in both backends. This
prevents name-only resolution from attaching `g.wg.Wait()` to `Group.Wait` merely
because the method name matches. In a per-file ablation on `golang/sync` at
`1f920df1e8fcf601d1aaf0f2ea500e1d2ccce105`, removing receiver metadata reproduces
that false recursive edge in both resolvers; retaining it leaves the call
unresolved. This favors explicit receiver evidence over name-only guesses;
Go receiver/field type inference remains incomplete. The repository comparison
matches across 13 Go files: 126 definitions, 519 receiver-distinguished raw call
records, 72 imports, and 13 parsing records. No repository code was executed.

Go's `is_test` flag identifies code in logical paths ending in `_test.go`,
including helpers in those files. Production declarations are not test code
merely because their names begin with `Test`, `Benchmark`, `Example`, or `Fuzz`.
Staged extraction uses the logical source path consistently in both backends.
This is test-code classification, not validation of Go test entry-point
signatures or discovery of runtime test execution.

Go aliases carry `role=type_alias` and remain TYPE nodes even when their target
is an inline struct. A defined struct (`type Named struct { ... }`) remains a
CLASS node. Alias target expansion, identity unification, and method-set
propagation are not inferred by this extraction metadata alone.

Rust function, trait, struct, and enum snippets now use exact syntax spans in
both backends, preserving CRLF and excluding same-line neighbors. Comparing
Graphician's 23 native Rust source files exposed definition differences in 22
files before this fix and 7 afterward; remaining definition coverage, raw-call,
and import differences are retained in the report rather than treated as a
passing backend comparison. The checkout is dirty and the report records source
hashes and the extraction fingerprint. These are development checks.

Rust type aliases are emitted by both backends with `role=type_alias`, exact
source snippets, and lexical module/function scope. Native nested function
identities also retain their enclosing function. These fixes reduce remaining
definition differences on the native-source development comparison from seven
files to two. Raw-call/import parity and the remaining definition differences
are still open; alias expansion and semantic type equivalence are not implied.

Rust trait-implementation methods use the implementing type as their owner,
not the trait name. Generic owners normalize to the base type for declaration
identity. Regression checks keep calls from `First<T>::save` and
`Second<T>::save` separate. This removes the method-owner differences found in
Graphician's native traversal code; the source comparison now retains definition
differences in one file, alongside the unresolved call/import differences.

Rust constants and statics are source-backed VARIABLE definitions with explicit
`constant`/`static` roles and lexical scopes. Anonymous constants are omitted.
The comparator now includes source-backed Rust variables: all 295 selected
definition records match across the 23 native source files in this development
checkout. Raw-call and import differences remain in 22 files, so the overall
comparison still fails and does not establish whole-graph correctness.

Native Rust import extraction now walks use-tree syntax directly. Grouped and
nested paths, `self`, aliases, and wildcards retain their source dependency
identity; comments are excluded. Imported module targets have no source location.
The native-source development comparison now agrees on all 206 import records
as well as selected definitions and parsing diagnostics. Raw-call differences
remain in 22 files. Import path retention alone does not resolve aliases or
wildcard members to project call targets.

Rust ordinary calls retain project-like names until resolution, including
`get`, `write`, `open`, and underscore-prefixed identifiers. Regression tests
resolve matching local declarations in both extraction backends and resolution
engines. Native body traversal also stops at nested functions and closures;
nested functions own their calls, while deferred closure bodies remain outside
the current call model. These changes do not establish complete macro or closure
call coverage. Synthetic Rust call placeholders have no source location.

Native Rust extraction retains field-expression method calls; both backends
preserve receivers such as `self`, `service`, and `self.inner`. Local
`self.save()` resolution is checked in both resolution engines. Complex receiver
text is retained as evidence, not treated as proof of the field's type. This
reduces raw-call differences in the native-source comparison from 22 files to
17; generic-call and other remaining differences still prevent overall parity.

Rust calls with explicit type arguments (`convert::<u32>()`,
`service.save::<u32>()`, `Api::new::<u32>()`) and parenthesized targets retain
their base target names and receiver metadata in both backends. This is
syntax-level generic-call retention, not monomorphization or proof of a resolved
generic target. The native-source comparison still reports raw-call differences.

Rust qualified calls preserve full receiver paths (`crate::api`, `std::mem`)
rather than only their first component. Native macro token scanning retains
candidate names consistently with fallback scanning. Such token-derived edges
remain candidates; macros may interpret tokens without executing them. The
current development comparison matches all selected records across the 23
native Rust files: 295 definitions, 3,370 raw call records, 205 imports, and 23
parsing records. Source hashes identify this dirty checkout; this is backend
agreement, not an independent accuracy benchmark or complete macro expansion.

A second Rust development corpus, `rust-lang/log` at
`75fcb86da1cce3b9476c58c911482ec43ec235f4`, exposed native trait methods with
default bodies being classified as free functions. They now retain METHOD kind;
nested functions inside those methods remain FUNCTION nodes with separate call
ownership. The nine-file comparison agrees on calls, imports, and parsing
metadata but still reports macro-definition coverage differences. The inspected
repository's code was not executed.

Rust macro definitions are searchable in both backends with exact snippets and
`role=macro`. Their qualified identities include a `macro` namespace component,
so a macro and ordinary function can share a name. Both resolvers exclude macro
definitions from ordinary call candidates; macro expansion is not performed.
The pinned nine-file `log` source comparison now matches on 445 selected
definitions, 717 raw call records, 106 imports, and nine parsing records.

Required Rust trait signatures and foreign function declarations are retained
without inventing bodies or outgoing calls. They carry `is_declaration=true`;
required trait signatures also carry `is_abstract=true`, while default method
bodies remain implementations. The pinned `log` comparison now includes nine
additional declarations (454 selected definitions total) with matching metadata
across both backends. This does not infer dynamic trait dispatch targets.

Native Java class/interface and method/constructor snippets use exact syntax
spans, preserving CRLF and excluding neighboring declarations on the same line.
A development comparison of Gson's reflection sources at
`a961b0fe088f8558d00cc1b56e506a3656907a91` exposed this discrepancy. The two-file
comparison still reports constructor and raw-call differences; it is not an
overall passing Java parity check. The repository's code was not executed.

Explicit Java constructors are retained by both backends as METHOD nodes with
`role=constructor`, exact snippets, and calls owned by the constructor. The Gson
reflection comparison now agrees on all 17 selected definition records, ten
imports, and parsing diagnostics; raw-call differences remain. Java overloads
still share name-based identities, so agreement does not establish complete
constructor/overload coverage or overload-aware resolution.

Native Java method calls retain receiver expressions and project-like target
names, including `get` and `_helper`. In both resolution engines, local `this`
method calls resolve while unsupported receiver identities stay unresolved
rather than acquiring a target solely by name. Java call placeholders have no
source location. The pinned two-file Gson reflection comparison now matches on
17 selected definitions, 76 raw call records, ten imports, and two parsing
records. Its shared overload and type-inference limitations remain.

Java enclosing-method traversal excludes lambda bodies and methods declared in
local or anonymous classes. These deferred bodies no longer contribute false
calls to their enclosing method. Anonymous-object instance initializers remain
visible during creation. Regression fixtures cover these boundaries in both
backends; full lambda dispatch and anonymous-class method indexing remain
outside this fix. The Gson reflection parity check remains passing.

Java superclass, implemented-interface, and parent-interface paths are read from
their actual syntax wrappers, without retaining `extends` or generic arguments
in target names. Parent-interface edges connect the declaring interface to its
parent rather than forming self-edges. On Gson's 87 main-source files, heritage
differences fall from 34 files to two (enum coverage gaps in fallback extraction).
There are also definition differences in six files. This is still a failing
whole-source parity comparison, not proof of Java type resolution.

Java enum and record type declarations are retained in both backends with
explicit `enum`/`record` roles, lexical nesting, exact snippets, and implemented
interface edges. The full pinned Gson main-source comparison now matches across
87 files: 822 selected definitions, 1,690 raw call records, 707 imports, 70
heritage records, and 87 parsing records. This is backend agreement; shared gaps
in overload identity, enum-specific members, generated record members, and
semantic type resolution are not measured by this result.

Java enum member wrappers are traversed by both backends, retaining explicit
constructors, methods, nested types, and member-owned calls after the enum's
constant list. A regression verifies exact snippets and constructor/method call
ownership. On the same pinned Gson source, this recovers four definitions and
12 raw call records; comparison remains matching at 826 selected definitions
and 1,702 raw call records. Constant-specific class bodies and implicit enum
members are not covered by this fix.

Java bodyless methods carry `is_declaration=true`; interface contracts and
explicit abstract methods also carry `is_abstract=true`. Native method
signatures remain declarations without being labeled abstract. Default interface
methods and ordinary bodies remain implementations. Ten backend regression
cases check these distinctions; the full pinned Gson comparison still matches
with declaration flags included in the definition records.

C++ literal `#include` directives are retained throughout the syntax tree,
including conditional branches, as source-less file dependencies. Native
namespace declarations no longer create spurious import edges. Computed include
names remain unresolved; no preprocessor configuration is evaluated. A check of
fmt's four source files at `e7e6e3f71033fbfc71eba1709789328bcb0ceb28` now matches
on 80 syntactic include records (fallback previously saw nine). Definition/call
differences and shared recovery errors remain on this macro-heavy corpus; its
code was not executed, and the check is not a compiler-accurate dependency audit.

C++ declaration traversal retains syntax inside preprocessor conditional and
template-declaration wrappers while preserving namespace scope. Both backends
check calls owned by functions under `#if`/`#elif`/`#else` and a template wrapper.
No branch condition is evaluated and no template is instantiated. On the pinned
fmt sources, fallback output grows from two to 12 selected definitions and from
zero to 20 raw call records. Shared parser recovery and remaining backend
differences keep that comparison from passing overall.

Native C++ class/struct and function snippets use exact syntax spans. Six
backend checks cover same-line neighbors, CRLF preservation, and UTF-8-safe
truncation independently of the full node range. The pinned fmt comparison
continues to disclose remaining definition/call differences and parser recovery;
precise snippet extraction does not establish complete C++ parsing.

C++ ordinary call extraction retains underscore-prefixed names and receiver
expressions for dot/arrow member calls and qualified names such as
`api::nested::work()`. Native member calls no longer disappear, and synthetic
call targets have no source location in either backend. Ten fixtures check
source-owned names and receivers. Type/overload-aware C++ target resolution and
remaining macro-heavy fmt extraction differences are not established by these
syntax-level checks.

C++ class-body traversal retains methods under template/conditional wrappers
and nested types wrapped as field declarations. Fallback method kind follows
the owning class node rather than the wrapper shape. Four extraction/resolution
combinations verify method identities, nested-class scope, and local
`this->save()` resolution. The fmt source comparison still exposes separate
macro-recovery and backend differences.

C++ enclosing-function traversal excludes deferred lambda bodies and local
class/struct method bodies. Lambda capture initializers remain visible, so
`[value = prepare()] { deferred(); }` retains `prepare` without attributing
`deferred` to the enclosing function. Six backend checks cover these boundaries.
Lambda call operators, immediately invoked lambda bodies, and callback dispatch
remain outside the current model.

C++ template-call and parenthesized target wrappers retain base target names and
receiver expressions: `convert<int>()`, `service.save<int>()`, and
`api::nested::convert<int>()` no longer disappear or embed type arguments in the
callee name. Ten additional backend cases cover these forms. The pinned fmt
comparison now retains 22 fallback raw-call records, while overall parser and
backend differences remain. Template instantiation and overload selection are
not inferred by unwrapping this syntax.

C++ function declarator traversal retains qualified definitions and unwraps
pointer/reference return declarators without using their surrounding syntax as
the symbol name. Six backend fixtures check identity, exact source, and owned
calls. On `google/double-conversion` at
`71b329c21e8255643e9c5a23e1013c6eba4f604b`, fallback extraction across 20 files
increases from 174 to 218 selected definitions and from 470 to 686 raw call
records. Differences remain in one file for definitions and calls, and both
backends report recovery errors in four files. No compiler or repository code
was executed; out-of-class semantic method/type linking remains incomplete.

Native C++ traversal retains unnamed namespace contents under the same
file-local `__anon` scope used by fallback extraction, keeping their calls
separate from same-named outer definitions. The pinned 20-file
`double-conversion` comparison now matches on 218 selected definitions, 686 raw
call records, 58 includes, and 20 parsing records. Both backends still report
recovery errors in four files. Namespace-node/containment identity and semantic
linkage are outside the current selected-record comparison.

C++ namespace nodes now use the same file/scoped qualified identity in both
backends, and native nested namespaces attach to their immediate owner. This
changes fallback namespace identities from `module::file::...` to `file::...`;
existing C++ indexes need rebuilding to adopt them. Comparator format 5 includes
C++ source-backed namespace definitions and selected-definition containment.
The pinned `double-conversion` check matches 240 definitions and 240 containment
records in addition to the prior categories; shared parser recovery remains.

The `double-conversion` benchmark config adds four manually source-verified
retrieval questions fixed before the first run. A fresh C++ index of the pinned
checkout has all four labeled symbols available and source hashes matching the
corpus. File MRR is 0.6875, symbol MRR is 0.452381, and the existing lexical file
baseline has MRR 0.172009. These four development labels are not held-out or
agent-success evidence, and no ranking defaults were changed. Whole-file context
is still large (mean estimate 79,867 tokens under the evaluator's byte-based
estimator); this result does not demonstrate efficient bounded-context use.

`evaluate/benchmark_bounded_graph_context.py` measures labeled-symbol presence
in graph metadata returned by `minimal_context`, starting from the top hybrid
search result with two hops and at most 50 nodes. It verifies the commit,
extractor fingerprint, indexed source hashes, and per-record budget accounting,
and stores the returned contexts. On the four C++ development queries, symbol
presence recall is 0.75 at both 1,000 and 4,000 estimated record tokens. These
responses contain no source text, so this is neither answer-sufficiency evidence
nor a source-context efficiency comparison. The larger budget does not recover
the query whose initial search seed points at unrelated code.

`minimal_context` accepts opt-in `include_source=true`, with
`source_char_limit` (default 2,000; maximum 10,000). Stored snippets share the
existing node/edge record budget. Each included snippet reports whether this
response shortened it; source scope is explicitly `stored_snippets`, not a claim
that the complete source span is present. A tight budget preserves fitting node
metadata even when snippet fields must be omitted. The MCP schema exposes these
options and `token_budget`. Unicode/escaping and zero/tight budgets are checked.
A targeted call on the pinned C++ benchmark returns the 847-character
`Bignum::MultiplyByUInt64` snippet in 291 estimated record tokens with a 1,000
token budget; this targeted check is not a retrieval or answer-quality result.

The bounded-context benchmark supports `--include-source` and reports symbol
presence, nonempty snippet presence, and complete stored-snippet recall
separately. Every returned labeled snippet is checked against its indexed text.
On the same four C++ development queries with the default 2,000-character snippet
limit, complete stored-snippet recall is 0.50 at 1,000 estimated record tokens
and 0.75 at 4,000. Metadata-only symbol presence remains 0.75 at both budgets.
These are four-query development observations, not answer-quality results;
completeness is relative to stored snippets, which may themselves be capped.

The bounded-context evaluator accepts `--seed-limit` (1–10). Search seeds split
one total record budget equally, with leftover tokens assigned to earlier seeds;
duplicate records across responses are charged. On the same four C++ labels,
three seeds raise complete stored-snippet recall at 1,000 tokens from 0.50 to
0.75. At 4,000 tokens both one and three seeds score 0.75, but miss different
queries. Config, corpus, definition, and index fingerprints match across this
ablation. This small development result is a tradeoff, not a reason to change
production seed or ranking defaults.

A second bounded-context development corpus adds six source-verified Java
questions in `gson-context-development.toml`, fixed before their first run on
the pinned Gson checkout. A fresh index contains every target symbol and matches
indexed source hashes. File MRR is 0.722222 and symbol MRR is 0.583333. With source
snippets, three seeds improve symbol presence from 0.50 to 0.666667, but reduce
complete stored-snippet recall at 1,000 estimated record tokens from 0.333333 to
0.166667. At 4,000 both seed settings have complete-snippet recall 0.333333.
Fingerprint checks match across the ablation. This counterexample keeps seed
and ranking defaults unchanged; none of these development metrics measure
answer sufficiency, agent success, or held-out generalization.

Source-budgeted `minimal_context` exposes optional `direction` (`out`, `in`, or
`both`) and `edge_kinds` filters in both CLI parameters and MCP. Direction
controls node discovery; edge kinds restrict discovery and returned edges.
An empty edge-kind list returns only the target. Defaults remain bidirectional
with all edge kinds. Six tests cover direction, edge filtering, source inclusion,
and invalid inputs.

The bounded-context evaluator accepts the same filters. At 4,000 estimated
record tokens with one seed, outgoing-calls-only complete stored-snippet recall
is 0.25 on the four C++ development queries versus 0.75 unfiltered;
containment-only scores 0.50. Both filtered policies score 0.333333 on the six
Java queries, matching that corpus's unfiltered completeness. These task-specific
controls are not promoted to universal retrieval defaults.

Bounded context treats encountered `call::name` nodes as unresolved leaves,
retaining their metadata/edges but not using the shared bare name to bridge
unrelated callers. A directly targeted placeholder can still expose potential
callers. Tests distinguish these raw-name links from paths through resolved
definitions. The C++/Java development snippet-recall results remain unchanged.
Bounded-context report format 5 records the context function source hash and
benchmark script hash alongside index, corpus, and definition provenance; these
two source hashes do not fingerprint the entire runtime environment.

The bounded-context unresolved-leaf policy also covers `type::Name` placeholders.
Shared raw base/interface names no longer bridge unrelated declarations;
resolved parent definitions remain traversable, and directly targeting a type
placeholder still permits inspection of its potential users. Inheritance and
interface regression cases cover both behaviors. C++/Java development
stored-snippet recall remains unchanged after this precision fix.
