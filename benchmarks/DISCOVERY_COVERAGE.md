# Discovery coverage and search performance, second iteration

This iteration fixes file discovery and reduces broad-query scoring work.
Coverage checks use clean builds of the three repositories already in `repos/`.
Query timing comparisons reuse their original index snapshots so that newly
included files do not change the retrieval workload.

## Coverage

| Repository | Files before → after | Nodes before → after | Edges before → after |
|---|---:|---:|---:|
| codegraph | 1,818 → 1,819 | 58,410 → 58,415 | 256,020 → 256,028 |
| graphify | 1,218 → 1,218 | 25,902 → 25,902 | 117,832 → 117,832 |
| codebase-memory-mcp | 2,925 → 2,935 | 66,326 → 66,740 | 280,125 → 281,638 |

No previously indexed files were lost. Existing file hashes match across the
before/after manifests, and every after-build file hash was checked against disk.
These builds use the repository revisions listed in `REPOSITORY_QUERIES.md`.

The additions are:

- `codegraph/vitest.config.mts`.
- Six Go files in `codebase-memory-mcp/pkg/go/cmd/codebase-memory-mcp/`, previously
  hidden by the root binary ignore `/codebase-memory-mcp`.
- `codebase-memory-mcp/scripts/memlab-drive.py` and `memlab-report.py`, previously
  hidden by the root-only `/memlab-*` pattern.
- `codebase-memory-mcp/tests/fuzz/cbm_fuzz.c`, previously hidden by a directory-only
  `cbm_*/` rule incorrectly matching a filename.
- `codebase-memory-mcp/graph-ui/tools/lib/chrome-scan.d.mts`.

The six Go files contribute 143 extracted definitions, raising source-backed Go
definitions in that repository from 5 to 148. All ten added files in that
repository parsed without reported errors. Definition counts include tests and
anonymous callables; they are not an independent estimate of semantic accuracy.

Discovery now includes `.pyi`, `.jsx`, `.mts` and `.cts`. Module resolution handles
the new variants and prefers runtime implementations over matching declarations,
while keeping standalone declarations. Tests cover actual cross-file imports and
the Go binary-ignore regression, not only extension registration.

Ignore matching preserves root anchoring, directory-only rules, component-local
`*`/`?`, and recursive `**`. `.graphicianignore` has precedence over `.gitignore`.
Ignored directories are pruned only when there are no negation rules, retaining
the ability to restore individual files. A regression test compares representative
patterns directly with `git check-ignore`.

## Performance

Discovery avoids constructing a `Path` and computing `relative_to` for each
candidate file, checks supported suffixes before ignore matching, and reuses
the extension set across the walk.

| Repository | Discovery median before → after |
|---|---:|
| codegraph | 73.84 → 30.50 ms |
| graphify | 43.63 → 17.47 ms |
| codebase-memory-mcp | 160.71 → 61.61 ms |

These are nine local repetitions per repository, measuring discovery only.
They do not establish a corresponding full-build speedup.

Search now rejects substring nonmatches before checking prefixes, caches ranking
metadata alongside the scoring fields, and selects the top results with a heap
only for large candidate pools. Small pools retain ordinary sorting. The same
score formulas, fuzzy refinement cap, and deterministic tie order are preserved.
Large-pool regression tests check bounded results against a complete ranking.

Final local query run, seven measured warm repetitions for each of the 12 queries:

| Repository | Warm search median before → after | Cached tool p95 before → after |
|---|---:|---:|
| codegraph | 5.57 → 4.57 ms | 96.65 → 60.66 ms |
| graphify | 11.49 → 5.56 ms | 85.71 → 69.03 ms |
| codebase-memory-mcp | 10.06 → 4.18 ms | 152.00 → 62.58 ms |

All 36 before/after top-10 result records, including scores and evidence, were
identical. These timings are from one local run and varied between runs; they
are not confidence intervals. The final reports are `queries-before-idle.json`
and `queries-after-idle.json`. Cached tool measurements exclude process startup,
pipe transport and JSON encoding, as described in `REPOSITORY_QUERIES.md`.

Validation: 2,359 Python tests passed, including real imports, Git ignore
differential checks and large candidate-pool ranking checks. Targeted Ruff and
mypy checks passed.

## Reproduction

Run discovery measurements before and after changing the implementation:

```bash
.venv/bin/python benchmarks/repository_discovery.py \
  repos/codegraph repos/graphify repos/codebase-memory-mcp \
  --output evaluate/results/coverage-round2/discovery-before.json

.venv/bin/python benchmarks/repository_discovery.py \
  repos/codegraph repos/graphify repos/codebase-memory-mcp \
  --output evaluate/results/coverage-round2/discovery-after.json \
  --compare evaluate/results/coverage-round2/discovery-before.json
```

Use `repository_queries.py`, documented in `REPOSITORY_QUERIES.md`, to compare
queries against unchanged indexes. The baseline package for this iteration was
copied before editing and loaded through `PYTHONPATH`. Raw discovery, query and
coverage reports are saved under `evaluate/results/coverage-round2/` (generated,
ignored). New clean indexes are `/tmp/graphician-{codegraph,graphify,memory}-round2.db`.

This is a development regression workload, not a held-out localization benchmark
or a comparison with competing tools' own implementations. Relationships remain
subject to the existing static-analysis limitations.
