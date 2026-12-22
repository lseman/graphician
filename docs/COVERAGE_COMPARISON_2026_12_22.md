# Extraction coverage comparison — 2026-12-22

Graphician has strong measured symbol coverage on the shared fixtures and Python
corpus. CodeGraph has broader documented language/framework coverage. The current
evidence does not establish broad semantic-graph superiority for either tool.

## Fresh checks

The current Graphician implementation matches the source hash in the latest MCP
performance report. Its freshly built 602-file Python index and the pinned local
CodeGraph index were rescored using independently generated Python AST labels.
The same source dictionary also matches the historical five-tool corpus hash.
Graphician, CodeGraph, and the locally installed Graphify were freshly run on the
controlled fixture; Graphify was also freshly indexed on the Python corpus.

| Tool | Controlled symbols | Controlled calls | Inheritance links | Python definition occurrences | Python logical names |
|---|---:|---:|---:|---:|---:|
| Graphician, current | 75/75 | 19/19; 0 extra labeled calls | 10/10 | 16,970/16,973 (99.98%) | 16,841/16,841 |
| CodeGraph 1.6.7, pinned checkout | 74/75 | 19/19; 0 extra labeled calls | 10/10 | 16,950/16,973 (99.86%) | 16,819/16,841 |
| Graphify 0.9.65, installed | 74/75 | 19/19; 0 extra labeled calls | 10/10 | 16,763/16,973 (98.76%) | 16,763/16,841 |

The controlled fixture has 21 files and 75 source-authored definitions across all
13 registered Graphician language groups. Its 19 direct calls form a small
closed labeled universe; constructors, implicit base initialization, external
calls, and predictions outside mapped fixture definitions are excluded. It is
a development fixture, not held-out evidence of representative language accuracy.
Both CodeGraph and Graphify miss the fixture's `.pyi` stub definition.

The Python source is the frozen Python 3.12 standard-library sample: 602 supplied
files, 10,551,300 bytes, and source dictionary SHA-256
`a58d3eb3f16616d2b89ca897f145c0230506f2c939e5a6e5401cb7c8f34a0275`.
The scorer matches source path, exact symbol name, and definition/decorator
location. Overloads and repeated definitions have separate physical labels;
logical names collapse those occurrences. Neither metric establishes correct
call ownership, resolved types, or runtime behavior.

Graphician matches file nodes for 602/602 supplied files; CodeGraph matches
600/602; this Graphify run matches 571/602. These are matched file-node counts,
not a universal measure of how many files a parser attempted. CodeGraph's
missing Python definitions are concentrated in `venv/__init__.py`, illustrating
that default discovery/exclusion policies also affect measured coverage.

CodeGraph is checkout `6b9839fe13e62d8ea2836f49dbd043b0ef05b398` with Node
v24.16.0. The installed Graphify package reports 0.9.65, while its installed skill
reports 0.9.129; this run used the executable's package version. It is not a
latest-release Graphify comparison and should not be merged with the historical
0.9.129 results as if they were the same implementation. Graphify ran code-only
extraction with clustering disabled and one worker.

## Concrete Graphician gap

Three repeated platform-conditional class occurrences are not represented
separately in the modern index:

| File | Class | AST definition lines | Indexed occurrence |
|---|---|---|---|
| `multiprocessing/context.py` | `SpawnContext` | 307, 344 | 307 |
| `multiprocessing/context.py` | `SpawnProcess` | 284, 332 | 284 |
| `multiprocessing/heap.py` | `Arena` | 31, 67 | 31 |

Their logical names exist, so logical-name recall is 100% while physical
occurrence recall is slightly lower. The prior historical 16,973/16,973 result
must not be repeated as the current modern-runtime result. No extractor change
was made during this assessment.

## Language and framework breadth

Graphician registers 13 groups: Python, JavaScript, TypeScript, Rust, Go, Java,
C/C++ together, Ruby, PHP, C#, Kotlin, Swift, and Lua. The fixture exercises a
small basic case for each; registered support does not mean equal depth.

The pinned CodeGraph README lists substantially more language and framework
targets, including Scala, Dart, R, Erlang, Nix, Solidity, Terraform/OpenTofu,
Objective-C, Svelte, Vue, Astro, and Razor/Blazor. Those are outside Graphician's
built-in registry. Framework-specific routes and cross-language runtime bridges
are described separately in that README. These are documented capabilities,
not fresh accuracy measurements of every advertised target in this assessment.

Source references: `src/graphician/extraction/languages/__init__.py` and
`repos/codegraph/README.md`, particularly “Supported Languages” and the framework
integration sections. Arbitrary language counts are not directly comparable:
C/C++ share one Graphician registry entry, and frontend formats are separate
CodeGraph targets.

## Other tools: retained historical evidence

The Codebase Memory MCP and GitNexus executables used previously are unavailable
in the current environment. Their retained December 12 results use the same
controlled and Python source dictionaries, but have not been rerun against
current releases:

| Tool and historical version | Controlled symbols | Controlled calls | Inheritance | Python definition occurrences |
|---|---:|---:|---:|---:|
| Codebase Memory MCP 0.13.0 | 74/75 | 19/19 | 9/10 | 16,775/16,973 |
| GitNexus 1.6.12 | 71/75 | 18/19 | 10/10 | 16,886/16,973 |

The historical CBM misses include the JavaScript child/base inheritance link.
The historical GitNexus fixture misses Lua definitions/call plus the Python
stub. Those observations do not describe every version or configuration.

The retained Requests and Ky comparisons are also historical. Requests has only
two positive direct-call checks and one negative check. Ky has four positive and
four negative direct-call checks: the historical Graphician run finds all four
positives with no negative links, whereas the historical CodeGraph run finds
all four positives and three negative links. These are useful specific cases,
not enough labels for a general precision/recall ranking.

## What remains unproven

- Large multilingual repositories and framework-specific execution paths.
- Complete cross-file call-graph precision/recall on real projects. The Python
  definition corpus has no complete gold call graph.
- Dynamic dispatch, callbacks, reflection, runtime imports, dependency injection,
  and generated code beyond the individually tested cases.
- General autonomous-agent localization or change-impact success. Repeating the
  same three MCP evidence tasks does not create 60 independent coverage cases.

The highest-value next coverage work is preserving repeated conditional classes,
then adding independent positive/negative cross-file labels and real projects
outside Python. Breadth work should follow the language/framework stacks users
actually need rather than adding nominal parser entries.

Raw current and historical-labeled evidence:
`benchmarks/results/coverage-comparison-2026-12-22.json`.
The scorer and fixtures are `benchmarks/compare_alternatives.py` and
`benchmarks/alternatives_corpus.py`; logs and normalized controlled graphs are
retained under the temporary workspace recorded in the JSON. Historical evidence
comes from `benchmarks/results/five-tools-2026-12-12.json`. Temporary source/index
artifacts must remain available for exact replay.
