# Community 1201

## Overview

- **Size**: 1 nodes
- **Cohesion**: 0.0000

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| read_text | function | . | 1-1 |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Incoming

- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::discover_files` (2 edge(s))
- `file::src/graphician/interfaces/cli/wiki.py::_generate_wiki` (2 edge(s))
- `file::evaluate/benchmark_source_context.py::_source_lines` (1 edge(s))
- `file::evaluate/benchmark_swebench_localization.py::run` (1 edge(s))
- `file::src/graphician/evaluation_bm25.py::BM25Baseline::__init__` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_LexicalBaseline::search` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_context` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_budgeted_context` (1 edge(s))
- `file::src/graphician/extraction/compiler.py::load_compiler_evidence` (1 edge(s))
- `file::src/graphician/extraction/documents/html.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/documents/markdown.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/documents/svg.py::extract_svg` (1 edge(s))
- `file::src/graphician/extraction/jedi/__init__.py::enrich_jedi_calls` (1 edge(s))
- `file::src/graphician/extraction/languages/custom_lang.py::_extract_custom` (1 edge(s))
- `file::src/graphician/extraction/languages/language_registry.py::LanguageRegistry::load` (1 edge(s))
