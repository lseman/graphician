# Community 1027

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| warning | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/analysis/semsearch.py::EmbeddingIndex::initialize` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::resolve_call_placeholders` (1 edge(s))
- `file::src/graphician/extraction/jedi/__init__.py::enrich_jedi_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/language_registry.py::LanguageRegistry::load` (1 edge(s))
- `file::src/graphician/extraction/languages/language_registry.py::_merge_entry` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/manifests/package_json.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/manifests/pyproject_toml.py::extract_pyproject_toml` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::_dedicated_extractors::with_fallback::extract` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_extract_all` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_file` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_resolve_calls` (1 edge(s))
- `file::src/graphician/extraction/type_resolution.py::resolve_type_placeholders` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
- `file::src/graphician/interfaces/cli/response/snapshot_diff.py::snapshot_diff_json` (1 edge(s))
