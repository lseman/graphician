# Community 5

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _parse_toml | function | src/graphician/extraction/manifests/__init__.py | 259-266 |
| _emit_call | function | src/graphician/extraction/languages/parsers/go.py | 115-125 |
| _extract_cargo_toml | function | src/graphician/extraction/manifests/__init__.py | 206-256 |
| _add_depends_on | function | src/graphician/extraction/manifests/__init__.py | 69-80 |
| loads | function | - | - |
| _extract_package_json | function | src/graphician/extraction/manifests/__init__.py | 90-125 |
| with_property | method | src/graphician/core/edge.py | 213-215 |
| _emit_call_expr | function | src/graphician/extraction/languages/parsers/cpp.py | 54-102 |
| _extract_pyproject_toml | function | src/graphician/extraction/manifests/__init__.py | 128-203 |
| extract_manifest | function | src/graphician/extraction/manifests/__init__.py | 19-56 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::get` (9 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (4 edge(s))
- `call::read_text` (4 edge(s))
- `call::items` (3 edge(s))
- `file::src/graphician/extraction/manifests/__init__.py::_add_package_node` (3 edge(s))
- `call::child_by_field_name` (3 edge(s))
- `file::src/graphician/core/edge.py::Edge::ambiguous` (2 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/go.py::_add_node` (1 edge(s))
- `file::src/graphician/extraction/manifests/__init__.py::_has_edge_kind` (1 edge(s))
- `stub::import::json::loads` (1 edge(s))
- `call::join` (1 edge(s))
- `call::append` (1 edge(s))
- `call::named_child` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/base.py::_add_node` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/languages/parsers/go.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/language_registry.py::LanguageRegistry::load` (1 edge(s))
- `file::src/graphician/extraction/languages/language_registry.py::load_builtins` (1 edge(s))
- `file::src/graphician/extraction/manifests/pyproject_toml.py::extract_pyproject_toml` (1 edge(s))
- `file::src/graphician/extraction/patterns/framework_patterns.py::load_patterns_from_file` (1 edge(s))
- `file::src/graphician/_extract/extractors.py::_extract_file` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/java.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/python.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::_emit_call_expr` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_parse_call_node` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/cpp.py::_emit_calls` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_file` (1 edge(s))
