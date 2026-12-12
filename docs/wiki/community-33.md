# Community 33

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| __init__ | method | evaluate/experiment_documentation_ranking.py | 39-58 |
| search | method | evaluate/experiment_documentation_ranking.py | 60-81 |
| Lock | function | - | - |
| sqlite3 | module | . | 1-1 |
| DocumentationIndex | class | evaluate/experiment_documentation_ranking.py | 38-81 |
| search | method | src/graphician/analysis/search/content.py | 53-80 |
| content_search | function | src/graphician/analysis/search/content.py | 92-100 |
| _split_words | function | src/graphician/analysis/search/content.py | 22-24 |
| _ContentIndex | class | src/graphician/analysis/search/content.py | 27-89 |
| __init__ | method | src/graphician/analysis/search/content.py | 30-51 |

## Execution Flows

- **flow::file::evaluate/experiment_documentation_ranking.py::DocumentationIndex::__init__** (criticality: 0.85, depth: 2)
- **flow::file::evaluate/experiment_documentation_ranking.py::DocumentationIndex::search** (criticality: 0.85, depth: 4)
- **flow::file::src/graphician/analysis/search/content.py::_ContentIndex::__init__** (criticality: 0.85, depth: 2)
- **flow::file::src/graphician/analysis/search/content.py::_ContentIndex::search** (criticality: 0.85, depth: 4)

## Dependencies

### Outgoing

- `call::execute` (4 edge(s))
- `call::fetchall` (4 edge(s))
- `call::join` (4 edge(s))
- `file::src/graphician/analysis/search/vocabulary.py::_extract_query_identifiers` (3 edge(s))
- `call::executemany` (2 edge(s))
- `call::get` (2 edge(s))
- `call::startswith` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `stub::import::sqlite3::connect` (2 edge(s))
- `call::append` (2 edge(s))
- `call::add` (2 edge(s))
- `call::replace` (2 edge(s))
- `file::src/graphician/core/id.py::NodeId` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `stub::python::dict` (2 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py` (1 edge(s))
- `file::evaluate/experiment_parent_context.py::experiment::build_index` (1 edge(s))
- `file::src/graphician/analysis/search/search.py::hybrid_search` (1 edge(s))
- `file::tests/test_javascript_assignment_regressions.py::test_assigned_method_comments_supply_searchable_behavior` (1 edge(s))
- `file::tests/test_python_overload_regressions.py::test_declaration_upgrade_invalidates_content_cache_and_cannot_downgrade` (1 edge(s))
- `file::tests/test_source_content_search.py::test_content_cache_refreshes_for_add_remove_and_metadata_merge` (1 edge(s))
- `file::tests/test_source_content_search.py::test_content_index_excludes_synthetic_variables_and_quotes_fts_literals` (1 edge(s))
- `file::tests/test_source_content_search.py::test_cached_content_queries_work_across_threads` (1 edge(s))
- `file::tests/test_typescript_call_scopes.py::test_adjacent_comments_are_searchable_without_changing_source_spans` (1 edge(s))
