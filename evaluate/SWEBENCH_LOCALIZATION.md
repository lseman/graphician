This pilot measures file localization for all six `psf/requests` rows in the
public SWE-bench Lite test split. It uses the original problem statement as the
query, checks out each base commit, and derives existing-file labels from the
gold patch headers. Patches and hints never enter the search query or index.
It does not apply patches, execute target repository code, or measure repairs.

Provide a JSON snapshot containing a `rows` array of dataset records:

```sh
.venv/bin/python evaluate/benchmark_swebench_localization.py \
  /tmp/swebench-lite-rows.json /tmp/graphician-issue-pilot \
  evaluate/results/swebench-lite-requests-localization.json
```

Use a dedicated disposable workspace. The runner freezes the task manifest
before retrieval, records the dataset snapshot SHA-256, verifies base commits,
extractor fingerprints and indexed source hashes, and compares hybrid retrieval
with the existing literal-match baseline over the same indexed Python corpus.
Tests and vendored Python files remain in that corpus. Results include ranked
files and per-task provenance; partial reports are explicitly marked incomplete.

The six tasks belong to one repository and are public development evidence.
They cannot establish generalization, training-data independence, agent success,
or state-of-the-art performance. File relevance here means the file changed by
the reference patch, rather than every file useful for understanding the issue.

Dataset: https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite

Benchmark description: https://www.swebench.com/lite.html

## BM25 and context-budget follow-up (2026-11-10)

