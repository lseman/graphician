"""Go receiver identity survives pointers, type arguments and declaration order."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("receiver", ["Box", "*Box", "Box[T]", "*Box[T]"])
@pytest.mark.parametrize("type_first", [False, True])
def test_go_methods_have_distinct_receiver_owners(tmp_path, native, receiver, type_first):
    if native:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract

    declaration = "type Box[T any] struct {}\n" if "[" in receiver else "type Box struct {}\n"
    methods = f"func (b {receiver}) Save() {{ Work() }}\nfunc (o Other) Save() {{ OtherWork() }}\n"
    source = "package sample\n" + (declaration + methods if type_first else methods + declaration)
    path = tmp_path / "sample.go"
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    owners = {node.qualified_name: node for _, node in graph.nodes()}
    assert "file::sample::Box::Save" in owners
    assert "file::sample::Other::Save" in owners
    assert "file::sample::Save" not in owners
    assert owners["file::sample::Box"].line_start == (2 if type_first else 4)
    assert owners["file::sample::Box"].source_uri == str(path)
    assert owners["file::sample::Other"].source_uri is None
    calls = {(graph.node(src).qualified_name, graph.node(dst).name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::Box::Save", "Work"),
                     ("file::sample::Other::Save", "OtherWork")}
