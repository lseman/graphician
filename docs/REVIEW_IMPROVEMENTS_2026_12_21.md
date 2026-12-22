# Review correctness and bounded context — 2026-12-21

Follow-up: the native Leiden routing bug and redundant worker reconstruction
were subsequently fixed. See [community performance](COMMUNITY_PERFORMANCE_2026_12_21.md).
The measurements below describe the earlier review-correctness phase.

Graphician's change-driven tools now analyze actual Git changes. Previously,
`detect_changes_json` always returned empty changes and low risk, including for a
large dirty worktree. Review context, affected flows, and blast radius inherited
that empty result. They now share one analysis implementation.

## Review behavior

The indexed `repository_root` determines Git and snippet paths. Launching a tool
from another directory does not change the repository being reviewed. Diffs
retain separate hunks, inclusive old/new coordinates, deletions, additions,
metadata-only changes, renames, and Git-quoted UTF-8 paths. Package roots nested
inside a Git repository use paths relative to the indexed package.

| Mode | Comparison | Untracked files |
| --- | --- | --- |
| `worktree` (default) | base commit to working tree, including committed, staged, and unstaged changes | Included |
| `committed` | base commit to HEAD | Excluded |
| `staged` | HEAD to index | Excluded |
| `unstaged` | index to working tree | Excluded |

The default base is `HEAD~1`; pass `HEAD` to review only the current dirty state.
Staged and unstaged modes validate the supplied base but use the comparisons
above. An explicit `diff` supplies a unified patch instead of collecting Git
changes or untracked files.

Analysis states distinguish `clean`, `complete`, `partial`, and `unavailable`.
Per-file saved content hashes select old or new coordinates when the index
matches a diff endpoint. Otherwise candidate symbol mapping is approximate.
Unmapped ranges and unverified snapshots make aggregate risk `unknown`, rather
than presenting missing evidence as low risk. `mapping_snapshots` records which
coordinates were used. Risk scores are heuristics, not a security guarantee.
Deleted symbols can be identified when present in the saved old snapshot;
Graphician does not reconstruct absent historical symbols from a newer index.

Examples:

```sh
python -m graphician --db graphician.db tool detect_changes \
  --params '{"base":"HEAD","mode":"worktree","max_depth":2,"limit":25}'
python -m graphician --db graphician.db tool review_context \
  --params '{"base":"HEAD","max_lines_per_file":40,"token_budget":1800,"limit":10}'
```

## Context behavior

Minimal context admits a non-seed node together with its connecting edge when
edge capacity permits. Resolved dependencies are considered before shared
unresolved placeholders and external stubs. Seed source excerpts leave room for
relationships. Explicit edge limits still take precedence.

Review context selects numbered source windows around changed ranges. The first
snippet obeys the same budget as subsequent snippets. Named depth, count, line,
and token parameters are independent and validated. Review budgets cover
serialized snippet records; traversal budgets cover node records; minimal
context covers node and edge records. Response envelopes and embedded analysis
are outside these budgets. Counts use the existing conservative JSON-byte/4
estimate, not a model-specific tokenizer.

On two source-pinned distributions, the old minimal-context function from HEAD
was compared with the new function using the same graph and 1,800-token budget:

| Target | Old nodes / edges | New nodes / edges |
| --- | --- | --- |
| filelock callback rollback | 38 / 0 | 22 / 23 |
| platformdirs optional directory creation | 38 / 0 | 22 / 23 |

This improves relationship evidence. It is not a latency gain: these small
in-memory calls were approximately 0.14–0.16 ms before and 0.27–0.29 ms after in
the first run. No search ranking changes were required.

## Diagnostics

A stack sample located the slow `bridge_nodes` call inside the native community
detector. The original self-index call produced no result for approximately one
minute before being stopped. Python signal interruption also failed to stop a
profiling attempt while that native call was active.

Community detection now runs in a disposable subprocess. `timeout_ms` defaults
to 5,000 and accepts 1–60,000. Timeout and worker failures return an explicit
error with no claimed complete partition. The child is killed and reaped.
The budget covers community snapshot construction, serialization, and worker
execution; graph loading, bridge scoring, response serialization, and process
cleanup add overhead. It is not a hard real-time limit for the entire request.

Complete partitions are cached by graph generation and Leiden options. Graph
publication replaces the cached graph; structural edits and watched edge
kind/confidence/score changes invalidate community results. Timeout results are
not cached. This adds cold subprocess overhead and worker memory.

Five small-graph repetitions measured these medians:

| Path | Median ms |
| --- | ---: |
| Direct native computation | 0.089 |
| First isolated computation | 21.854 |
| Cached partition | 0.011 |

On the saved self-index (17,270 nodes, 42,938 edges), community budgets of
100/300/500 ms returned explicit timeouts in 101/304/506 ms respectively.
Those are failures with bounded waiting, not fast successful analyses. The
underlying large-graph native performance problem remains unresolved. Parent
peak RSS in that diagnostic run was about 120 MiB; worker memory is excluded.

## Independent evidence checks

Before indexing or querying, labels were authored from the installed source of
filelock 3.32.4 and platformdirs 4.11.4. All Python source hashes are frozen in
`benchmarks/heldout/review_workflows.json`. The harness refuses source mismatches
and edits only temporary copies. These inputs are now development fixtures;
subsequent runs are regression runs, not new blind evaluations.

All eight configured tasks/checks passed: two semantic source-evidence tasks,
one ambiguous-name task, four positive/negative call checks, and one two-file
edit review. The semantic tasks include callback rollback evidence. The latest
regression additionally validates excerpt fidelity and charged record budgets,
and passed all eight checks. Callback checks do not establish recovery of
arbitrary runtime callback destinations. This is deterministic evidence
sufficiency, not autonomous agent task success or whole-graph precision/recall.

The first report retained an inherited `getrusage` RSS high-water value; that
value is unsuitable for memory comparisons. The regression report uses Linux
`VmHWM` and measured about 55 MiB for the evaluator process. Neither measurement
establishes an improvement over a previous product version.

Artifacts:

- `benchmarks/results/review-workflows-2026-12-21.json`: original first-run responses.
- `benchmarks/results/review-workflows-2026-12-21-regression.json`: current checks and implementation digest.
- `benchmarks/results/review-diagnostics-2026-12-21.json`: partition equivalence, cache costs, and deadlines.

Reproduce with the pinned distributions installed:

```sh
python -m benchmarks.review_workflows --output /tmp/review-workflows.json
python -m benchmarks.review_diagnostics \
  --database graphician.db --output /tmp/review-diagnostics.json
```

## Validation

2,475 Python tests passed (`pytest -q --no-cov`). Targeted Ruff and mypy checks
passed on all implementation files changed in this phase; `git diff --check`
passed. Regression coverage includes actual stdio MCP calls, real temporary Git
repositories, independent parameter limits, oversized source, native-worker
termination, partition equivalence, cache mutation protection, option/edge
invalidation, and database publication.

A separate fresh self-index built successfully with 17,492 nodes and 44,339
edges. Its review mapped 228 changed symbols and reported no extraction rebuild
warning. Aggregate analysis remained partial because some changed artifacts and
ranges have no indexed code symbols; that uncertainty is retained explicitly.
The shared `graphician.db` was not replaced.

Changes remain uncommitted alongside the pre-existing optimization and MCP work.