Retrieval evaluation now reports an independent file-level BM25 baseline in
addition to hybrid search and literal matching. It indexes relative paths plus
complete source from the same corpus as the other methods. Tokenization splits
Unicode words, snake_case, camelCase, and acronym boundaries, with casefolding,
no stemming or stopwords, and binary query term frequency. Parameters are fixed
at `k1=1.2`, `b=0.75`; positive IDF is
`log(1 + (N - df + 0.5) / (df + 0.5))`. These parameter defaults match the
[Lucene BM25 documentation](https://lucene.apache.org/core/10_5_2/core/org/apache/lucene/search/similarities/BM25Similarity.html),
but this Python reference baseline does not claim Lucene analyzer/index parity.
Reports include baseline parameters, build time, retrieval time, ranking metrics,
and the existing corpus/extraction provenance.

All three methods additionally report recall after packing a ranked prefix of
whole source files into estimated 2K, 8K, and 16K-token contexts. Packing stops
at the first file that does not fit: it never skips, truncates, or uses labels
to select files. Costs include JSON path/source records and list separators,
using the existing UTF-8 bytes / 4 estimator, not a model tokenizer. An oversized
first file therefore gives zero recall even if it is relevant. This measures
whole-file retrieval, not the quality of Graphician's bounded context tools.

Fresh indexes at the commits already frozen in the four checked-in development
configs produced the following results. No queries, labels, or search ranking
rules were changed for this comparison. Each report verified source hashes and
indexed commits; all 34 queries were labeled, with none skipped.

| Repository | Queries | Graph MRR | Literal MRR | BM25 MRR | Graph recall @ estimated 8K | BM25 recall @ estimated 8K |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Requests | 12 | 0.958333 | 0.659722 | 0.861111 | 0.166667 | 0.083333 |
| Click | 8 | 0.937500 | 0.472917 | 0.729167 | 0.125000 | 0.000000 |
| Express | 8 | 0.916667 | 0.791667 | 0.791667 | 0.875000 | 0.625000 |
| Ky | 6 | 1.000000 | 0.125926 | 0.750000 | 1.000000 | 0.833333 |

The complete existing Flask SWE-bench Lite selection was also run, using original
issue text and a fresh index at each base commit. All three tasks were labeled;
all corpus hashes and indexed commits matched. The snapshot's SHA-256 was
`80fdcc94abe734f38c3d19a78e8f730de3e1d6f7a7731347492c456fa68d7262`.

| Instance | Graph reciprocal rank | Literal reciprocal rank | BM25 reciprocal rank | Graph recall @ estimated 8K | BM25 recall @ estimated 8K |
| --- | ---: | ---: | ---: | ---: | ---: |
| pallets__flask-4045 | 1.000000 | 0.142857 | 0.250000 | 1.000000 | 0.000000 |
| pallets__flask-4992 | 1.000000 | 0.111111 | 1.000000 | 1.000000 | 1.000000 |
| pallets__flask-5063 | 1.000000 | 0.200000 | 0.500000 | 0.000000 | 0.000000 |

Flask MRR was 1.000000 for Graphician, 0.151323 for literal matching, and
0.583333 for BM25. These are three public development cases, not held-out SOTA
evidence. In particular, the first-ranked relevant file for instance 5063 does
not fit the estimated 8K whole-file budget. The next retrieval experiment should
measure bounded source excerpts against independently labeled relevant spans;
file recall alone must not count an arbitrary excerpt as useful context.

To reproduce a development comparison, clone the repository named by its
`evaluate/configs/<name>.toml`, check out its exact configured commit, then run:

```sh
uv run --no-sync graphician --db /path/to/requests/graphician.db build /path/to/requests --force
uv run --no-sync graphician eval --repos requests --benchmarks retrieval_quality \
  --repo-path /path/to/requests --output-dir evaluate/results/bm25-reference
```

Repeat with `click`, `express`, and `ky`. The Flask pilot uses the existing
dataset snapshot format described above:

```sh
uv run --no-sync python evaluate/benchmark_swebench_localization.py \
  /path/to/swebench-lite-rows.json /tmp/graphician-bm25-flask-issues \
  evaluate/results/bm25-reference/swebench-lite-flask.json --repo pallets/flask
```

Detailed reports and checkout databases are ignored local artifacts. The tables
above preserve the measured summary without depending on those files surviving.

## Source-excerpt development comparison (2026-11-10)

Query-based `context_pack` now reaches the source-pack builder through both the
JSON tool and MCP routes. The previous JSON/MCP tool route accepted a `query` in
its schema but passed it to a target-only handler, returning an empty file list.
The existing target-based interface is preserved. The source builder now passes
the store to hybrid search, admits all search seeds before bounded neighborhood
expansion, uses only non-ambiguous call/test edges as relationship evidence,
scores descriptive query terms, and recalculates diversity during selection.

Selection prefers complete fitting definitions, otherwise choosing whole-line
query windows. It continues after an item does not fit, avoids overlapping
returned ranges, reports actual excerpt line offsets and truncation, and drops
known character-cap fragments rather than reporting them as complete lines.
Each returned record, including metadata and its own token count, is charged at
ASCII JSON bytes / 4 rounded up. The response envelope remains outside the budget.

Two frozen manifests, `requests-source-context-development.json` and
`click-source-context-development.json` in `evaluate/configs/`, locate the
previously source-verified `relevant_symbols` with Python's stdlib AST, without
using Graphician's extraction or retrieved spans. Labels cover complete
definition spans and include source hashes. The new benchmark verifies the
commit, extractor, indexed hashes, label hashes, and actual returned source lines.
It permits only the extractor's known first-line indentation omission. Incorrect
offsets, partial lines, and source-free placeholders receive no line credit.
Over-budget packs receive zero budget-valid recall.

The original analysis builder from `e13f00b` was compared with the updated builder
on the same fresh Requests and Click indexes and frozen queries. This measures
the analysis builder, rather than comparing against the formerly empty tool
route. Store-backed search is included in the updated implementation. All twenty
queries were scored at each budget; none were selected or dropped based on results.

| Repository | Estimated record budget | Previous relevant-line recall | Updated relevant-line recall | Previous complete-span recall | Updated complete-span recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Requests | 1K | 0.416667 | 0.557602 | 0.416667 | 0.500000 |
| Requests | 2K | 0.416667 | 0.582377 | 0.416667 | 0.500000 |
| Requests | 8K | 0.416667 | 0.903153 | 0.416667 | 0.833333 |
| Click | 1K | 0.500000 | 0.544886 | 0.500000 | 0.500000 |
| Click | 2K | 0.625000 | 1.000000 | 0.625000 | 1.000000 |
| Click | 8K | 0.625000 | 1.000000 | 0.625000 | 1.000000 |

These are means of per-query coverage of independently labeled lines, not file
presence scores. The updated builder had no budget violations or invalid source
records across the sixty query/budget cases. The original builder exceeded the
measured 8K record budget on one query in each repository; its declared budget
counted source content only. These remain small public development sets. An
initial half-budget reservation policy regressed Click at 1K and was removed;
the final policy prefers complete definitions when they fit. This policy was
developed on these results, so they are not held-out generalization evidence.

Reproduce the updated comparison on the pinned checkouts used above:

```sh
uv run --no-sync python evaluate/benchmark_source_context.py /path/to/requests \
  evaluate/configs/requests-source-context-development.json \
  --budgets 1000 2000 8000 --output evaluate/results/source-context-development/requests-after.json
```

Repeat for Click using its manifest. The Python `benchmark` function accepts an
optional `builder` for comparisons with the historical analysis implementation.
Reports record the implementation and excerpt-selector hashes; detailed reports
under `evaluate/results/` remain ignored local artifacts. Coverage measures do
not establish answer sufficiency, agent success, or SOTA performance.

## Earlier Requests and Pylint development evidence

The initial run on 2026-11-10 completed all six tasks. File mean reciprocal rank
was 0.4944445 for hybrid retrieval and 0.2685185 for literal matching. Hybrid
ranks in instance-ID order were 1, 1, 15, 5, 5, and 2; literal ranks were 2, 4,
4, 4, 9, and 4. These results establish a development baseline, including a
clear regression against literal search on issue `psf__requests-2317`.

The corpus is restricted to indexed `.py` files. An earlier draft included
non-Python hashed assets; the numbers above come from the corrected run.

An offline path-prioritization ablation is available separately:

```sh
.venv/bin/python evaluate/experiment_explicit_file_paths.py \
  evaluate/results/swebench-lite-requests-localization.json \
  /tmp/graphician-issue-pilot evaluate/results/explicit-path-ablation.json
```

It prepends exact indexed relative paths containing a slash when they appear
in the query, preserving mention order, without consulting patch labels.
On these six cases it changes only `psf__requests-2317`, from rank 15 to 1,
raising MRR to 0.650. This is a file-ranking experiment, not a symbol-search
implementation. It needs broader evaluation, including queries mentioning
multiple or incidental files, before adoption in production search.

The runner also supports fixed whole-repository selections with
`--repo pylint-dev/pylint` (six cases) and `--repo pallets/flask` (three cases).
Use a separate workspace and report for each repository. Selection occurs before
retrieval and includes every matching dataset row, with no outcome-based filtering.

The path experiment accepts `--absolute-suffix` to test recognizing repository
paths inside absolute stack-trace paths. This is a separate policy: stack traces
often name callers and entry points before the repair target, so broader path
recognition can reduce relevance even when every matched path exists.

On all six Pylint cases, the current search achieved file MRR 0.5659722;
the literal-count baseline scored 0.0 within its top twenty. The strict relative
path rule matched no indexed paths and left every rank unchanged. Allowing
absolute suffixes reduced MRR to 0.4326389: `pylint-dev__pylint-6506` fell
from rank 1 to 3 and `pylint-dev__pylint-7228` from 1 to 5, while
`pylint-dev__pylint-7993` improved from 3 to 1. Earlier frames in the two
regressing stack traces named entry points before the gold patch file.
Neither policy has been adopted in production. These results reject blanket
promotion of stack-trace paths; they do not rule out using frame structure,
query intent, or explicit user-supplied file constraints.

Issue-title retrieval can be reproduced with:

```sh
.venv/bin/python evaluate/experiment_issue_title.py \
  evaluate/results/swebench-lite-pylint-localization.json \
  /tmp/graphician-swebench-pylint-pilot evaluate/results/pylint-title-ablation.json
```

This experiment compares the original full issue, its first nonempty line, and
equal reciprocal-rank fusion of the two top-20 file lists (`k=60`). It verifies
that full-issue retrieval reproduces every baseline file ranking before reporting
comparisons. It neither edits queries using labels nor changes production search.

| Repository | Full issue MRR | Title MRR | Fused MRR |
| --- | ---: | ---: | ---: |
| Requests (6 cases) | 0.494444 | 0.400000 | 0.450000 |
| Pylint (6 cases) | 0.565972 | 0.422559 | 0.677083 |

The 24,770-character `pylint-dev__pylint-7080` issue misses its target within
the full-query top twenty; title-only search places it ninth and fusion places
it sixteenth. Its target file and function definitions are present in the index.
However, fusion also drops `pylint-dev__pylint-7114` out of the top twenty and
hurts Requests overall. Blanket title replacement and blanket fusion therefore
remain rejected as production defaults on this development evidence.

After the stub-language identity, boundary eligibility, and syntax-based FFI
detection fixes, all twelve task indexes were rebuilt from their original base
commits. Both repositories reproduced every complete top-20 file ranking:
Requests MRR remained 0.494444 and Pylint remained 0.565972. Frozen manifests,
task commits, labels, and source corpus hashes matched the earlier runs. This
checks localization stability for these public development cases; it does not
measure graph accuracy or establish broader retrieval generalization.

The guarded report comparison can be reproduced with:

```sh
.venv/bin/python evaluate/compare_issue_localization.py \
  evaluate/results/swebench-lite-requests-localization.json \
  evaluate/results/swebench-lite-requests-after-stub-fixes.json \
  evaluate/results/requests-stub-fix-comparison.json
```

A separate entity-flow diagnostic inventory was run after the Python analyzer
integration fixes, on one pinned base per repository: Requests issue 1963
(`110048f9837f8441ea536804115e80b69f400277`) and Pylint issue 5859
(`182cc539b8154c0710fcea7e522267e42eba8899`). These are not twelve-case
retrieval reruns or measurements of slicing accuracy.

| Snapshot | Python owners | Owners with diagnostics | Flow edges with evidence | Owners reporting construct limits |
| --- | ---: | ---: | ---: | ---: |
| Requests | 612 | 612 | 3,118 / 3,118 | 148 |
| Pylint | 5,105 | 5,105 | 15,044 / 15,044 | 1,304 |

Counts include indexed tests and vendor code. Across these two snapshots,
830 owners report the loop fixed-point limitation and 380 report exception
control flow; categories overlap. Two Pylint snippets report parser recovery,
which is not a compiler verdict. Availability of diagnostics/evidence does not
establish that dependencies are correct or complete.

`evaluate/audit_entity_flow.py` verifies index commits, the current extraction
fingerprint, stored file hashes, and each analyzed owner-snippet hash before
reporting this inventory:

```sh
.venv/bin/python evaluate/audit_entity_flow.py /tmp/pinned-repository \
  evaluate/results/entity-flow-inventory.json
```

A later Requests rebuild with simple-loop entity propagation used the same
commit and indexed corpus hash. Owners reporting `loop_fixed_point` decreased
from 91 to 46, and flow edges increased from 3,118 to 3,121, all with evidence.
This records the change in modeled coverage, not an accuracy improvement.
The loop implementation excludes nested loops and early exits; semantic fixtures
check cross-iteration branch paths, returning bodies, and separation of loop
`else` assignments. General control-flow and definition-versioned slicing remain
outside this analyzer.

All twelve public issue cases were subsequently rebuilt again with the repaired
Python flow analyzer, evidence, diagnostics, and simple-loop propagation. The
guarded comparisons reproduced every top-20 file list: Requests MRR remained
0.494444 and Pylint 0.565972. This checks retrieval stability after the graph
changes, rather than showing an improvement in localization or repair success.

The next semantic target is frozen in
`evaluate/configs/python-statement-slicing-development.json`: seven manually
authored development cases with source hashes, expected returned-value input
parameters, and required/excluded statement-start lines. These labels are fixed
before a statement-slicing implementation. They are not held-out evidence.

```sh
.venv/bin/python evaluate/benchmark_statement_fixture_inputs.py \
  evaluate/configs/python-statement-slicing-development.json \
  evaluate/results/python-statement-fixture-entity-baseline.json
```

The current entity analyzer matches six input sets and overapproximates the
overwritten-definition case: it retains `first` after `value = second` replaces
that value. Statement-line metrics are deliberately unscored because this
analyzer has no definition versions. The fixture source is parsed, not executed.

An independent experimental implementation now lives in
`src/graphician/analysis/python_statement_slice.py`. It keeps separate syntactic
definition sites, kills overwritten local definitions, joins branch states, and
iterates structured loop back edges to a reaching-definition fixed point.
Breaks bypass loop `else`; continues feed the back edge; returning paths do not
join later statements. Explicit node/work budgets raise an error on exhaustion.

```sh
.venv/bin/python evaluate/benchmark_statement_slices.py \
  evaluate/configs/python-statement-slicing-development.json \
  evaluate/results/python-statement-slice-development.json
```

All seven frozen development cases satisfy their labeled parameter and line
constraints, including exclusion of the overwritten assignment. The nested
function case remains marked partial because deferred function calls are not
modeled; it is retained in the report. Exception constructs, heap/call effects,
and other unsupported syntax are not claimed to be solved. Results use
snippet-relative lines. The experimental CLI/MCP `statement_slice` tool analyzes
complete stored function snapshots on demand without changing the indexed entity
graph. It rejects unsupported constructs by default, permits explicitly requested
partial results, rejects capped or incomplete snippets, and bounds analysis work
and returned records separately. These fixtures are not repository accuracy
evidence.

`audit_statement_slice_coverage.py` inventories analyzer support on full-source
function snippets without executing repository code. The Requests development
inventory at commit `110048f9837f8441ea536804115e80b69f400277` covers 616 functions
in tracked Python files, including tests, vendored code, and nested functions:
197 are classified `supported_subset`, 419 `partial`, with no parse failures or
analysis budget exhaustion. The report records corpus, analyzer, and script hashes
and tracked worktree status. These classifications are not correctness labels,
and this inventory does not test the CLI's stored-snippet completeness gates.
Mixed local/field assignment targets and field loop targets are explicitly marked
unsupported rather than silently treated as lexical assignments.

The subsequent `requests-statement-support-after-imports.json` inventory uses the
same corpus and adds local import binding definitions. Nine functions lose the
`ImportFrom` unsupported tag, but retain other limitations, leaving the aggregate
197/419 classification unchanged. The vendored chardet `detect` return slice now
includes its `universaldetector` import binding; expression and exception effects
remain explicitly partial. Alias, dotted-name, conditional, and global-binding
cases have regression coverage. This change models bindings, not import execution.

Lexical deletion now kills reaching definitions in explicitly requested partial
slices. `Delete` remains an unsupported tag because unbound-name exceptions and
heap deletion are not modeled. Regression cases cover conditional deletion,
reassignment, unpacking, and mixed local/field targets. The pinned Requests
comparison in `requests-statement-delete-comparison.json` retains the same overall
support counts; it records changed function diagnostics and slices without
treating support classifications as correctness labels.

`requests-parameter-forward-smoke.json` verifies a forward parameter criterion on
the same pinned chardet `detect` source. The `aBuf` parameter reaches the
`u.feed(aBuf)` expression-use site. Expression and exception effects remain
explicitly partial; the analyzer does not infer mutation of `u` or propagation
into its returned result. This is a single source-level development smoke check,
not repository accuracy or complete taint propagation evidence.

`requests-predicate-forward-smoke.json` extends that source-level check after
adding `condition_use` sites: `aBuf` reaches both the validation predicate and
`u.feed(aBuf)`. Predicates consume values but do not imply control-dependency
edges to guarded statements. Regression cases separately verify loop-carried
predicate reads, `continue` reevaluation, `break` bypass, and multiline source
locations. The pinned example remains explicitly partial.

The second support inventory, `pylint-statement-support-inventory.json`, uses
Pylint commit `182cc539b8154c0710fcea7e522267e42eba8899`. It analyzes 5,279
function snippets: 2,178 `supported_subset`, 3,101 `partial`, and no analyzer
failures or exhausted budgets. Eleven tracked files fail parsing and are listed
separately, so this is not a whole-repository accuracy denominator.

The subsequent analyzer traces `with`/`async with` bodies and left-to-right
context bindings while retaining their unsupported tags. Context-manager
entry/exit effects and exception suppression remain unmodeled. On the same
Pylint corpus, `pylint-statement-with-comparison.json` records 21 changed return
slices and 14 changed parameter sets; overall support counts remain unchanged.
For example, `load_command_line_configuration` now includes its parsing steps
and return inside `_patch_optparse()`. Output changes are not correctness labels.
Regression tests independently cover overwritten values, manager bindings,
return termination, async unpacking, and forward expression consumers.

`check_statement_slice_paths.py` adds an independent lexical-origin interpreter
for generated programs with assignments, nondeterministic predicates, one
`for` loop, `else`, `break`, `continue`, and early returns. It enumerates loop
lengths zero through three and checks that the analyzer includes every observed
returned parameter origin. Extra analyzer origins are permitted: the analysis
is path-insensitive and computes a loop fixed point rather than a bounded run.
The reference treats additive expressions as unions of operand origins; it does
not execute source or model numerical cancellation, exceptions, heap effects,
call effects, or control dependencies.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-bounded-path-development.json --cases 1000
```

With seed `20261110`, all 1,000 generated cases retain the bounded reference
origins and are classified `supported_subset`. The reference passes hand checks
for loop exit behavior. A negative control that deliberately removes analyzed
parameter origins is detected, recorded in
`statement-path-checker-negative-control.json`. These are generated development
checks, not held-out, repository accuracy, or unbounded soundness evidence.

The forward extension records statement consumers while enumerating the same
paths and checks a forward slice for each of the four formal parameters. It
includes uses in assignments, returns, and the loop iterable; the generated
predicate is an independent nondeterministic choice with no parameter inputs.
Source hashes match the earlier 1,000-case backward run. Across 5,000 total
slice queries, `statement-forward-bounded-path-development.json` reports no
missing bounded-path backward origins or forward consumer lines. The reference
also hand-checks that consumers stop at overwritten definitions.

`statement-forward-checker-negative-control.json` removes only forward consumer
lines from ten cases, preserving backward results. All ten mutations are
detected by the new check. This demonstrates that the forward assertion can
fail independently of the backward assertion; it does not establish general
Python soundness.

`statement-nested-path-development.json` extends the generator to two nested
loops. With 500 programs, seed `20261110`, and iteration counts zero through two
per loop invocation, all 2,500 slice queries retain the reference's backward
origins and forward consumers. The reference independently enumerates counts
for each invocation; it is a lexical may-flow model, not execution of arbitrary
Python iterators. A hand check verifies that an inner `break` does not terminate
the outer loop.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-nested-path-development.json \
  --cases 500 --nested --loop-bound 2
```

The reference has a per-case work budget (`--max-reference-steps`). Exhausted
cases are explicitly recorded as `budget_exhausted`, with analyzer status
`not_run`, and force a nonzero exit. The three-case budget control in
`statement-reference-budget-control.json` verifies this behavior. Neither
incomplete references nor unexpected partial analyzer results count as passes.

`pylint-assertion-slice-smoke.json` checks a production assertion in the pinned
Pylint `FormatChecker.visit_default` source. Selecting `assert line, node` now
traces the local `line` definition and `node` parameter. Assertions and raises
have explicit may-use sites, including optional messages and explicit causes;
their exception/control semantics remain unsupported and require partial-result
opt-in. This single-source check is not repository accuracy evidence.

`audit_statement_query.py` checks the response adapter on a freshly rebuilt
Requests index, verifying commit, extraction fingerprint, and every indexed file
hash before querying. The 612 stored Python owner snapshots produce 193 strict
accepted queries and 419 queries requiring partial-result opt-in. All snapshots
are accepted with that opt-in. Of 289 queries without analyzed return roots,
284 have no owner-scope explicit return syntax; five contain return syntax but
no analyzed return sites. The query now exposes `criterion_status`,
`syntactic_return_count`, and `analyzed_return_count` to distinguish these cases
from a matched criterion whose returned records were truncated by budget.

The 4,000-token and 1,000-token inventories are recorded in
`requests-statement-query-inventory.json` and
`requests-statement-query-1000-inventory.json`. Every returned node/edge record
fits its declared estimated record budget, and every returned edge has both
endpoints present. Six queries report truncation at 1,000 tokens; none do at
4,000. Metadata is outside this estimate. These are query-contract checks,
including tests/vendor and stored-snapshot limitations, not semantic accuracy
or repair-success evidence.

`requests-statement-query-after-try.json` repeats that fresh-index audit after
adding conservative partial traversal of `try` bodies, handlers, `else`, and
`finally`. All five previously unanalyzed return criteria now have analyzed
roots. The remaining 284 empty criteria have no owner-scope explicit returns.
Strict acceptance remains 193/612: `Try` stays unsupported because handler
matching and implicit exception effects are unresolved. All record budgets and
edge endpoints still satisfy the query contract at 4,000 tokens.

For `RequestsCookieJar.get`, the indexed query now traces both the attempted
lookup and fallback returns, with `self`, `name`, `domain`, `path`, and `default`
as parameter inputs. Independent regression cases cover handler prefix states,
explicit raised-value bindings, exception-target cleanup, `else`/`finally`
assignments, unconditional and conditional return override, and preservation of
returns outside the `try` region. These remain development constraints and
partial may-flow behavior, not a complete exception-control model.

Partial `match` tracing adds subject and pattern-use/binding sites, guard reads,
and case bodies. Independent regression labels cover sequence/star, mapping/rest,
OR, AS, and class bindings; capture-before-guard behavior; unmatched fallthrough;
and termination by an unguarded irrefutable case. Failed-pattern bindings remain
conservative because Python deliberately leaves their persistence unspecified.
Matching protocols, side effects, and exact case feasibility remain unmodeled,
so `Match` retains partial status and requires explicit opt-in.

`graphician-match-dispatch-smoke.json` records a source-only check of the current
worktree's MCP `_execute_operation` dispatcher: its `operation` parameter reaches
47 pattern-use sites within the default analysis budget (580 work steps, 102
analysis nodes). File, snippet, and analyzer hashes identify that snapshot.
This is an integration development check, not repository accuracy evidence.

Fixed literal unpacking now separates component definitions rather than linking
every target to every RHS input. Independent regression labels cover component
selection, simultaneous swaps, repeated targets, nested literals, and chained
whole-value assignments. Unknown shapes and starred RHS expansions retain
conservative grouping. Binding records share the containing assignment's source
span and identify their own `defines` name.

The independent path interpreter adds simultaneous unpacking from an entry-state
snapshot. `statement-unpacking-path-development.json` checks 1,000 generated
programs with unpacking, branches, and two nested loops at bounds zero through
two. All 5,000 backward/forward queries retain the bounded reference origins and
consumers, with no reference-budget exhaustion or unexpected partial results.
Hand checks separately verify swaps and repeated targets. This remains a small
generated development subset rather than general Python soundness evidence.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-unpacking-path-development.json \
  --cases 1000 --nested --unpacking --loop-bound 2
```

Starred targets now project the captured middle components when the RHS literal
shape is fixed. Regression labels separately check head/middle/tail inputs,
empty captures, repeated targets, nested shapes, and forward-binding isolation.
Unknown-length RHS expansions still use conservative grouping.

`statement-starred-unpacking-path-development.json` adds starred captures to the
independent origin interpreter and generator. All 5,000 queries over 1,000
programs with nested loops retain their bounded reference origins/consumers,
without exhausted budgets or unexpected partial results. Hand checks verify
multi-component captures, empty captures, and repeated-target order. This is
generated development evidence, not general Python soundness.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-starred-unpacking-path-development.json \
  --cases 1000 --nested --unpacking --starred --loop-bound 2
```

Whole-expression assignment captures now have ordered binding sites in direct
conditions, iterable expressions, assignment RHSs, and returns. Independent
regression labels verify nested capture order, false-test and zero-iteration
bindings, loop-carried inputs, no-backedge convergence, and visibility to
`finally` consumers. At that stage, embedded short-circuit/operator captures
retained their unsupported flag rather than claiming general expression-effect
analysis.

`pylint-statement-support-after-captures.json` repeats the full-source support
inventory on the same pinned corpus. All 5,279 function source hashes match the
earlier inventory. Three previously flagged functions lose the assignment-
expression diagnostic; one (`func5` in Pylint's assignment-expression test
fixture) becomes `supported_subset`, while two retain other limitations. The
aggregate classifications are 2,179 supported and 3,100 partial, with no analyzer
failures or exhausted budgets; the same eleven parse-error files remain
separately listed. Broader diagnostic changes also reflect traversal of formerly
skipped exception/context-manager bodies. These classifications are not semantic
accuracy labels.

Boolean and conditional expression captures now preserve skip/branch states.
Later Boolean operands evaluate against the preceding execution state, while
post-expression states join possible short-circuit exits. The analyzer does not
propagate numerical truth constants. Independent regression labels cover skipped
bindings, unconditional first-operand captures, ordered capture chains, Boolean
result origins, and one- or two-branch conditional overwrites.

`statement-short-circuit-path-development.json` checks 1,000 programs combining
these capture forms, unpacking, branches, and nested loops. All 5,000 queries
retain the bounded lexical reference origins/consumers, with no exhausted
reference budgets or unexpected partial results. The reference initially
exhausted its budget in 14 cases; exact duplicate environments/exits are now
merged after consumer observations. Its work cap remains unchanged.
`statement-reference-deduplication-check.json` separately compares deduplicated
and unfolded interpretation on 25 programs: outcome sets and consumer maps match
in every case. These are development checks, not general Python soundness.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-short-circuit-path-development.json \
  --cases 1000 --nested --unpacking --starred --captures --loop-bound 2
```

On the pinned Pylint corpus, `pylint-short-circuit-support-comparison.json` records
one changed support diagnostic: `func3` in the assignment-expression test fixture
becomes supported, bringing the aggregate to 2,180 supported / 3,099 partial.
Corpus hashes and parse-error scope are unchanged. These support classifications
remain distinct from semantic accuracy.

Ordered capture evaluation now covers eager binary/unary operators, chained
comparisons, attribute/subscript receivers, slice bounds, and calls. Regression
labels distinguish reads before/after a capture, comparison short-circuit exits,
callee-before-arguments ordering, positional/starred-before-keyword evaluation,
and augmented assignments' old-target load before their RHS. This traces lexical
bindings; operator protocols, heap effects, and callee bodies remain unmodeled.
Captures in unhandled containers/comprehensions still retain partial status.

`statement-eager-capture-path-development.json` adds before/after eager-operand
captures to the independent lexical reference and generator. All 5,000 queries
over 1,000 programs retain bounded reference origins and consumers, without
budget exhaustion or unexpected partial results. Hand checks independently
distinguish overwritten-before-read from read-before-overwrite behavior.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-eager-capture-path-development.json \
  --cases 1000 --nested --unpacking --starred --captures --eager-captures --loop-bound 2
```

`pylint-eager-capture-support-comparison.json` records three changed diagnostics
on the same pinned corpus, all in test fixtures. They lose the assignment-
expression limitation but retain other partial flags, so the aggregate remains
2,180 supported / 3,099 partial. Corpus hashes and parse-error scope are unchanged.
This is support-diagnostic evidence, not semantic accuracy.

Literal tuple/list/set/dict expressions now evaluate capture writes in order,
with dictionary keys before values. Assignment analysis snapshots requested RHS
component reads during that evaluation, then writes all targets. It caches only
components needed for projection. Independent regression labels cover prior
component reads before later captures, unused-component effects, target writes
after complete RHS evaluation, nested/starred projection, dictionary order,
call arguments, extended indexing, and annotated assignments. Comprehension
capture semantics remain unsupported.

`statement-container-capture-path-development.json` adds ordered captures inside
tuple/list unpacking RHSs to the independent interpreter and generator. All
5,000 queries over 1,000 programs combining these forms with nested loops,
Boolean/conditional captures, eager captures, and starred targets retain bounded
reference origins and consumers. No reference budget or analyzer status fails.
Hand checks separately verify the RHS-before-target-write boundary.

```bash
.venv/bin/python evaluate/check_statement_slice_paths.py \
  evaluate/results/statement-container-capture-path-development.json \
  --cases 1000 --nested --unpacking --starred --captures --eager-captures \
  --unpacking-captures --loop-bound 2
```

`pylint-container-capture-support-comparison.json` records three changed support
diagnostics on the same pinned corpus, all in Pylint's undefined-variable test
fixtures. The aggregate is now 2,183 supported / 3,096 partial, with unchanged
corpus and parse-error scope. `supported_subset` means no unsupported constructs
were reported for this lexical may-flow analysis; it is not a verdict on fixture
validity, definite assignment, or runtime exceptions.

```bash
.venv/bin/python evaluate/audit_statement_slice_coverage.py /path/to/requests \
  evaluate/results/requests-statement-support-inventory.json
```
