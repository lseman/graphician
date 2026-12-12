# Community 67

## Overview

- **Size**: 58 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| ...core.node | module | . | 1-1 |
| .leiden | module | . | 1-1 |
| _get_stub_lookup | function | src/graphician/extraction/library_stubs/__init__.py | 78-82 |
| _source_stem | function | src/graphician/analysis/search/fusion.py | 312-318 |
| pathlib | module | . | 1-1 |
| typing | module | . | 1-1 |
| ..._extract | module | . | 1-1 |
| ...core.id | module | . | 1-1 |
| ..utilities | module | . | 1-1 |
| .types | module | . | 1-1 |
| ....core.graph | module | . | 1-1 |
| _build_stub_lookup | function | src/graphician/extraction/library_stubs/__init__.py | 42-70 |
| enum | module | . | 1-1 |
| DedupResult | class | src/graphician/analysis/dedup/types.py | 34-39 |
| collections | module | . | 1-1 |
| .core | module | . | 1-1 |

*... and 8 more members.*

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::items` (4 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `call::append` (1 edge(s))
- `call::setdefault` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/library_stubs/__init__.py::resolve_library_stubs` (1 edge(s))
- `file::src/graphician/analysis/search/fusion.py::fts_ranked_search` (1 edge(s))
