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
- **Hybrid search** — identifier/trigram retrieval + SQLite FTS5 BM25 with reciprocal rank fusion; source-backed definitions rank ahead of synthetic variables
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

## Architecture analysis

Architecture views analyze source-backed code and structural dependencies by
default, excluding local variables, execution flows, prose, external stubs, and
unresolved placeholders. The overview uses Louvain community detection rather
than grouping symbols by filename. Responses identify the projection and report
both original and analyzed graph sizes.

Use `graphician architecture --include-synthetic` or the architecture tool's
`include_synthetic: true` parameter to analyze the full graph. Filtered graphs
and native analysis snapshots are cached until the source graph changes.

Compiler evidence ingestion indexes existing edges once, preserves provider
proofs in `compiler_evidence`, and refreshes cached analyses when confidence is
upgraded. Reapplying unchanged evidence does not add duplicate edges or proofs.

## Incremental updates

Code updates re-extract changed files and their transitive reverse dependencies,
so replacing a callee preserves relationships from unchanged callers. CLI builds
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

# Lint
ruff check

# Type check
mypy graphician
```

## License

MIT
