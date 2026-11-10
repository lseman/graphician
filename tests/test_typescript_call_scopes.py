"""TypeScript lexical scopes own their calls without implying callback execution."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph, NodeKind
from graphician.extraction.languages.parsers.typescript import extract_file


@pytest.fixture(params=["python", "native"])
def extract(request):
    if request.param == "native":
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_typescript_file
        return extract_typescript_file
    return extract_file


def parse(tmp_path, extract, source):
    path = tmp_path / "scope.ts"
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::scope.ts", source_path=Path("scope.ts"))
    return graph


def calls(graph, qname):
    node = graph.find_by_qname(qname)
    assert node is not None, qname
    return {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(node)
            if edge.kind is EdgeKind.CALLS}


def test_nested_declarations_and_callback_bodies_do_not_leak_into_outer(tmp_path, extract):
    source = ("function outer(): void {\n"
              "  function inner(): void { nested(); }\n"
              "  const local = (): void => helper();\n"
              "  consume((): void => callbackWork());\n"
              "  outerWork();\n}\n")
    graph = parse(tmp_path, extract, source)
    assert calls(graph, "file::scope.ts::outer") == {"call::consume", "call::outerWork"}
    assert calls(graph, "file::scope.ts::outer::inner") == {"call::nested"}
    assert calls(graph, "file::scope.ts::outer::local") == {"call::helper"}
    callbacks = [node for _, node in graph.nodes() if node.kind is NodeKind.FUNCTION
                 and node.qualified_name.startswith("file::scope.ts::outer::callback_")]
    assert len(callbacks) == 1
    assert callbacks[0].source_text == "(): void => callbackWork()"
    assert calls(graph, callbacks[0].qualified_name) == {"call::callbackWork"}


def test_direct_iife_has_an_edge_but_passed_callback_does_not(tmp_path, extract):
    graph = parse(tmp_path, extract, "function run(): void {\n  (() => immediate())();\n  accept(() => deferred());\n}\n")
    callbacks = [node.qualified_name for _, node in graph.nodes() if node.kind is NodeKind.FUNCTION
                 and "::callback_" in node.qualified_name]
    assert len(callbacks) == 2
    immediate = next(name for name in callbacks if calls(graph, name) == {"call::immediate"})
    assert calls(graph, "file::scope.ts::run") == {immediate, "call::accept"}


def test_default_parameter_calls_belong_to_their_function(tmp_path, extract):
    graph = parse(tmp_path, extract, "function outer(): void { function inner(value = fallback()): void { work(); } }\n")
    assert calls(graph, "file::scope.ts::outer") == set()
    assert calls(graph, "file::scope.ts::outer::inner") == {"call::fallback", "call::work"}


def test_returned_function_call_does_not_invent_callback_execution(tmp_path, extract):
    graph = parse(tmp_path, extract, "function run(): void { (factory())(); }\n")
    assert calls(graph, "file::scope.ts::run") == {"call::factory"}
    owner = graph.find_by_qname("file::scope.ts::run")
    assert sum(edge.kind is EdgeKind.CALLS for _, edge in graph.out_neighbors(owner)) == 1


def test_unicode_callback_coordinates_and_source_are_exact(tmp_path, extract):
    source = 'function run(): void { const label = "café"; accept(() => work()); }'
    graph = parse(tmp_path, extract, source)
    callback = next(node for _, node in graph.nodes() if "::callback_" in node.qualified_name)
    expected_column = len(source[:source.index("() =>")].encode()) + 1
    assert callback.qualified_name == f"file::scope.ts::run::callback_1_{expected_column}"
    assert callback.source_text == "() => work()"
    assert calls(graph, callback.qualified_name) == {"call::work"}
    assert calls(graph, "file::scope.ts::run") == {"call::accept"}


def test_module_initializers_have_file_call_edges_without_leaking_function_bodies(tmp_path, extract):
    graph = parse(tmp_path, extract, "function factory(): void { deferred(); }\nconst value = factory();\nbootstrap();\n")
    assert calls(graph, "file::scope.ts") == {"call::factory", "call::bootstrap"}
    assert calls(graph, "file::scope.ts::factory") == {"call::deferred"}


def test_module_iife_and_object_method_have_separate_owners(tmp_path, extract):
    graph = parse(tmp_path, extract, "const value = (() => immediate())();\nconst object = {run(): void { deferred(); }};\n")
    immediate = next(node.qualified_name for _, node in graph.nodes()
                     if "::callback_" in node.qualified_name and calls(graph, node.qualified_name) == {"call::immediate"})
    assert calls(graph, "file::scope.ts") == {immediate}
    deferred = [node.qualified_name for _, node in graph.nodes()
                if "::callback_" in node.qualified_name and calls(graph, node.qualified_name) == {"call::deferred"}]
    assert len(deferred) == 1


def test_passing_a_module_callback_does_not_invent_an_invocation(tmp_path, extract):
    graph = parse(tmp_path, extract, "register(() => deferred());\n")
    assert calls(graph, "file::scope.ts") == {"call::register"}
    callback = next(node for _, node in graph.nodes() if "::callback_" in node.qualified_name)
    assert calls(graph, callback.qualified_name) == {"call::deferred"}


def test_module_walk_retains_type_declarations_without_runtime_calls(tmp_path, extract):
    graph = parse(tmp_path, extract, "export interface Task { run(): void; }\nexport type Callback = () => void;\nexport enum Mode { First, Second }\nbootstrap();\n")
    assert graph.node(graph.find_by_qname("file::scope.ts::Task")).kind is NodeKind.TRAIT
    assert graph.node(graph.find_by_qname("file::scope.ts::Callback")).kind is NodeKind.TYPE
    assert graph.node(graph.find_by_qname("file::scope.ts::Mode")).name == "Mode"
    assert calls(graph, "file::scope.ts") == {"call::bootstrap"}


def test_pipeline_preserves_resolved_module_initializer(tmp_path):
    from graphician.extraction.languages import LanguageRegistry
    from graphician.extraction.pipeline import ExtractionPipeline

    (tmp_path / "main.ts").write_text("function factory(): void { deferred(); }\nexport const client = factory();\n")
    graph = ExtractionPipeline(LanguageRegistry(), strict=True, workers=1).build(tmp_path)
    assert calls(graph, "file::main.ts") == {"file::main.ts::factory"}
    assert calls(graph, "file::main.ts::factory") == {"call::deferred"}


def test_adjacent_comments_are_searchable_without_changing_source_spans(tmp_path, extract):
    from graphician.analysis.search.content import content_search
    from graphician.persistence.store import GraphStore

    source = ("/** Preserve café credentials across realms. */\n"
              "// Rotate encryption keys before expiry.\n"
              "export const opaque = () => 1;\n"
              "export const unrelated = () => 2;\n")
    graph = parse(tmp_path, extract, source)
    wanted = graph.find_by_qname("file::scope.ts::opaque")
    node = graph.node(wanted)
    assert node.source_text == "() => 1"
    assert node.line_start == 3
    assert "café credentials" in node.properties["leading_comments"]
    assert "Rotate encryption" in node.properties["leading_comments"]
    other = graph.node(graph.find_by_qname("file::scope.ts::unrelated"))
    assert not other.properties.get("leading_comments")
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        restored = store.load_graph()
        assert content_search(restored, "rotate encryption keys")[0][0] == wanted


@pytest.mark.parametrize("prefix", [
    "// Distant documentation.\n\n",
    "const previous = 1; // Trailing documentation.\n",
])
def test_comments_separated_by_blank_lines_or_trailing_code_are_not_attached(tmp_path, extract, prefix):
    graph = parse(tmp_path, extract, prefix + "export function opaque() { return 1; }\n")
    node = graph.node(graph.find_by_qname("file::scope.ts::opaque"))
    assert not node.properties.get("leading_comments")


def test_class_method_comments_stay_with_the_method(tmp_path, extract):
    graph = parse(tmp_path, extract, "class Service {\n  /** Archive retention policy. */\n  run() {}\n  next() {}\n}\n")
    node = graph.node(graph.find_by_qname("file::scope.ts::Service::run"))
    assert "Archive retention" in node.properties["leading_comments"]
    other = graph.node(graph.find_by_qname("file::scope.ts::Service::next"))
    assert not other.properties.get("leading_comments")


def test_namespaces_own_initialization_and_nested_callable_bodies(tmp_path, extract):
    graph = parse(tmp_path, extract, "namespace API {\n  initialize();\n  export function run() { work(); }\n  export namespace Inner { export const run = () => nestedWork(); }\n}\nbootstrap();\n")
    assert calls(graph, "file::scope.ts") == {"call::bootstrap"}
    assert calls(graph, "file::scope.ts::API") == {"call::initialize"}
    assert calls(graph, "file::scope.ts::API::run") == {"call::work"}
    assert calls(graph, "file::scope.ts::API::Inner::run") == {"call::nestedWork"}
    for name in ("API", "API::Inner"):
        node = graph.node(graph.find_by_qname(f"file::scope.ts::{name}"))
        assert node.kind is NodeKind.MODULE
        assert node.properties["is_namespace"] is True
    assert graph.find_by_qname("file::scope.ts::run") is None


def test_dotted_namespace_creates_each_named_scope(tmp_path, extract):
    graph = parse(tmp_path, extract, "export namespace API.Inner { export function run() { work(); } }\n")
    assert calls(graph, "file::scope.ts::API::Inner::run") == {"call::work"}
    for parent, child in [("file::scope.ts", "file::scope.ts::API"),
                          ("file::scope.ts::API", "file::scope.ts::API::Inner")]:
        parent_id = graph.find_by_qname(parent)
        child_id = graph.find_by_qname(child)
        assert any(target == child_id and edge.kind is EdgeKind.DEFINES
                   for target, edge in graph.out_neighbors(parent_id))


def test_ambient_namespace_retains_signatures_without_runtime_calls(tmp_path, extract):
    graph = parse(tmp_path, extract, "declare namespace API { function run(): void; namespace Inner { function run(): void; } }\n")
    assert calls(graph, "file::scope.ts") == set()
    for name in ("API", "API::Inner"):
        namespace = graph.node(graph.find_by_qname(f"file::scope.ts::{name}"))
        assert namespace.properties["is_declaration"] is True
        function = graph.node(graph.find_by_qname(f"file::scope.ts::{name}::run"))
        assert function.properties["is_declaration"] is True
        assert calls(graph, function.qualified_name) == set()


def test_namespace_bindings_and_reassignments_do_not_leak_into_file_scope(tmp_path, extract):
    graph = parse(tmp_path, extract, "namespace API { const hidden = 1; let value = 2; value = 3; export function run() {} }\n")
    file = graph.node(graph.find_by_qname("file::scope.ts"))
    assert "API" in file.properties["local_bindings"]
    assert not {"hidden", "value", "run"} & set(file.properties["local_bindings"])
    assert "value" not in file.properties["reassigned_bindings"]
    namespace = graph.node(graph.find_by_qname("file::scope.ts::API"))
    assert {"hidden", "value", "run"} <= set(namespace.properties["local_bindings"])
    assert "value" in namespace.properties["reassigned_bindings"]


def test_external_module_declarations_do_not_create_flat_file_functions(tmp_path, extract):
    graph = parse(tmp_path, extract, 'declare module "external-package" { export function run(): void; }\n')
    assert graph.find_by_qname("file::scope.ts::run") is None
    assert calls(graph, "file::scope.ts") == set()


def test_declaration_file_namespace_is_ambient_without_declare_keyword(tmp_path, extract):
    path = tmp_path / "api.d.ts"
    path.write_text("export namespace API { function run(): void; }\n")
    graph = Graph()
    extract(path, graph, file_qn="file::api.d.ts", source_path=Path("api.d.ts"))
    node = graph.node(graph.find_by_qname("file::api.d.ts::API"))
    assert node.properties["is_declaration"] is True
    function = graph.node(graph.find_by_qname("file::api.d.ts::API::run"))
    assert function.properties["is_declaration"] is True
    assert calls(graph, function.qualified_name) == set()


@pytest.mark.parametrize("declaration,kind", [
    ("class API { run() { work(); } }", NodeKind.CLASS),
    ("function API() { work(); }", NodeKind.FUNCTION),
])
def test_namespace_augmentation_does_not_replace_runtime_declaration_kind(tmp_path, extract, declaration, kind):
    graph = parse(tmp_path, extract, declaration + "\nnamespace API { export function helper() { assist(); } }\n")
    node = graph.node(graph.find_by_qname("file::scope.ts::API"))
    assert node.kind is kind
    assert calls(graph, "file::scope.ts::API::helper") == {"call::assist"}


def test_dotted_namespace_intermediate_scopes_only_bind_the_next_namespace(tmp_path, extract):
    graph = parse(tmp_path, extract, "namespace API.Inner.Deep { const hidden = 1; export function run() {} }\n")
    for name, expected in [("API", ["Inner"]), ("API::Inner", ["Deep"])]:
        node = graph.node(graph.find_by_qname("file::scope.ts::" + name))
        assert node.properties["local_bindings"] == expected
        assert not node.properties["reassigned_bindings"]
    inner = graph.node(graph.find_by_qname("file::scope.ts::API::Inner"))
    assert inner.properties["exported_names"] == ["Inner"]
    deepest = graph.node(graph.find_by_qname("file::scope.ts::API::Inner::Deep"))
    assert {"hidden", "run"} <= set(deepest.properties["local_bindings"])


def test_method_overload_signatures_upgrade_to_the_executable_definition(tmp_path, extract):
    graph = parse(tmp_path, extract,
                  "class Service {\n  save(value: string): string;\n  save(value: number): number;\n"
                  "  save(value: string | number) { return helper(value); }\n}\n")
    node = graph.node(graph.find_by_qname("file::scope.ts::Service::save"))
    assert node.properties["is_declaration"] is False
    assert node.line_start == 4
    assert "helper(value)" in node.source_text
    assert calls(graph, node.qualified_name) == {"call::helper"}


def test_ambient_class_method_signatures_are_declarations_without_runtime_calls(tmp_path, extract):
    graph = parse(tmp_path, extract, "declare class Service { constructor(value: string); static save(): void; }\n")
    for name in ("constructor", "save"):
        node = graph.node(graph.find_by_qname("file::scope.ts::Service::" + name))
        assert node.kind is NodeKind.METHOD
        assert node.properties["is_declaration"] is True
        assert calls(graph, node.qualified_name) == set()


def test_abstract_class_retains_declarations_and_concrete_method_bodies(tmp_path, extract):
    graph = parse(tmp_path, extract,
                  "export abstract class Service<T> {\n"
                  "  abstract save(value: T): void;\n"
                  "  run(value: T) { helper(value); }\n}\n")
    class_id = graph.find_by_qname("file::scope.ts::Service")
    assert class_id is not None
    owner = graph.node(class_id)
    assert owner.kind is NodeKind.CLASS
    assert owner.properties["is_abstract"] is True
    declaration = graph.node(graph.find_by_qname("file::scope.ts::Service::save"))
    assert declaration.kind is NodeKind.METHOD
    assert declaration.properties["is_declaration"] is True
    assert declaration.properties["is_abstract"] is True
    assert calls(graph, declaration.qualified_name) == set()
    method = graph.node(graph.find_by_qname("file::scope.ts::Service::run"))
    assert method.properties["is_declaration"] is False
    assert method.properties["is_abstract"] is False
    assert calls(graph, method.qualified_name) == {"call::helper"}
    module = graph.node(graph.find_by_qname("file::scope.ts"))
    assert "Service" in module.properties["local_bindings"]
    assert "value" not in module.properties["local_bindings"]
    assert calls(graph, "file::scope.ts") == set()


def test_abstract_class_inside_namespace_keeps_its_lexical_owner(tmp_path, extract):
    graph = parse(tmp_path, extract, "namespace API { export abstract class Service { abstract save(): void; } }\n")
    owner = graph.node(graph.find_by_qname("file::scope.ts::API::Service"))
    assert owner.kind is NodeKind.CLASS
    assert owner.properties["is_abstract"] is True
    assert graph.find_by_qname("file::scope.ts::API::Service::save") is not None
    namespace = graph.node(graph.find_by_qname("file::scope.ts::API"))
    assert namespace.properties["local_bindings"] == ["Service"]


def test_typescript_heritage_erases_generic_arguments_and_preserves_qualified_names(tmp_path, extract):
    graph = parse(tmp_path, extract,
                  "abstract class Service<T> extends API.Base<T> implements API.Contract<T>, Other {}\n"
                  "interface Contract<T> extends API.Parent<T>, Other {}\n")
    for owner, expected in [
        ("Service", {(EdgeKind.INHERITS, "type::API.Base"),
                     (EdgeKind.IMPLEMENTS, "type::API.Contract"), (EdgeKind.IMPLEMENTS, "type::Other")}),
        ("Contract", {(EdgeKind.INHERITS, "type::API.Parent"), (EdgeKind.INHERITS, "type::Other")}),
    ]:
        owner_id = graph.find_by_qname("file::scope.ts::" + owner)
        assert owner_id is not None
        edges = {(edge.kind, graph.node(target).qualified_name) for target, edge in graph.out_neighbors(owner_id)
                 if edge.kind in {EdgeKind.INHERITS, EdgeKind.IMPLEMENTS}}
        assert edges == expected
        assert all(target != owner_id for target, edge in graph.out_neighbors(owner_id)
                   if edge.kind in {EdgeKind.INHERITS, EdgeKind.IMPLEMENTS})


def test_computed_class_base_does_not_invent_a_static_type_reference(tmp_path, extract):
    graph = parse(tmp_path, extract, "class Service extends makeBase() {}\n")
    owner = graph.find_by_qname("file::scope.ts::Service")
    assert not any(edge.kind is EdgeKind.INHERITS for _, edge in graph.out_neighbors(owner))


def test_typescript_supertype_resolution_uses_import_aliases(tmp_path, extract):
    from graphician.extraction.type_resolution import resolve_type_placeholders
    graph = Graph()
    for filename, source in [
        ("base.ts", "export class Base {}\nexport interface Contract {}\n"),
        ("other.ts", "export class Base {}\nexport interface Contract {}\n"),
        ("main.ts", "import {Base as Root, Contract as Shape} from './base';\nclass Child extends Root implements Shape {}\n"),
    ]:
        path = tmp_path / filename
        path.write_text(source)
        extract(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.ts::Child")
    targets = {(edge.kind, graph.node(target).qualified_name) for target, edge in graph.out_neighbors(owner)
               if edge.kind in {EdgeKind.INHERITS, EdgeKind.IMPLEMENTS}}
    assert targets == {(EdgeKind.INHERITS, "file::base.ts::Base"),
                       (EdgeKind.IMPLEMENTS, "file::base.ts::Contract")}


def test_typescript_heritage_does_not_guess_unimported_global_type(tmp_path, extract):
    from graphician.extraction.type_resolution import resolve_type_placeholders
    graph = Graph()
    for filename, source in [("other.ts", "export class Base {}"), ("main.ts", "class Child extends Base {}")]:
        path = tmp_path / filename
        path.write_text(source)
        extract(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.ts::Child")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.INHERITS}
    assert targets == {"type::Base"}


@pytest.mark.parametrize("statement,base", [
    ("import type {Contract as Shape} from './base';", "Shape"),
    ("import {type Contract as Shape} from './base';", "Shape"),
    ("import type * as Types from './base';", "Types.Contract"),
])
@pytest.mark.parametrize("declaration", ["class Child implements BASE {}", "interface Child extends BASE {}"])
@pytest.mark.parametrize("contract", ["export interface Contract {}", "export type Contract = {value: string};"])
def test_type_only_imports_resolve_only_type_heritage(tmp_path, extract, statement, base, declaration, contract):
    from graphician.extraction.type_resolution import resolve_type_placeholders
    graph = Graph()
    for filename, source in [
        ("base.ts", contract),
        ("other.ts", "export interface Contract {}"),
        ("main.ts", statement + "\n" + declaration.replace("BASE", base)),
    ]:
        path = tmp_path / filename
        path.write_text(source)
        extract(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    imports = [edge for _, _, _, edge in graph.edges() if edge.kind is EdgeKind.IMPORTS]
    assert len(imports) == 1
    assert imports[0].properties["imported_symbols"] == {}
    assert isinstance(imports[0].properties["type_imported_symbols"], dict)
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.ts::Child")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind in {EdgeKind.INHERITS, EdgeKind.IMPLEMENTS}}
    assert targets == {"file::base.ts::Contract"}


def test_class_extends_does_not_use_a_type_only_import(tmp_path, extract):
    from graphician.extraction.type_resolution import resolve_type_placeholders
    graph = Graph()
    for filename, source in [("base.ts", "export class Base {}"),
                             ("main.ts", "import type {Base as Root} from './base'; class Child extends Root {}")]:
        path = tmp_path / filename
        path.write_text(source)
        extract(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.ts::Child")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.INHERITS}
    assert targets == {"type::Root"}


@pytest.mark.parametrize("barrel,public", [
    ("export type {Contract as Shape} from './base';", "Shape"),
    ("export {type Contract as Shape} from './base';", "Shape"),
    ("export type * from './base';", "Contract"),
    ("export type * as Types from './base';", "Types.Contract"),
    ("import type {Contract} from './base'; export type {Contract as Shape};", "Shape"),
    ("interface Contract {} export type {Contract as Shape};", "Shape"),
])
def test_type_only_barrels_forward_heritage_without_runtime_exports(tmp_path, extract, barrel, public):
    from graphician.extraction.call_resolution import _resolve_call_placeholders_python
    from graphician.extraction.type_resolution import resolve_type_placeholders
    graph = Graph()
    imported, _, member = public.partition(".")
    main = (f"import type {{{imported}}} from './barrel';\nclass Child implements {public} {{}}\n"
            f"import {{{imported} as Runtime}} from './barrel'; function run() {{ Runtime{'.' + member if member else ''}(); }}")
    for filename, source in [("base.ts", "export interface Contract {}"), ("barrel.ts", barrel), ("main.ts", main)]:
        path = tmp_path / filename
        path.write_text(source)
        extract(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.ts::Child")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.IMPLEMENTS}
    expected_file = "barrel.ts" if barrel.startswith("interface") else "base.ts"
    assert targets == {"file::" + expected_file + "::Contract"}
    _resolve_call_placeholders_python(graph)
    assert calls(graph, "file::main.ts::run") == {"call::" + (member or "Runtime")}


@pytest.mark.parametrize("conflicting", [False, True])
def test_type_only_wildcard_cycles_preserve_ambiguity(tmp_path, extract, conflicting):
    from graphician.extraction.type_resolution import resolve_type_placeholders
    graph = Graph()
    sources = [("base.ts", "export interface Contract {}"),
               ("other.ts", "export interface Contract {}"),
               ("a.ts", "export type * from './b'; export type * from './base';"),
               ("b.ts", "export type * from './a';" + ("export type * from './other';" if conflicting else "")),
               ("main.ts", "import type {Contract} from './a'; class Child implements Contract {}")]
    for filename, source in sources:
        path = tmp_path / filename
        path.write_text(source)
        extract(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    resolve_type_placeholders(graph)
    owner = graph.find_by_qname("file::main.ts::Child")
    targets = {graph.node(target).qualified_name for target, edge in graph.out_neighbors(owner)
               if edge.kind is EdgeKind.IMPLEMENTS}
    assert targets == ({"type::Contract"} if conflicting else {"file::base.ts::Contract"})


@pytest.mark.parametrize("declaration,suffix,expected", [
    ("export class Service { save() { helper(); } }", "Service", "class Service { save() { helper(); } }"),
    ("export class Service { save() { helper(); } }", "Service::save", "save() { helper(); }"),
    ("export function build() { helper(); }", "build", "function build() { helper(); }"),
    ("export interface Options { value: string; }", "Options", "interface Options { value: string; }"),
    ("export type Options = {value: string};", "Options", "type Options = {value: string};"),
    ("export enum Mode { First, Second }", "Mode", "enum Mode { First, Second }"),
])
def test_symbol_source_excludes_other_statements_on_the_same_line(tmp_path, extract, declaration, suffix, expected):
    graph = parse(tmp_path, extract, "before(); " + declaration + " after();\n")
    node = graph.node(graph.find_by_qname("file::scope.ts::" + suffix))
    assert node.source_text == expected


def test_exact_source_span_keeps_utf8_safe_cap(tmp_path, extract):
    declaration = 'function build() { const label = "' + "é" * 6000 + '"; }'
    graph = parse(tmp_path, extract, "before(); " + declaration + " after();\n")
    node = graph.node(graph.find_by_qname("file::scope.ts::build"))
    assert node.source_text == declaration.encode()[:10_000].decode(errors="ignore")


def test_exact_source_span_preserves_crlf_line_endings(tmp_path, extract):
    declaration = "class Service {\r\n  save() {\r\n    helper();\r\n  }\r\n}"
    graph = parse(tmp_path, extract, "before(); " + declaration + " after();\r\n")
    owner = graph.node(graph.find_by_qname("file::scope.ts::Service"))
    assert owner.source_text == declaration
    method = graph.node(graph.find_by_qname("file::scope.ts::Service::save"))
    assert method.source_text == "save() {\r\n    helper();\r\n  }"


def test_synthetic_base_type_does_not_claim_the_importing_source_file(tmp_path, extract):
    graph = parse(tmp_path, extract, "class Service extends ExternalBase {}")
    placeholder = graph.node(graph.find_by_qname("type::ExternalBase"))
    assert placeholder.source_uri in (None, ".")
    assert placeholder.source_text in (None, "")


@pytest.mark.parametrize("body,suffix,expected", [
    ("const task = () => this.save();", "task", "file::scope.ts::Service::save"),
    ("const outer = () => { const task = () => this.save(); };", "outer::task", "file::scope.ts::Service::save"),
    ("function outer() { const task = () => this.save(); }", "outer::task", "call::save"),
])
def test_arrow_this_follows_lexical_method_scope_and_regular_function_boundaries(tmp_path, extract, body, suffix, expected):
    from graphician.extraction.call_resolution import _resolve_call_placeholders_python
    graph = parse(tmp_path, extract, "class Service { save() {} run() { " + body + " } }\nclass Other { save() {} }")
    _resolve_call_placeholders_python(graph)
    assert calls(graph, "file::scope.ts::Service::run::" + suffix) == {expected}


@pytest.mark.parametrize("physical,logical", [("View.tsx", "View.tsx"), ("staged.tmp", "View.tsx"), ("View.jsx", "View.jsx")])
def test_tsx_grammar_preserves_component_and_deferred_attribute_callback(tmp_path, extract, physical, logical):
    source = ('export const View = () => <section title="café">'
              '<Button onClick={() => perform()}>{label()}</Button></section>;\n')
    path = tmp_path / physical
    path.write_bytes(source.encode())
    graph = Graph()
    root = "file::" + logical
    extract(path, graph, file_qn=root, source_path=Path(logical))
    assert graph.find_by_qname(root + "::View") is not None
    assert calls(graph, root + "::View") == {"call::label"}
    callbacks = [node for _, node in graph.nodes() if node.qualified_name.startswith(root + "::View::callback_")]
    assert len(callbacks) == 1
    assert callbacks[0].source_text == "() => perform()"
    assert calls(graph, callbacks[0].qualified_name) == {"call::perform"}
    assert calls(graph, root) == set()
