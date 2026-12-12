# Community 0

## Overview

- **Size**: 29 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _get_attrs | function | src/graphician/extraction/documents/html.py | 284-292 |
| resolve_mentions | function | src/graphician/extraction/documents/document_utils.py | 140-181 |
| _extract_symbol_from_url | function | src/graphician/extraction/documents/markdown.py | 203-210 |
| extract_file | function | src/graphician/extraction/documents/markdown.py | 41-157 |
| StdlibHTMLParser | class | . | 1-1 |
| _extract_meta | function | src/graphician/extraction/documents/html.py | 305-341 |
| _symbol_index | function | src/graphician/extraction/documents/document_utils.py | 29-38 |
| normalize_for_match | function | src/graphician/extraction/documents/document_utils.py | 113-125 |
| resolve_symbol | function | src/graphician/extraction/documents/document_utils.py | 41-63 |
| _extract_dom_tree | function | src/graphician/extraction/documents/html.py | 126-252 |
| _FallbackHTMLExtractor | class | src/graphician/extraction/documents/html.py | 86-123 |
| test_document_utilities_normalize_tokenize_and_resolve_symbols | function | tests/test_document_extraction_contracts.py | 84-95 |
| resolve_mentions | function | src/graphician/extraction/documents/markdown.py | 233-239 |
| resolve_all_mentions | function | src/graphician/extraction/documents/concept_registry.py | 68-77 |
| strip_file_suffix | function | src/graphician/extraction/documents/document_utils.py | 90-95 |
| _extract_symbol_from_url | function | src/graphician/extraction/documents/html.py | 295-302 |
| node_mut | method | src/graphician/core/graph.py | 261-262 |
| _mention_tokens | function | src/graphician/extraction/incremental.py | 140-148 |
| pulldown_cmark | module | . | 1-1 |
| _extract_markdown_fallback | function | src/graphician/extraction/documents/markdown.py | 213-230 |
| slugify | function | src/graphician/extraction/documents/document_utils.py | 128-137 |
| .document_utils | module | . | 1-1 |
| extract_file | function | src/graphician/extraction/documents/html.py | 48-83 |
| handle_endtag | method | src/graphician/extraction/documents/html.py | 108-123 |
| tokenize_code | function | src/graphician/extraction/documents/document_utils.py | 98-110 |
| mention | function | src/graphician/extraction/documents/document_utils.py | 66-87 |

## Execution Flows

- **flow::file::src/graphician/extraction/documents/html.py::_FallbackHTMLExtractor::handle_endtag** (criticality: 0.90, depth: 4)
- **flow::file::tests/test_document_extraction_contracts.py::test_document_utilities_normalize_tokenize_and_resolve_symbols** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::append` (11 edge(s))
- `stub::python::list` (11 edge(s))
- `call::get` (8 edge(s))
- `call::split` (6 edge(s))
- `call::join` (6 edge(s))
- `file::src/graphician/core/node.py::Node::new` (6 edge(s))
- `call::strip` (6 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (5 edge(s))
- `call::with_source` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_node` (5 edge(s))
- `call::lower` (5 edge(s))
- `call::pop` (4 edge(s))
- `call::startswith` (4 edge(s))
- `file::src/graphician/core/edge.py::Edge::extracted` (4 edge(s))
- `call::splitlines` (3 edge(s))

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::_process_file` (2 edge(s))
- `file::src/graphician/extraction/incremental.py::graph_delta` (2 edge(s))
- `file::src/graphician/extraction/incremental.py::_link_targets` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_op_find_related` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::build` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::update` (1 edge(s))
- `file::tests/test_document_extraction_contracts.py::test_markdown_contract_extracts_structure_and_symbol_mentions` (1 edge(s))
