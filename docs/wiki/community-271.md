# Community 271

## Overview

- **Size**: 18 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| RenameStats | class | src/graphician/analysis/refactoring/types.py | 36-58 |
| Confidence | class | src/graphician/analysis/refactoring/types.py | 10-22 |
| RenamePreview | class | src/graphician/analysis/refactoring/types.py | 62-94 |
| test_empty | method | tests/test_refactoring.py | 50-53 |
| from_str | method | src/graphician/analysis/refactoring/types.py | 17-22 |
| test_from_edits | method | tests/test_refactoring.py | 55-66 |
| PatternCategory | class | src/graphician/analysis/patterns/types.py | 13-24 |
| to_dict | method | src/graphician/analysis/refactoring/types.py | 71-94 |
| StrEnum | class | . | 1-1 |
| TestRenameEdit | class | tests/test_refactoring.py | 33-46 |
| test_from_str | method | tests/test_refactoring.py | 42-46 |
| RenameEdit | class | src/graphician/analysis/refactoring/types.py | 26-32 |
| test_defaults | method | tests/test_refactoring.py | 34-40 |
| TestRenamePreviewSerialization | class | tests/test_refactoring.py | 69-85 |
| from_edits | method | src/graphician/analysis/refactoring/types.py | 44-58 |
| test_to_dict | method | tests/test_refactoring.py | 70-85 |
| TestRenameStats | class | tests/test_refactoring.py | 49-66 |

## Execution Flows

- **flow::file::tests/test_refactoring.py::TestRenamePreviewSerialization::test_to_dict** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_refactoring.py::TestRenameStats::test_from_edits** (criticality: 0.45, depth: 2)
- **flow::file::tests/test_refactoring.py::TestRenameStats::test_empty** (criticality: 0.35, depth: 2)

## Dependencies

### Outgoing

- `stub::python::list` (2 edge(s))
- `stub::import::dataclasses::field` (1 edge(s))
- `call::cls` (1 edge(s))

### Incoming

- `file::src/graphician/analysis/refactoring/engine.py::rename_preview` (3 edge(s))
