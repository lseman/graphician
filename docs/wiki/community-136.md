# Community 136

## Overview

- **Size**: 24 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _merge_entry | function | src/graphician/extraction/languages/language_registry.py | 280-339 |
| test_custom_language_dispatches_to_specialized_extractors | function | tests/test_dynamic_language_registry_contracts.py | 77-95 |
| normalize_extension | function | src/graphician/extraction/languages/language_registry.py | 342-344 |
| extract_file | function | src/graphician/extraction/languages/custom_lang.py | 20-50 |
| load | method | src/graphician/extraction/languages/language_registry.py | 190-217 |
| get | method | src/graphician/extraction/languages/language_registry.py | 219-221 |
| get_by_path | method | src/graphician/extraction/languages/language_registry.py | 223-228 |
| get_language | function | src/graphician/extraction/languages/language_registry.py | 247-249 |
| registry | function | src/graphician/extraction/languages/language_registry.py | 242-244 |
| all | method | src/graphician/extraction/languages/language_registry.py | 234-236 |
| _get_global | method | src/graphician/extraction/languages/language_registry.py | 183-187 |
| test_generic_custom_language_extracts_complete_graph_contract | function | tests/test_dynamic_language_registry_contracts.py | 105-159 |
| load_builtins | function | src/graphician/extraction/languages/language_registry.py | 260-277 |
| __init__ | method | src/graphician/extraction/languages/language_registry.py | 138-158 |
| test_registry_loads_user_overlay_and_valid_custom_language | function | tests/test_dynamic_language_registry_contracts.py | 31-54 |
| test_bundled_registry_normalizes_extensions_and_matches_paths | function | tests/test_dynamic_language_registry_contracts.py | 21-28 |
| normalize_extensions | function | src/graphician/extraction/languages/language_registry.py | 347-350 |
| test_invalid_custom_registry_entries_are_skipped | function | tests/test_dynamic_language_registry_contracts.py | 57-63 |
| LanguageDef | class | src/graphician/extraction/languages/language_registry.py | 123-171 |
| get_language_by_path | function | src/graphician/extraction/languages/language_registry.py | 252-254 |
| LanguageRegistry | class | src/graphician/extraction/languages/language_registry.py | 174-236 |
| names | method | src/graphician/extraction/languages/language_registry.py | 230-232 |

## Execution Flows

- **flow::file::tests/test_dynamic_language_registry_contracts.py::test_bundled_registry_normalizes_extensions_and_matches_paths** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_dynamic_language_registry_contracts.py::test_custom_language_dispatches_to_specialized_extractors** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_dynamic_language_registry_contracts.py::test_generic_custom_language_extracts_complete_graph_contract** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_dynamic_language_registry_contracts.py::test_invalid_custom_registry_entries_are_skipped** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_dynamic_language_registry_contracts.py::test_registry_loads_user_overlay_and_valid_custom_language** (criticality: 0.65, depth: 4)
- **flow::file::src/graphician/extraction/languages/language_registry.py::LanguageDef::__init__** (criticality: 0.51, depth: 2)

## Dependencies

### Outgoing

- `call::get` (7 edge(s))
- `call::matches_ext` (5 edge(s))
- `call::lower` (4 edge(s))
- `call::write_text` (3 edge(s))
- `call::items` (3 edge(s))
- `call::warning` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph` (2 edge(s))
- `call::strip` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `stub::import::tomllib::loads` (2 edge(s))
- `call::values` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::node` (2 edge(s))
- `stub::import::pathlib::Path` (2 edge(s))
- `file::src/graphician/extraction/languages/custom_lang.py::_extract_custom` (1 edge(s))
