# Modern-only runtime — 2026-12-21

The runtime now has one supported implementation for each extraction or analysis
operation. It no longer catches backend failures and retries a retired engine.
Missing native code, incompatible native batch results, and unavailable required
parsers fail explicitly.

## Removed execution paths

- Standalone-extension discovery, optional-native capability flags, missing-symbol
  substitutes, and the empty `native` install extra. The bundled Rust extension
  is required; `GRAPHICIAN_NATIVE_EXTRACTORS=0` no longer selects another backend.
- Seven duplicate Python symbol walkers: Python, Rust, Go, Java, C++, JavaScript,
  and TypeScript. Dedicated native extractors serve those languages. Structural
  grammars and configured custom-language extraction remain supported primary
  implementations, not recovery paths for a failed native extractor.
- Python call/type planner implementations, graph-snapshot compatibility probes,
  Python graph-kernel alternatives, the `WorkingGraph` community engine, and
  Numba community, graph-algorithm, and PageRank modules.
- The Python LSH retry and `LshIndex` class. Dedup candidate generation uses the
  native engine. Single-entry and batch flow tracing use native snapshots too.
- Text-scanning data-flow implementations in Rust and Python. Structured grammar
  analysis is the supported path for Python, Rust, JavaScript/TypeScript (including
  module suffixes), and Java. Unsupported dialects and missing grammars are
  explicit errors, not approximate regex retries. Other languages retain symbol
  extraction; this does not claim structured data-flow support for every language.
- A second SQLite backend and its separate runtime/ABI checks, native bindings,
  encoding helpers, and `rusqlite` dependency. Persistence now uses the one
  transactional driver that already supports memory databases, embeddings, WAL
  readers, and incremental publication. This deliberately retains Python SQLite
  persistence rather than forcing a less capable separate-connection route.
- Destructive old-schema replacement and the embeddings migration. Retired
  layouts are rejected without changing their data. The current embeddings
  primary key is `(node_id, model)`.
- Polling, the CLI `--interval` option, and watcher-error retries through a second
  backend. Required `watchfiles` uses synchronous batched OS events, with polling
  explicitly disabled. Debounce uses milliseconds and each batch publishes once.
- Optional document-parser switching. CommonMark parsing uses declared
  `markdown-it-py`; HTML uses one standard-library parser. The unused alternate
  document implementations and their helper code are removed.

Graph algorithms without a native equivalent retain a single implementation
(for example approximate betweenness). Modern semantic stages, optional
explicitly requested integrations, retrieval channels, and language-resolution
rules are not retired backends. Library API names such as Rust `fallback` remain
in the stub dataset because they describe external libraries.

## Removed interfaces and compatibility adapters

| Retired input/interface | Supported interface |
|---|---|
| MCP `graphician` operation/params envelope | Advertised named tool with `arguments` |
| MCP `operation`, `tool_name`, or hyphenated tool-name shortcuts | `name` exactly as returned by `tools/list` |
| Raw MCP `impact`, `search`, `risk`, `traverse` operation names | `impact_analysis`, `search_graph`, `risk_assessment`, `traverse_graph` |
| Search `target` alias | `search_graph(query=...)` / canonical CLI search query |
| Target-only `context_pack` file lists | `context_pack(query=..., token_budget=...)` with stored source excerpts |
| Old response-operation aliases (`health`, `k_core`, etc.) | Canonical CLI operations or advertised MCP tools |
| `analysis.type_resolution` | `extraction.type_resolution` |
| `compute_impact` | Typed `ImpactQuery` + `find_impact`, or the structured impact handler |
| Dictionary refactoring wrappers | Canonical refactoring list/dataclass results; transport serialization lives in response handlers |
| `token_overlap_search` and old graph-summary keys | Current ranked retrieval and `graph_summary` |
| `agent_baseline` evaluation alias | `search_quality` |
| Old risk `test`/`structural`/`security` aliases | Named entries in `factors`, plus `reasons` |
| String mutations of typed graph edge fields | `EdgeKind` and `Confidence` members |

MCP hints and workflow prompts now refer to advertised tool names. The CLI's
one-shot `graphician tool <canonical-operation>` interface remains a distinct,
supported interface; it is not the retired unified MCP envelope.

Stub resolution no longer selects the first available type when evidence is
ambiguous. Explicit receiver/type evidence, method hints, or a unique candidate
are required. Cross-language stubs require registered dialect metadata.

Create a fresh database when an old layout is rejected, for example:

```sh
graphician --db graphician-current.db build .
```

This avoids deleting an existing index or its learned embeddings automatically.
Reinstall a supported wheel or build with `maturin develop --release` if the
bundled extension is missing or incompatible. `markdown-it-py` and `watchfiles`
are declared runtime dependencies.

## Preserved behavior and corrected coverage

Native extraction now retains Python overload signatures, repeated conditional
bindings, property accessors, and their call ownership. Rust extraction includes
module declarations, enum variants, and static call-scope evidence. These features
are checked through the supported native entry points rather than an old walker.

Existing unrelated working-tree changes were preserved. Dated benchmark results
and frozen benchmark baselines remain historical evidence; they are not runtime
selection options. The old Python/native call benchmark now measures only the
supported native resolver. No files were committed or pushed.

## Validation

- **1,903 Python tests passed**; **41 Rust tests passed**.
- Ruff passed across `src/graphician`, `tests`, and the changed benchmark scripts.
  Mypy passed across all **193 production Python modules**.
- Rust tests use `cargo test --no-default-features --lib` with the build Python's
  library available; release extension builds use the normal extension feature.
  `cargo fmt --check` and whitespace checks passed.
- Dedicated regression checks cover missing native installation, native failures
  without a second extractor/planner, unchanged graphs on planner failure,
  event batching with polling disabled, modern hint names, old-envelope rejection,
  incompatible schemas, and ambiguous stub calls.
- A fresh index of the frozen 602-file Python standard-library corpus built
  successfully: 21,111 nodes and 60,099 edges in the recorded smoke build.
- The modern named-tool replay passed **6/6 source-and-caller workflows** for
  Graphician and CodeGraph. Raw responses are in
  `benchmarks/results/modern-only-mcp-2026-12-21.json`.
- The earlier replay using the retired raw `impact` tool name failed explicitly;
  that evidence is retained separately in
  `benchmarks/results/modern-only-mcp-retired-client-2026-12-21.json`.
  The supported client now calls `impact_analysis`; no failed request is counted
  as a successful latency result.

The Python test count decreased from 2,501 because backend-selection duplicates
and private-unit checks for deleted implementations were removed. Feature cases
were migrated to the native entry points, and failure-contract checks were added.
These changes intentionally remove old interfaces and some heuristic outcomes;
there is no blanket before/after graph-equivalence claim. The corpus replay is a
correctness smoke check, not a new broad quality or performance ranking.
