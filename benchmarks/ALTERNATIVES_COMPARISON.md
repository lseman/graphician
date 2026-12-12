# Actual tool comparison: Graphician, CodeGraph, Graphify

Measured 2026-12-11. This runs each tool's executable on identical source copies.
It is not Graphician indexing the competing tools' repositories.

## Versions and scope

- Graphician working tree at `530143728c7e426a8a48a332eeb8a0c823f1dac7`, extraction
  fingerprint recorded in the JSON report; Python 3.12.14, default native backend.
- Installed CodeGraph **1.6.2**, using its bundled Node 24.16.0.
- Installed Graphify **0.9.65**, Python 3.14, `--code-only --no-cluster`.

These are the installed versions, not claims about the latest releases or the
newer source checkouts in `repos/`. No tool's implementation was changed during
this comparison. No LLM enrichment or learned embeddings were added. Codebase
Memory MCP had no installed executable and was **not tested**, not scored as zero.

Inputs comprise a hand-written structural suite, the Requests source package at
`3c7baaa05ab4aa49cc819ce3a819d260de19c157`, and Ky's `source/` at
`3541888878c4d303a8bc2ad61815f4e048f55a5d`. The complete source and labels were frozen
before indexing; every tool's input hash was verified afterward. The real-project
scopes contain 19 Python files and 31 TypeScript files respectively, rather than
their test suites, dependencies and documentation.

## Coverage results

| Measurement | Graphician | CodeGraph | Graphify |
|---|---:|---:|---:|
| Shared-language basic definitions | 39/39 | 39/39 | 39/39 |
| Additional-language definitions | 0/29 | 29/29 | 29/29 |
| Extension variants: `.mts`, `.cts`, `.jsx`, `.pyi` | 7/7 | 6/7 | 6/7 |
| All controlled definitions | 46/75 | 74/75 | 74/75 |
| Controlled direct function calls | 13/19 | 19/19 | 19/19 |
| Unexpected controlled function-call pairs | 0 | 0 | 0 |
| Shared-language inheritance cases | 4/5 | 5/5 | 5/5 |
| All inheritance cases | 4/10 | 10/10 | 10/10 |
| Requests physical declarations | 300/320 | 320/320 | 299/320 |
| Requests unique API identities | 300/300 | 300/300 | 299/300 |
| Ky labeled definitions | 12/12 | 12/12 | 12/12 |
| Ky labeled direct calls recovered | 4/4 | 4/4 | 3/4 |
| Ky labeled forbidden direct-call pairs present | 0/4 | 3/4 | 3/4 |

The seven shared languages are Python, JavaScript, TypeScript, Go, Rust, Java and
C++. The additional cases cover Ruby, PHP, C#, Kotlin, Swift and Lua. Graphician
skips those six languages. All six missing controlled call pairs are in those
languages; Graphician recovered every controlled call in its supported languages.

Both alternatives missed the standalone `.pyi` function in the variant fixture.
Graphician missed the supported C++ relationship `CppChild : public CppBase` when
both are declared as structs. The other four shared inheritance cases passed.

### Declarations versus APIs

Requests' independent Python `ast` oracle finds **320 physical class/function
declarations but 300 unique scoped API identities**. Repeated declarations include
typing overloads. Location-sensitive coverage keeps them separate; API coverage
counts a group once when any declaration is recovered. Matching preserves case,
file and declaration line, accepting decorators as valid start locations.

CodeGraph retained all physical declarations. Graphician retained all API
identities while merging overload declarations. Graphify also merged overloads
and missed the module-level `requests.sessions.session` function; its `Session`
class was present. These distinctions are visible in the native graph artifacts.

The initial pilot scorer collapsed duplicate AST identities. That scorer was
corrected and regression-tested before the final measured run; the source and
physical AST facts did not change. This avoids incorrectly reporting all tools
as having complete declaration coverage.

### Direct-call ownership

The real-project call labels are the existing source-verified **development**
labels from `evaluate/configs/{requests,ky}.toml`, not held-out evaluation data.
Requests' two positive and one negative direct-call checks passed for all tools.

