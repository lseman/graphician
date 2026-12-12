# Community 76

## Overview

- **Size**: 30 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| TestCppParser | class | tests/test_parser_base.py | 248-267 |
| _make_graph | method | tests/test_parser_base.py | 173-179 |
| TestJavaParser | class | tests/test_parser_base.py | 222-241 |
| test_extract_arrow_function | method | tests/test_parser_base.py | 186-189 |
| NamedTemporaryFile | function | - | - |
| _make_graph | method | tests/test_parser_base.py | 199-205 |
| test_extract_function_with_docstring | method | tests/test_parser_base.py | 138-147 |
| test_extract_class | method | tests/test_parser_base.py | 212-215 |
| test_extract_function | method | tests/test_parser_base.py | 259-262 |
| test_extract_class_declaration | method | tests/test_parser_base.py | 238-241 |
| test_extract_simple_function | method | tests/test_parser_base.py | 132-136 |
| test_extract_class | method | tests/test_parser_base.py | 149-158 |
| TestJavaScriptParser | class | tests/test_parser_base.py | 170-189 |
| TestPythonParser | class | tests/test_parser_base.py | 121-163 |
| _make_graph | method | tests/test_parser_base.py | 124-130 |
| _make_graph | method | tests/test_parser_base.py | 225-231 |
| test_extract_function | method | tests/test_parser_base.py | 181-184 |
| _status | function | src/graphician/interfaces/cli/response/__init__.py | 962-986 |
| test_extract_function_call | method | tests/test_parser_base.py | 160-163 |
| test_extract_class | method | tests/test_parser_base.py | 264-267 |
| TestTypeScriptParser | class | tests/test_parser_base.py | 196-215 |
| _op_token_benchmark | method | src/graphician/interfaces/transport/mcp.py | 868-888 |
| _make_graph | method | tests/test_parser_base.py | 251-257 |
| test_extract_function_with_types | method | tests/test_parser_base.py | 207-210 |
| ....analysis | module | . | 1-1 |
| _op_token_savings | method | src/graphician/interfaces/transport/mcp.py | 846-866 |
| test_extract_method | method | tests/test_parser_base.py | 233-236 |
| node_count | method | src/graphician/core/graph.py | 299-300 |
| _op_wiki | method | src/graphician/interfaces/transport/mcp.py | 651-664 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/response/__init__.py::_status** (criticality: 0.85, depth: 3)
- **flow::file::tests/test_parser_base.py::TestCppParser::_make_graph** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_parser_base.py::TestCppParser::test_extract_class** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_parser_base.py::TestCppParser::test_extract_function** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_parser_base.py::TestJavaParser::_make_graph** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_parser_base.py::TestJavaParser::test_extract_class_declaration** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_parser_base.py::TestJavaParser::test_extract_method** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_parser_base.py::TestJavaScriptParser::_make_graph** (criticality: 0.65, depth: 5)
- **flow::file::tests/test_parser_base.py::TestJavaScriptParser::test_extract_arrow_function** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_parser_base.py::TestJavaScriptParser::test_extract_function** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::flush` (5 edge(s))
- `call::write` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph` (5 edge(s))
- `stub::import::pathlib::Path` (5 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (4 edge(s))
- `stub::python::list` (3 edge(s))
- `call::get` (2 edge(s))
- `call::append` (2 edge(s))
- `file::src/graphician/extraction/languages/parsers/javascript.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/typescript.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/python.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/languages/parsers/java.py::extract_file` (1 edge(s))
- `file::src/graphician/analysis/utilities.py::call_resolution_stats` (1 edge(s))
- `call::sort` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (3 edge(s))
- `file::benchmarks/native_call_resolution.py::measure` (1 edge(s))
- `file::benchmarks/native_persistence.py::timed_load` (1 edge(s))
- `file::benchmarks/native_type_resolution.py::measure` (1 edge(s))
- `file::evaluate/benchmark_bounded_graph_context.py::benchmark` (1 edge(s))
- `file::src/graphician/analysis/communities/native.py::detect_native` (1 edge(s))
- `file::src/graphician/analysis/communities/split.py::split_oversized` (1 edge(s))
- `file::src/graphician/analysis/quality_baseline.py::benchmark_store` (1 edge(s))
- `file::src/graphician/analysis/quality_baseline.py::predict_affected_files` (1 edge(s))
- `file::src/graphician/analysis/search/trigram_index.py::_compute_idf` (1 edge(s))
- `file::src/graphician/analysis/utilities.py::graph_summary` (1 edge(s))
- `file::src/graphician/evaluation_retrieval.py::_definition_provenance` (1 edge(s))
- `file::src/graphician/extraction/flows/index.py::trace_flows` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::extract_file` (1 edge(s))
- `file::src/graphician/extraction/manifests/package_json.py::extract_file` (1 edge(s))
