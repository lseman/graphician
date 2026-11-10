"""Qualified Go calls must not acquire targets from unrelated method names."""

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph
from graphician.extraction import call_resolution


@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("engine", ["python", "native"])
def test_go_field_receiver_is_not_recursive_self_call(tmp_path, native, engine):
    if (native or engine == "native") and not HAS_RUST:
        pytest.skip("native extension unavailable")
    if native:
        from graphician._extract.extractors import extract_go_file as extract
    else:
        from graphician.extraction.languages.parsers.go import extract_file as extract
    path = tmp_path / "sample.go"
    path.write_text('''package sample
import "sync"
type Group struct { wg sync.WaitGroup }
func (g *Group) Wait() { g.wg.Wait() }
''')
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    caller = graph.find_by_qname("file::sample::Group::Wait")
    edges = [(dst, edge) for dst, edge in graph.out_neighbors(caller) if str(edge.kind) == "calls"]
    assert len(edges) == 1
    assert edges[0][1].properties["call_receiver"] == "g.wg"
    resolver = (call_resolution._resolve_call_placeholders_python if engine == "python"
                else call_resolution._resolve_call_placeholders_native)
    resolver(graph)
    targets = {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(caller)
               if str(edge.kind) == "calls"}
    assert targets == {"call::Wait"}
