# Response and MCP cleanup — 2026-12-21

> Superseded by [the modern-only runtime changes](MODERN_ONLY_2026_12_21.md).
> Compatibility routes described as retained in this first-pass report have now
> been removed. Use the newer report for supported interfaces.


This pass removes duplicate execution paths and separates the largest transport
and response modules. Existing indexing, native performance, and other working
tree changes were preserved.

## Removed

- The MCP fallback operation engine and its duplicated traversal, analysis,
  context, review, report, and token-estimation implementations. Every operation
  now reaches the shared structured response dispatcher.
- The unused `_handle_legacy_operation` method. The active `graphician` request
  envelope remains supported by `_handle_tool_call` and has protocol tests.
- `interfaces/transport/cache.py`, including `_DbFingerprint` and `_CachedGraph`.
  Its independent cache is replaced by the bounded database/WAL-aware response
  cache, covering canonical paths, replacement, concurrent writes, and eviction.
- Unused per-server graph/store/embedding-index state, the unused `_session`
  factory, unused detail constants and `DetailLevel.limit`, a self-mapping alias,
  and obsolete imports and section comments.

The removed transport cache used a separate lifetime and weaker file stamps;
its no-caller stats and clearing functions and three implementation-specific
checks were removed with it. Actual cache freshness and eviction regression
checks remain and now target the canonical cache module. Integration coverage
checks that different MCP operations share a load and observe later updates.

## Organization

| File | Responsibility |
|---|---|
| `interfaces/transport/mcp.py` | JSON-RPC framing and tool/prompt dispatch |
| `interfaces/transport/prompts.py` | Static workflow descriptions and prompt rendering |
| `interfaces/cli/response/__init__.py` | Response lifecycle and operation dispatch |
| `interfaces/cli/response/cache.py` | Bounded process-lifetime graph cache |
| `interfaces/cli/response/context.py` | Bounded neighborhoods, caller/callee queries, entity data flow |
| `interfaces/cli/response/formatting.py` | Detail levels, pagination, compact summaries |
| `interfaces/cli/response/parameters.py` | Shared parameter readers |

`mcp.py` shrank from 1,212 to 216 lines; the response dispatcher shrank from
1,080 to fewer than 500. Prompt generation and statement slicing import their
actual dependencies directly. The response package continues to expose the
helper references used by the existing tests and frozen benchmark runners;
these are direct imports, without additional wrapper implementations.

## Compatibility

Named MCP tools and the `graphician` operation/params envelope remain accepted.
Hyphenated operation spellings normalize to underscores. Prompt contents are
unchanged: all five templates matched before/after text with both default and
custom arguments.

Operations previously routed through the MCP fallback now use the CLI's
canonical structured responses, including guardrails and hints. This is an
intentional wire-format change for those operations, not a claim of byte parity
with the removed fallback. For example, `callers_of`/`callees_of` use the existing
call-edge and confidence filters; `communities` uses the shared default; `motifs`
uses the shared `built_in` parameter; and dedup previews use a graph clone.
Unadvertised fallback `wiki` and `report` operations now follow the shared output
path requirements. Clients that consumed raw fallback dictionaries should use
the canonical response fields. Existing response-routed operations keep their
implementation and behavior.

Database migrations, supported language extraction, optional native/Python
implementations, and source compatibility helpers with active callers were kept.
Graph dead-code suggestions were treated as candidates: the local index is stale,
and isolated graph nodes alone do not establish that Python code is unreachable.

## Verification

- Final suite and static checks are recorded below.
- Ten prompt renderings matched the pre-cleanup source exactly.
- Persistent MCP replay: 6/6 evidence workflows passed for each tool, with source
  lines and known callers checked. Raw data:
  `benchmarks/results/cleanup-mcp-2026-12-21.json`.
- One-shot search replay: complete response parity for all five query cases
  against the frozen pre-projection runner. Raw data:
  `benchmarks/results/cleanup-tool-search-2026-12-21.json`.
- These small replays are correctness smoke checks, not new speedup claims.
- Nothing was committed or pushed.

Final validation: **2,501 Python tests passed** in 9.80 seconds. Ruff passed for
the response and transport packages and changed tests. Mypy passed for all eight
changed production modules; `git diff --check` passed. The test-count difference
from 2,502 is three obsolete transport-cache checks removed and two additional
protocol integration checks added.

Further cleanup candidates are the CLI argument/command module and the call
resolver. Both contain active behavior and should receive their own bounded
refactors with behavior checks; this pass does not certify the entire repository
as free of dead code.
