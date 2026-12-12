# Community 64

## Overview

- **Size**: 14 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_load_patterns_from_file_raises_on_missing | method | tests/test_framework_patterns.py | 252-254 |
| test_merged_catalog_includes_custom | method | tests/test_framework_patterns.py | 222-234 |
| _built_in_patterns | function | src/graphician/extraction/patterns/framework_patterns.py | 61-636 |
| TestBuiltInCatalog | class | tests/test_framework_patterns.py | 22-54 |
| test_valid_confidence_values | method | tests/test_framework_patterns.py | 34-37 |
| test_unique_ids | method | tests/test_framework_patterns.py | 29-32 |
| test_has_minimum_patterns | method | tests/test_framework_patterns.py | 23-27 |
| test_merged_catalog_removes_duplicate_builtin | method | tests/test_framework_patterns.py | 236-250 |
| FrameworkPattern | class | src/graphician/extraction/patterns/framework_patterns.py | 40-54 |
| load_patterns_from_file | function | src/graphician/extraction/patterns/framework_patterns.py | 811-823 |
| test_has_all_categories | method | tests/test_framework_patterns.py | 39-54 |
| merged_catalog | function | src/graphician/extraction/patterns/framework_patterns.py | 826-834 |
| TestCatalogManagement | class | tests/test_framework_patterns.py | 221-254 |

## Execution Flows

- **flow::file::tests/test_framework_patterns.py::TestCatalogManagement::test_load_patterns_from_file_raises_on_missing** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_framework_patterns.py::TestBuiltInCatalog::test_has_minimum_patterns** (criticality: 0.55, depth: 3)
- **flow::file::tests/test_framework_patterns.py::TestBuiltInCatalog::test_unique_ids** (criticality: 0.55, depth: 3)
- **flow::file::tests/test_framework_patterns.py::TestCatalogManagement::test_merged_catalog_includes_custom** (criticality: 0.55, depth: 2)
- **flow::file::tests/test_framework_patterns.py::TestCatalogManagement::test_merged_catalog_removes_duplicate_builtin** (criticality: 0.55, depth: 2)
- **flow::file::tests/test_framework_patterns.py::TestBuiltInCatalog::test_has_all_categories** (criticality: 0.45, depth: 3)
- **flow::file::tests/test_framework_patterns.py::TestBuiltInCatalog::test_valid_confidence_values** (criticality: 0.45, depth: 3)

## Dependencies

### Outgoing

- `stub::python::list` (2 edge(s))
- `stub::import::pytest::raises` (1 edge(s))
- `call::index` (1 edge(s))
- `call::count` (1 edge(s))
- `stub::import::dataclasses::field` (1 edge(s))
- `call::append` (1 edge(s))
- `call::get` (1 edge(s))
- `call::decode` (1 edge(s))
- `call::read` (1 edge(s))
- `file::src/graphician/extraction/patterns/framework_patterns.py::PatternCategory` (1 edge(s))
- `stub::import::tomllib::loads` (1 edge(s))
- `call::extend` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/patterns/framework_patterns.py::detect_patterns` (1 edge(s))
- `file::tests/test_framework_patterns.py::TestMatchSinglePattern::test_basic_match` (1 edge(s))
- `file::tests/test_framework_patterns.py::TestMatchSinglePattern::test_no_match_missing_signature` (1 edge(s))
- `file::tests/test_framework_patterns.py::TestMatchSinglePattern::test_no_match_missing_import` (1 edge(s))