In Ky, CodeGraph and Graphify attach three labeled pairs to outer functions even
though the calls belong to nested callbacks. For example, `createInstance` creates
callbacks that later call `createRequest` and `validateAndMerge`; those calls do
not execute directly in the factory's body. Similarly, the call to
`normalizeRetryMethod` belongs to a `.map()` callback. Graphician separates these
owners in this run. CodeGraph's persisted edges for these pairs were ordinary
`calls` edges, with `exact-match`/`import` resolution metadata.

This is a comparison under an explicit **direct lexical function-call** contract,
not a claim that broader dependency or callback-reachability summaries are useless.
The four negatives are not enough to estimate whole-repository precision.

The module-initialization check is recorded separately in JSON and excluded from
the direct-function table. Graphician stores the initial `createInstance()` call
on the file node; CodeGraph stores a real edge from the top-level `ky` constant.
Those different owner representations should not be treated as a missing call.

## Timing observations

| Input scope | Graphician build | CodeGraph build | Graphify build |
|---|---:|---:|---:|
| Controlled suite | 167 ms | 291 ms | 136 ms |
| Requests package | 261 ms | 308 ms | 293 ms |
| Ky source | 237 ms | 342 ms | 228 ms |

These are single fresh CLI index runs, including interpreter/runtime startup,
with OS caches potentially warm. Work differs: Graphician skips six controlled
languages, and Graphify's graph is raw/unclustered. This is not a rigorous speed
ranking or a comparison of equivalent clustering/analysis stages.

For three literal queries per scope, each repeated in three fresh CLI processes,
median wall times were:

| Scope | Graphician | CodeGraph | Graphify |
|---|---:|---:|---:|
| Controlled | 140 ms | 76 ms | 107 ms |
| Requests | 154 ms | 78 ms | 123 ms |
| Ky | 148 ms | 80 ms | 112 ms |

Graphician and CodeGraph return search hits; Graphify returns a budgeted BFS
subgraph. These are orientation-command costs with different output contracts,
not equivalent retrieval quality or persistent-server latency. They do show that
Graphician's fresh-process query startup remains worth improving.

## What to improve next

1. Add language extractors for the six demonstrated breadth gaps. A fast graph
   over seven languages does not substitute for indexing the project's language.
2. Fix C++ struct inheritance in the default extraction path.
3. Preserve overload declarations with distinct stable identities while retaining
   a canonical implementation for call resolution and source retrieval.
4. Reduce fresh CLI startup/load overhead. Keep callback ownership tests while
   expanding coverage so more edges do not silently reduce precision.

No Graphician extraction fixes were made in response to these results, so this
report remains a baseline rather than a measurement tuned to its own fixtures.

## Reproduce and inspect

```bash
git clone https://github.com/psf/requests.git /tmp/comparison-requests
git -C /tmp/comparison-requests checkout 3c7baaa05ab4aa49cc819ce3a819d260de19c157
git clone https://github.com/sindresorhus/ky.git /tmp/comparison-ky
git -C /tmp/comparison-ky checkout 3541888878c4d303a8bc2ad61815f4e048f55a5d

.venv/bin/python benchmarks/compare_alternatives.py \
  --workspace /tmp/comparison-fresh-run \
  --requests /tmp/comparison-requests --ky /tmp/comparison-ky --measure-queries
```

Use the versions above and a new workspace; the harness refuses to overwrite an
existing run. It saves a frozen manifest, commands, stdout/stderr, native indexes,
normalized facts, per-query output, missing symbols and missing edges. Existing
native artifacts can be checked again with `--workspace PATH --rescore`, which
verifies source hashes and does not rerun or modify any indexer.

The measured workspace is `/tmp/graphician-head-to-head-final`. The report copy
is `benchmarks/results/alternatives-2026-12-11.json`; the full manifest
and native artifacts remain in that workspace. All coverage counts are development
regression evidence, not a broad language-support certification or SOTA claim.

Validation: all nine tool runs succeeded, all three per-case input hashes matched,
and all saved sources passed hash verification. Five oracle/adapter regression
tests, the full 2,367-test Python suite, targeted Ruff and mypy checks passed.
