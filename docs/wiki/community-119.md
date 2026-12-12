# Community 119

## Overview

- **Size**: 6 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| .markdown | module | . | 1-1 |
| is_supported | function | src/graphician/extraction/documents/concept_registry.py | 50-52 |
| test_concept_registry_recognizes_supported_suffixes_case_insensitively | function | tests/test_document_extraction_contracts.py | 24-26 |
| .html | module | . | 1-1 |
| get_by_path | function | src/graphician/extraction/documents/concept_registry.py | 27-47 |

## Execution Flows

- **flow::file::tests/test_document_extraction_contracts.py::test_concept_registry_recognizes_supported_suffixes_case_insensitively** (criticality: 0.45, depth: 1)

## Dependencies

### Outgoing

- `call::upper` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
- `call::lower` (1 edge(s))
- `call::lstrip` (1 edge(s))

### Incoming

- `file::tests/test_document_extraction_contracts.py::test_concept_registry_rejects_unknown_format` (1 edge(s))
- `file::src/graphician/extraction/documents/concept_registry.py::extract_concept` (1 edge(s))
