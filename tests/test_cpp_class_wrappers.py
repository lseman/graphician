"""C++ class-member wrappers retain method kind and nested type scope."""


from graphician.core import Graph
from graphician.extraction import call_resolution


def test_cpp_wrapped_methods_keep_class_owner(tmp_path):
    from graphician._extract.extractors import extract_cpp_file as extract
    path = tmp_path / "sample.cpp"
    path.write_text('''class Api {
public:
#if FEATURE
void run() { this->save(); }
#endif
template<typename T> void convert() { helper(); }
void save() {}
class Nested { public: void work() {} };
};
''')
    graph = Graph()
    extract(path, graph, file_qn="file::sample")
    for name in ("run", "convert", "save", "Nested::work"):
        node = graph.node(graph.find_by_qname("file::sample::Api::" + name))
        assert str(node.kind) == "method"
    call_resolution.resolve_call_placeholders(graph)
    caller = graph.find_by_qname("file::sample::Api::run")
    targets = {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(caller)
               if str(edge.kind) == "calls"}
    assert targets == {"file::sample::Api::save"}
