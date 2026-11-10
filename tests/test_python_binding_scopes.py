"""Compiler lexical bindings constrain Python import-based call resolution."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    _resolve_call_placeholders_python,
)
from graphician.extraction.library_stubs import resolve_library_stubs


@pytest.fixture(params=[False, True])
def backend(request):
    from graphician.extraction.languages.parsers.python import extract_file
    if request.param:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.python import extract_python_file as extract_file
    return extract_file, _resolve_call_placeholders_native if request.param else _resolve_call_placeholders_python


def resolved(tmp_path, backend, source, caller="run"):
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    backend[1](graph)
    resolve_library_stubs(graph)
    node = graph.find_by_qname("file::main.py::" + caller)
    return {graph.node(target).qualified_name for target, edge in graph.out_neighbors(node)
            if edge.kind is EdgeKind.CALLS}


@pytest.mark.parametrize("body", [
    "def run(json, value): return json.dumps(value)",
    "def run(value):\n    json = value\n    return json.dumps(value)",
    "def run(value):\n    import json\n    json = value\n    return json.dumps(value)",
    "def run(value):\n    global json\n    json = value\n    return json.dumps(value)",
])
def test_local_or_reassigned_receiver_does_not_reuse_global_import(tmp_path, backend, body):
    assert resolved(tmp_path, backend, "import json\n" + body + "\n") == {"call::dumps"}


def test_comprehension_target_does_not_shadow_surrounding_global_import(tmp_path, backend):
    source = "import json\ndef run(value):\n    values = [json for json in value]\n    return json.dumps(values)\n"
    assert resolved(tmp_path, backend, source) == {"stub::import::json::dumps"}


def test_read_only_global_declaration_keeps_import_identity(tmp_path, backend):
    source = "import json\ndef run(value):\n    global json\n    return json.dumps(value)\n"
    assert resolved(tmp_path, backend, source) == {"stub::import::json::dumps"}


def test_method_looks_past_class_import_to_module_binding(tmp_path, backend):
    source = "import json\nclass Service:\n    import hashlib as json\n    def run(self, value): return json.dumps(value)\n"
    assert resolved(tmp_path, backend, source, "Service::run") == {"stub::import::json::dumps"}


def test_method_closure_looks_past_class_binding_to_enclosing_function(tmp_path, backend):
    source = "def outer():\n    import json as codec\n    class Service:\n        import hashlib as codec\n        def run(self, value): return codec.dumps(value)\n"
    assert resolved(tmp_path, backend, source, "outer::Service::run") == {"stub::import::json::dumps"}


def test_nonlocal_reassignment_does_not_reuse_enclosing_import(tmp_path, backend):
    source = "def outer():\n    import json\n    def run(value):\n        nonlocal json\n        json = value\n        return json.dumps(value)\n"
    assert resolved(tmp_path, backend, source, "outer::run") == {"call::dumps"}


def test_generic_type_parameter_shadows_same_named_import(tmp_path, backend):
    source = "import json\ndef run[json](value):\n    return json.dumps(value)\n"
    assert resolved(tmp_path, backend, source) == {"call::dumps"}


def test_global_declaration_overrides_enclosing_generic_binding(tmp_path, backend):
    source = "import json\ndef run[json](value):\n    global json\n    return json.dumps(value)\n"
    assert resolved(tmp_path, backend, source) == {"stub::import::json::dumps"}


def test_unavailable_compiler_scope_analysis_preserves_ast_extraction(tmp_path, backend, monkeypatch):
    from graphician.extraction.languages.parsers import python_bindings

    def unsupported(*_args):
        raise SyntaxError("source version unsupported")

    monkeypatch.setattr(python_bindings.symtable, "symtable", unsupported)
    source = "import json\ndef run(value): return json.dumps(value)\n"
    assert resolved(tmp_path, backend, source) == {"stub::import::json::dumps"}


@pytest.mark.parametrize("suite", [
    "if enabled:\n    import json as codec\n",
    "try:\n    import json as codec\nexcept ImportError:\n    pass\n",
    "for item in values:\n    import json as codec\n",
    "with manager():\n    import json as codec\n",
    "match value:\n    case 1:\n        import json as codec\n",
])
def test_control_flow_imports_belong_to_enclosing_function(tmp_path, backend, suite):
    source = "def run(value):\n" + "".join("    " + line + "\n" for line in suite.splitlines())
    source += "    return codec.dumps(value)\n"
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    owner = graph.find_by_qname("file::main.py::run")
    imports = [edge.properties for _, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.IMPORTS]
    assert len(imports) == 1
    assert imports[0]["imported_symbols"] == {"codec": "*"}
    assert imports[0]["module_path"] == "json"
    file_id = graph.find_by_qname("file::main.py")
    assert not any(edge.kind is EdgeKind.IMPORTS for _, edge in graph.out_neighbors(file_id))


def test_conditional_definitions_keep_nested_scope_ownership(tmp_path, backend):
    source = ("if enabled:\n"
              "    def run(value):\n"
              "        try:\n"
              "            import json as codec\n"
              "            def inner(): return codec.dumps(value)\n"
              "        finally:\n"
              "            cleanup()\n"
              "        return inner()\n")
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    outer = graph.find_by_qname("file::main.py::run")
    inner = graph.find_by_qname("file::main.py::run::inner")
    assert outer is not None and inner is not None
    outer_calls = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(outer)
                   if edge.kind is EdgeKind.CALLS}
    inner_calls = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(inner)
                   if edge.kind is EdgeKind.CALLS}
    assert outer_calls == {"call::cleanup", "call::inner"}
    assert inner_calls == {"call::dumps"}


@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("alternative", [None, "def dumps(value): return str(value)\n", "from primary import dumps\n"])
def test_conditional_import_alternatives_require_consistent_targets(tmp_path, backend, qualified, alternative):
    imports = ("import primary as codec\nelse:\n    import unavailable as codec" if qualified
               else "from primary import dumps\nelse:\n    from unavailable import dumps")
    source = "if enabled:\n    " + imports + "\ndef run(value): return "
    source += "codec.dumps(value)\n" if qualified else "dumps(value)\n"
    graph = Graph()
    files = [("main.py", source), ("primary.py", "def dumps(value): return value\n")]
    if alternative is not None:
        files.append(("unavailable.py", alternative))
    for name, text in files:
        path = tmp_path / name
        path.write_text(text)
        backend[0](path, graph, file_qn="file::" + name, source_path=Path(name))
    backend[1](graph)
    resolve_library_stubs(graph)
    owner = graph.find_by_qname("file::main.py::run")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.CALLS}
    expected = "file::primary.py::dumps" if alternative == "from primary import dumps\n" else "call::dumps"
    assert targets == {expected}


@pytest.mark.parametrize("method", [False, True])
def test_overload_source_upgrades_to_implementation(tmp_path, backend, method):
    body = ("@typing.overload\ndef convert(value: str) -> str: ...\n"
            "@typing.overload\ndef convert(value: int) -> int: ...\n"
            "def convert(value):\n    return helper(value)\n")
    source = "import typing\n"
    if method:
        source += "class Service:\n" + "".join("    " + line + "\n" for line in body.splitlines())
    else:
        source += body
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    qname = "file::main.py::" + ("Service::" if method else "") + "convert"
    node_id = graph.find_by_qname(qname)
    node = graph.node(node_id)
    assert node.properties["is_declaration"] is False
    assert "helper(value)" in node.source_text
    assert node.line_start == (7 if method else 6)
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(node_id)
               if edge.kind is EdgeKind.CALLS}
    assert targets == {"call::helper"}


def test_late_definitions_retain_exact_source_text(tmp_path, backend):
    source = ("# padding\n" * 30 + "class Service:\n"
              "    def run(self):\n        return 'café'\n\n"
              "def helper():\n    return Service()\n")
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    for suffix, expected in [
        ("Service", "class Service:\n    def run(self):\n        return 'café'"),
        ("Service::run", "def run(self):\n        return 'café'"),
        ("helper", "def helper():\n    return Service()"),
    ]:
        node = graph.node(graph.find_by_qname("file::main.py::" + suffix))
        assert node.source_text == expected


def test_module_initializers_do_not_own_deferred_function_or_lambda_calls(tmp_path, backend):
    source = ("def build():\n    deferred()\n"
              "class Service:\n    def run(self): method_work()\n"
              "callback = lambda: lambda_work()\n"
              "value = build()\nbootstrap(value)\n")
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    file_id = graph.find_by_qname("file::main.py")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(file_id)
               if edge.kind is EdgeKind.CALLS}
    assert targets == {"call::build", "call::bootstrap"}


def test_function_does_not_own_deferred_lambda_body(tmp_path, backend):
    source = "def run():\n    callback = lambda: deferred()\n    immediate()\n    return callback\n"
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    owner = graph.find_by_qname("file::main.py::run")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.CALLS}
    assert targets == {"call::immediate"}


@pytest.mark.parametrize("inside_function", [False, True])
@pytest.mark.parametrize("expression,expected", [
    ("lambda value=make_default(): deferred(value)", {"call::make_default"}),
    ("lambda callback=(lambda value=nested_default(): nested_body()): outer_body()",
     {"call::nested_default"}),
    ("lambda: (lambda value=deferred_default(): nested_body())", set()),
])
def test_lambda_defaults_run_in_creation_scope(tmp_path, backend, inside_function, expression, expected):
    source = "callback = " + expression + "\n"
    if inside_function:
        source = "def run():\n    " + source
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    owner = graph.find_by_qname("file::main.py" + ("::run" if inside_function else ""))
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.CALLS}
    assert targets == expected


def test_definition_creation_calls_have_their_evaluation_scope(tmp_path, backend):
    source = ("def top(value=top_default(), *, option: Annotation = keyword_default()):\n"
              "    top_body()\n"
              "def outer():\n"
              "    def inner(value=inner_default()):\n"
              "        inner_body()\n"
              "    class Nested(base_factory(), metaclass=meta_factory()):\n"
              "        field = field_factory()\n"
              "        def method(self, value=method_default()):\n"
              "            method_body()\n"
              "    outer_body()\n")
    path = tmp_path / "main.py"
    path.write_text(source)
    graph = Graph()
    backend[0](path, graph, file_qn="file::main.py", source_path=Path("main.py"))
    expected = {
        "": {"top_default", "keyword_default"},
        "::top": {"top_body"},
        "::outer": {"inner_default", "base_factory", "meta_factory", "outer_body"},
        "::outer::inner": {"inner_body"},
        "::outer::Nested": {"field_factory", "method_default"},
        "::outer::Nested::method": {"method_body"},
    }
    for suffix, names in expected.items():
        owner = graph.find_by_qname("file::main.py" + suffix)
        assert owner is not None
        targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
                   if edge.kind is EdgeKind.CALLS}
        assert targets == {"call::" + name for name in names}, suffix


@pytest.mark.parametrize("expression", [
    "[json.dumps(value) for json in values]",
    "{json.dumps(value) for json in values}",
    "{value: json.dumps(value) for json in values}",
    "(json.dumps(value) for json in values)",
    "[json.dumps(value) for (json, other) in values]",
    "[json.dumps(value) for other in values for json in other]",
])
def test_comprehension_target_does_not_resolve_to_import(tmp_path, backend, expression):
    source = "import json\ndef run(values, value): return " + expression + "\n"
    assert resolved(tmp_path, backend, source) == {"call::dumps"}


def test_comprehension_first_iterable_keeps_enclosing_import(tmp_path, backend):
    source = "import json\ndef run(value): return [json for json in json.loads(value)]\n"
    assert resolved(tmp_path, backend, source) == {"stub::import::json::loads"}


def test_generator_callable_target_shadows_imported_function(tmp_path, backend):
    source = "from json import dumps\ndef run(values): return (dumps(value) for dumps, value in values)\n"
    assert resolved(tmp_path, backend, source) == {"call::dumps"}


def test_identical_calls_in_first_iterable_and_body_keep_distinct_bindings(tmp_path, backend):
    source = "import json\ndef run(value): return [json.dumps(value) for json in json.dumps(value)]\n"
    assert resolved(tmp_path, backend, source) == {"call::dumps", "stub::import::json::dumps"}


def test_nested_comprehension_first_iterable_still_uses_outer_target(tmp_path, backend):
    source = "import json\ndef run(values): return [[item for item in json.dumps(value)] for json, value in values]\n"
    assert resolved(tmp_path, backend, source) == {"call::dumps"}


@pytest.mark.parametrize("qualified", [False, True])
def test_generator_target_does_not_resolve_to_project_import(tmp_path, backend, qualified):
    source = ("import primary as codec\ndef run(values): return (codec.dumps(value) for codec, value in values)\n"
              if qualified else
              "from primary import dumps\ndef run(values): return (dumps(value) for dumps, value in values)\n")
    graph = Graph()
    for name, text in [("main.py", source), ("primary.py", "def dumps(value): return value\n")]:
        path = tmp_path / name
        path.write_text(text)
        backend[0](path, graph, file_qn="file::" + name, source_path=Path(name))
    backend[1](graph)
    resolve_library_stubs(graph)
    owner = graph.find_by_qname("file::main.py::run")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.CALLS}
    assert targets == {"call::dumps"}
