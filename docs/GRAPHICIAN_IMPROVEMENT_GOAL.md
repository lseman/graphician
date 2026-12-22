# Goal: trustworthy reviews and useful bounded context

Status: completed on 2026-12-21. Authorized by the user on 2026-12-21.

Graphician should identify actual repository changes, return evidence-backed
review context within the requested limits, and complete diagnostics within a
bounded computation budget. Complete the milestones below in order; preserve
the existing uncommitted optimization and MCP work.

## 1. Correct change detection

- [x] Replace the empty `detect_changes_json` placeholder with real Git diff
  analysis using the repository root recorded in the index.
- [x] Define and document whether each mode includes committed, staged,
  unstaged, and untracked changes.
- [x] Distinguish a clean diff from invalid refs, missing Git context, stale
  mappings, and unavailable analysis; never present unavailable analysis as low risk.
- [x] Fix `_parse_diff` to flush every hunk and preserve old/new coordinates,
  including deletions, additions, renames, and quoted paths.
- [x] Make review context, risk, and affected-flow operations consume the same
  analysis through CLI and MCP.

Acceptance: temporary Git repositories exercise multiple hunks, deleted symbols,
dirty worktrees, invalid refs, and execution outside the indexed repository.
Assert expected changed symbols and callers, not merely response shape.

## 2. Useful context within explicit limits

- [x] Reserve budget for connecting edges so node records cannot consume the
  entire context budget before relationships are emitted.
- [x] Prioritize resolved code dependencies over generic unresolved placeholders;
  retain explicit ways to inspect unresolved calls and external stubs.
- [x] Read depth, result count, snippet limits, and token budget independently
  from their named parameters; validate inputs consistently.
- [x] Enforce the documented budget even when the first snippet is oversized,
  and select snippets around changed ranges.
- [x] Report truncation and budget scope accurately.

Acceptance: integration tests vary each parameter independently; small-budget
contexts retain target-to-neighbor relationships when they fit, and oversized
snippets respect the declared budget. Check CLI/MCP behavior parity.

## 3. Bounded diagnostics

- [x] Profile `bridge_nodes` and community detection before choosing an optimization.
- [x] Cache reusable community results by graph generation and algorithm options,
  invalidating them after publication.
- [x] Support a computation deadline or cancellation with explicit incomplete
  results; a result limit alone is not a computation bound.

Acceptance: record baseline and improved latency/RSS on the same source snapshot,
verify cached/fresh result equivalence, and test invalidation and deadline behavior.
The initial review stopped a `bridge_nodes(limit=8)` call after roughly one minute
without output; the bottleneck has not yet been established.

## 4. Broader independent evaluation

- [x] Add new blind projects and source-pinned labels before querying them.
- [x] Cover semantic questions, ambiguous names, callbacks, and multi-file edits.
- [x] Measure whether context supports a correct answer, alongside retrieval,
  relationship accuracy, latency, memory, and response size.
- [x] Preserve failures and unavailable checks rather than counting them as passes.

Acceptance: publish reproducible inputs, commands, expected evidence, complete
results, and limitations. Treat previously queried fixtures as regression cases.

## Completion

All milestones have evidence attached, relevant regression tests and repository
checks pass, and measured gains do not conceal correctness regressions. Mark
items complete only after implementation and verification. Do not commit or push
unrelated working-tree changes.

## Initial evidence

- `detect_changes(base=HEAD~1)` returned empty changes and low risk against a
  substantial diff; the response implementation is explicitly a placeholder.
- A two-hunk parser reproduction returned one range at line 100 containing both edits.
- An 1,800-token `minimal_context` request returned nodes and zero edges.
- The three existing tests in `tests/test_change_analysis_contracts.py` passed,
  demonstrating that those checks do not cover the reproduced failures.
- The index reported `requires_rebuild: true`; observations from graph queries
  must be revalidated against a refreshed index during implementation.

## Results

Implementation and evidence: [review improvements report](REVIEW_IMPROVEMENTS_2026_12_21.md).

