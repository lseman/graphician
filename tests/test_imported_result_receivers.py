"""Calling a returned object's method does not make it an imported member."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph
from graphician.extraction.call_resolution import _resolve_call_placeholders_native, _resolve_call_placeholders_python
from graphician.extraction.library_stubs import resolve_library_stubs


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("language,alias", [("python", "unused"), ("javascript", "api"), ("javascript", "$api")])
def test_dynamic_result_receivers_do_not_invent_import_members(tmp_path, native, language, alias):
    if native and not HAS_RUST:
        pytest.skip("native extraction unavailable")
    if language == "python":
        from graphician.extraction.languages.parsers.python import extract_file
        if native:
            from graphician._extract.python import extract_python_file as extract_file
        path = tmp_path / "main.py"
        path.write_text("import hashlib\nimport json\ndef run(value):\n    return hashlib.sha256(json.dumps(value).encode()).hexdigest()\n")
        expected = {"stub::import::hashlib::sha256", "stub::import::json::dumps", "call::encode", "call::hexdigest"}
    else:
        from graphician.extraction.languages.parsers.javascript import extract_file
        if native:
            from graphician._extract.extractors import extract_javascript_file as extract_file
        path = tmp_path / "main.js"
        path.write_text(f"import * as {alias} from 'external'; function run() {{ return {alias}.create().finish(); }}")
        expected = {"stub::import::external::create", "call::finish"}
    graph = Graph()
    file_qn = "file::" + path.name
    extract_file(path, graph, file_qn=file_qn, source_path=Path(path.name))
    (_resolve_call_placeholders_native if native else _resolve_call_placeholders_python)(graph)
    resolve_library_stubs(graph)
    caller = graph.find_by_qname(file_qn + "::run")
    observed = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
                if edge.kind is EdgeKind.CALLS}
    assert observed == expected
    assert not any("(" in node.properties.get("imported_name", "") for _, node in graph.nodes())
