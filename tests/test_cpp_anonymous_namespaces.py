"""Unnamed namespaces retain definitions and calls in file-local scope."""


from graphician.core import Graph


def test_cpp_anonymous_namespace_contents(tmp_path):
    from graphician._extract.extractors import extract_cpp_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text("namespace api { namespace { void work() { hidden(); } } "
                    "void work() { visible(); } }")
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    calls = {(graph.node(src).qualified_name, graph.node(dst).qualified_name)
             for _, src, dst, edge in graph.edges() if str(edge.kind) == "calls"}
    assert calls == {("file::sample::api::__anon::work", "call::hidden"),
                     ("file::sample::api::work", "call::visible")}
