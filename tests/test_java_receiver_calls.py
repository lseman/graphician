"""Java receivers constrain call resolution before name-only matching."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph
from graphician.extraction import call_resolution


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("engine", ["python", "native"])
@pytest.mark.parametrize("name", ["run", "get", "_helper"])
@pytest.mark.parametrize("receiver", ["this", "remote"])
def test_java_receiver_constrains_same_named_method(tmp_path, native, engine, receiver, name):
    if (native or engine == "native") and not HAS_RUST:
        pytest.skip("native extension unavailable")
    if native:
        from graphician._extract.extractors import extract_java_file as extract
    else:
        from graphician.extraction.languages.parsers.java import extract_file as extract
    path = tmp_path / "Api.java"
    path.write_text("class Api { void " + name + "() { " + receiver + "." + name + "(); } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = [(graph.node(dst), edge) for _, _, dst, edge in graph.edges()
             if str(edge.kind) == "calls"]
    assert len(calls) == 1
    assert calls[0][0].source_uri is None
    assert calls[0][1].properties["call_receiver"] == receiver
    getattr(call_resolution, "_resolve_call_placeholders_" + engine)(graph)
    targets = {graph.node(dst).qualified_name for _, _, dst, edge in graph.edges()
               if str(edge.kind) == "calls"}
    assert targets == ({"file::sample::Api::" + name} if receiver == "this" else {"call::" + name})
