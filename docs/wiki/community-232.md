# Community 232

## Overview

- **Size**: 21 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| MotifMatch | class | src/graphician/analysis/motifs/engine.py | 16-25 |
| RiskScore | class | src/graphician/analysis/changes/types.py | 30-50 |
| test_pattern_match_creation | method | tests/test_dedup_and_patterns.py | 289-301 |
| PatternMatch | class | src/graphician/analysis/patterns/types.py | 46-54 |
| ImpactHit | class | src/graphician/analysis/impact/types.py | 21-27 |
| to_dict | method | src/graphician/analysis/motifs/engine.py | 21-25 |
| WeightedPath | class | src/graphician/analysis/paths.py | 45-53 |
| changed_nodes | method | src/graphician/interfaces/cli/response/temporal.py | 55-72 |
| TestPatternMatch | class | tests/test_dedup_and_patterns.py | 286-301 |
| TemporalDiff | class | src/graphician/interfaces/cli/response/temporal.py | 40-72 |
| RustAnalyzerReport | class | src/graphician/extraction/rust_analyzer.py | 32-36 |
| field | function | - | - |
| _Site | class | src/graphician/analysis/python_statement_slice.py | 184-189 |
| ImpactResult | class | src/graphician/analysis/impact/types.py | 31-38 |
| GraphDelta | class | src/graphician/extraction/incremental.py | 98-109 |
| RawTsconfig | class | src/graphician/extraction/languages/tsconfig_resolver.py | 220-223 |
| Change | class | src/graphician/analysis/changes/types.py | 10-18 |
| hop_count | method | src/graphician/analysis/paths.py | 52-53 |
| CFGNode | class | src/graphician/analysis/control_flow.py | 28-37 |

## Execution Flows

- **flow::file::tests/test_dedup_and_patterns.py::TestPatternMatch::test_pattern_match_creation** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `stub::python::list` (2 edge(s))
- `call::items` (1 edge(s))
- `call::sort` (1 edge(s))
- `call::add` (1 edge(s))
- `call::append` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/motifs/engine.py::find_motifs` (1 edge(s))
- `file::src/graphician/analysis/motifs/engine.py::find_motifs::backtrack` (1 edge(s))
- `file::src/graphician/analysis/patterns/matcher.py::_match_pattern` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::find_impact` (1 edge(s))
- `file::src/graphician/analysis/paths.py::find_top_paths` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/paths.py::_simple_paths` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/temporal.py::temporal_diff` (1 edge(s))
- `file::src/graphician/extraction/rust_analyzer.py::enrich_with_rust_analyzer` (1 edge(s))
- `file::src/graphician/analysis/context_pack.py::ContextItem` (1 edge(s))
- `file::src/graphician/analysis/dedup/types.py::DedupOptions` (1 edge(s))
- `file::src/graphician/analysis/diff.py::GraphDiff` (1 edge(s))
- `file::src/graphician/analysis/motifs/dsl.py::Motif` (1 edge(s))
- `file::src/graphician/analysis/patterns/types.py::FrameworkPattern` (1 edge(s))
- `file::src/graphician/analysis/refactoring/types.py::RenamePreview` (1 edge(s))
- `file::src/graphician/analysis/search/types.py::SearchHit` (1 edge(s))
