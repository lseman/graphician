# Community 240

## Overview

- **Size**: 25 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| name_exact | method | src/graphician/analysis/motifs/dsl.py | 140-142 |
| test_contains_no_match | method | tests/test_motif_dsl_and_paths.py | 48-50 |
| test_glob_with_colons | method | tests/test_motif_dsl_and_paths.py | 78-80 |
| MotifNodeBuilder | class | src/graphician/analysis/motifs/dsl.py | 130-158 |
| procedure | section | doc::/home/seman/logician/ecosystem/graphician/plugins/graphician/skills/codebase-navigation/SKILL.md | 17-17 |
| test_invalid_regex_fallback | method | tests/test_motif_dsl_and_paths.py | 70-72 |
| test_regex_no_match | method | tests/test_motif_dsl_and_paths.py | 66-68 |
| test_contains_match | method | tests/test_motif_dsl_and_paths.py | 42-46 |
| test_glob_no_match | method | tests/test_motif_dsl_and_paths.py | 57-59 |
| test_regex_match | method | tests/test_motif_dsl_and_paths.py | 61-64 |
| name_regex | method | src/graphician/analysis/motifs/dsl.py | 148-150 |
| NamePattern | class | src/graphician/analysis/motifs/dsl.py | 11-50 |
| contains | method | src/graphician/analysis/motifs/dsl.py | 23-24 |
| test_exact_match | method | tests/test_motif_dsl_and_paths.py | 32-36 |
| name_contains | method | src/graphician/analysis/motifs/dsl.py | 144-146 |
| test_glob_match | method | tests/test_motif_dsl_and_paths.py | 52-55 |
| name_glob | method | src/graphician/analysis/motifs/dsl.py | 152-154 |
| matches | method | src/graphician/analysis/motifs/dsl.py | 34-50 |
| test_invalid_glob_fallback | method | tests/test_motif_dsl_and_paths.py | 74-76 |
| glob | method | src/graphician/analysis/motifs/dsl.py | 27-28 |
| exact | method | src/graphician/analysis/motifs/dsl.py | 19-20 |
| TestNamePattern | class | tests/test_motif_dsl_and_paths.py | 29-94 |
| test_exact_no_match | method | tests/test_motif_dsl_and_paths.py | 38-40 |
| test_constructors | method | tests/test_motif_dsl_and_paths.py | 82-94 |
| regex | method | src/graphician/analysis/motifs/dsl.py | 31-32 |

## Execution Flows

- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_contains_match** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_contains_no_match** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_exact_match** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_exact_no_match** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_glob_match** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_glob_no_match** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_glob_with_colons** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_invalid_glob_fallback** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_invalid_regex_fallback** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_motif_dsl_and_paths.py::TestNamePattern::test_regex_match** (criticality: 0.65, depth: 2)

## Dependencies

### Outgoing

- `call::cls` (4 edge(s))
- `call::lower` (2 edge(s))
- `file::src/graphician/analysis/motifs/dsl.py::_glob_to_regex` (1 edge(s))
- `stub::import::re::search` (1 edge(s))
- `stub::import::re::match` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/motifs/dsl.py::MotifBuilder::add_node` (1 edge(s))
- `file::graphician-native/src/analysis/trigram.rs::tests::trigram_candidates_intersects` (1 edge(s))
- `file::tests/test_motif_dsl_and_paths.py::TestMotifNode::test_with_values` (1 edge(s))
