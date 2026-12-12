# Community 399

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| isalnum | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/analysis/changes/risk.py::_normalize_name` (1 edge(s))
- `file::src/graphician/analysis/search/vocabulary.py::_normalize_identifier` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_infer_type_from_annotations` (1 edge(s))
- `file::src/graphician/extraction/call_resolution.py::_split_tokens` (1 edge(s))
- `file::src/graphician/extraction/documents/document_utils.py::tokenize_code` (1 edge(s))
- `file::src/graphician/extraction/documents/document_utils.py::slugify` (1 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_find_identifier_before` (1 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_find_identifier_after` (1 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_find_getattr_calls` (1 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_extract_getattr_method_name` (1 edge(s))
- `file::src/graphician/extraction/jedi/scan.py::_find_wrapper_call_calls` (1 edge(s))
- `file::src/graphician/interfaces/cli/wiki.py::_slugify` (1 edge(s))
- `file::src/graphician/persistence/embeddings/local.py::semantic_tokens` (1 edge(s))