- All 2,475 tests passed; targeted Ruff, mypy, and whitespace checks passed.
- Eight independently source-authored evidence checks passed on two newly pinned
  Python distributions. Those projects are now regression fixtures.
- The two 1,800-token context comparisons changed from 38 nodes / zero edges
  to 22 nodes / 23 edges.
- Native community computation now has an enforced subprocess deadline and
  generation/options cache. Large-graph native performance remains unresolved;
  timeouts are explicit failures, not successful speed measurements. This was
  subsequently fixed for Leiden; see the follow-up below.
- Existing uncommitted work was preserved. Nothing was committed or pushed.

## Performance follow-up

[Native Leiden and worker transfer](COMMUNITY_PERFORMANCE_2026_12_21.md) now fix
the algorithm-routing bug and avoid redundant Python graph reconstruction.
Complete large-index partitions match across direct and worker paths; the
original slow native entry point was executing Infomap rather than Leiden.

A further [one-shot tool-search improvement](TOOL_SEARCH_PERFORMANCE_2026_12_21.md)
uses the existing query projection for generic tool calls, with complete response
parity and persistent MCP graph reuse preserved.

## Indexing and matched MCP follow-up

Implemented pass-local import visibility reuse, receiver candidate narrowing,
call-only native planner transfer, bulk graph restoration, and guarded
transactional file-extent updates. Repeated before/after graph digests match.
The final Python suite passes **2,502 tests**; targeted Ruff and mypy checks pass.

The [indexing and persistent MCP report](INDEXING_MCP_COMPARISON_2026_12_21.md)
records modest ordinary indexing gains and a larger metadata-only update gain.
Both tools pass all 60 source-and-caller workflows. CodeGraph retains a lead in
clean indexing, ordinary updates, persistent MCP latency, and server memory on
this corpus. Cold graph loading and context/impact costs remain the next targets.
No files were committed or pushed.

## Code organization follow-up

[Response and MCP cleanup](CODE_CLEANUP_2026_12_21.md) removes the duplicated MCP
operation engine and transport cache, splits context/formatting/cache/prompts
into focused modules, and deletes unused helper state. All MCP calls now use the
shared response dispatcher. Previously fallback-only operations use its canonical
structured format; the report describes the compatibility impact.

Validation: 2,501 Python tests, targeted Ruff, mypy on all eight changed production
modules, exact prompt-text checks, and MCP/search correctness replays passed.

## Modern-only runtime

The [modern-only change report](MODERN_ONLY_2026_12_21.md) supersedes the retained
compatibility paths from the first cleanup. Required Rust engines replace the
old Python/Numba alternatives; polling, unified MCP calls, duplicate SQLite
persistence, and retired schema migrations are removed. Named tools and current
parameter/result contracts are required. Ambiguous type guesses remain unresolved.

Validation: 1,903 Python tests, 41 Rust tests, full-source mypy and Ruff checks,
and a fresh corpus build with modern named-tool evidence checks. Historical
comparison data remains archived; runtime code offers no retired backend switch.

## Snapshot-backed MCP retrieval — 2026-12-22

The [MCP neighborhood performance report](MCP_NEIGHBORHOOD_PERFORMANCE_2026_12_22.md)
replaces full graph materialization for local retrieval with request-scoped
SQLite neighborhood reads. The measured first search/source/impact workflow
falls from 495.6 ms to 23.2 ms, twelve workflows from 671.4 ms to 176.9 ms total
request time, and server RSS from 165.0 MiB to 39.1 MiB. All 189 complete
before/after response comparisons pass; all three variants pass 60/60 evidence
workflows. Qualified/bare first minimal-context requests take about 17–20 ms.

Two warm workflows regress slightly and CodeGraph remains faster on warm
requests. Descriptive source retrieval and graph-wide analyses remain larger
costs. Ordinary edit updates are unchanged by this pass. Validation: 1,975 Python
tests, Ruff, full-source mypy, and whitespace checks pass.
