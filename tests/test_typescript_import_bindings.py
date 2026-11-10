"""TypeScript value bindings identify imported implementations in both backends."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    _resolve_call_placeholders_python,
)
from graphician.extraction.languages.parsers.typescript import extract_file


@pytest.fixture(params=["python", "native"])
def backend(request):
    if request.param == "native":
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.extractors import extract_typescript_file
        return extract_typescript_file, _resolve_call_placeholders_native
    return extract_file, _resolve_call_placeholders_python


def modules(tmp_path, backend, sources):
    graph = Graph()
    for name, source in sources.items():
        path = tmp_path / name
        path.write_text(source)
        backend[0](path, graph, file_qn="file::" + name, source_path=Path(name))
    return graph


def targets(graph):
    owner = graph.find_by_qname("file::main.ts::run")
    return {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.CALLS}


@pytest.mark.parametrize("statement,call,exporter", [
    ("import {save as persist} from './storage.js';", "persist()", "export function save(): void {}"),
    ("import persist from './storage';", "persist()", "export default function save(): void {}"),
    ("import * as storage from './storage';", "storage.save()", "export function save(): void {}"),
])
def test_value_imports_resolve_exported_definitions(tmp_path, backend, statement, call, exporter):
    graph = modules(tmp_path, backend, {"main.ts": statement + f" function run(): void {{ {call}; }}",
                                         "storage.ts": exporter, "other.ts": "export function save(): void {}"})
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::save"}


@pytest.mark.parametrize("barrel", ["export {save as persist} from './storage';",
                                     "import {save} from './storage'; export {save as persist};"])
def test_barrel_exports_follow_local_and_forwarded_aliases(tmp_path, backend, barrel):
    graph = modules(tmp_path, backend, {"main.ts": "import {persist} from './index'; function run(): void { persist(); }",
                                         "index.ts": barrel, "storage.ts": "export function save(): void {}"})
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::save"}


@pytest.mark.parametrize("statement", ["import type {save} from './storage';",
                                        "import {type save} from './storage';"])
def test_type_only_imports_cannot_become_runtime_calls(tmp_path, backend, statement):
    graph = modules(tmp_path, backend, {"main.ts": statement + " function run(): void { save(); }",
                                         "storage.ts": "export function save(): void {}"})
    backend[1](graph)
    assert targets(graph) == {"call::save"}


def test_typed_parameter_shadows_imported_function(tmp_path, backend):
    graph = modules(tmp_path, backend, {"main.ts": "import {save} from './storage'; function run(save: () => void): void { save(); }",
                                         "storage.ts": "export function save(): void {}"})
    backend[1](graph)
    assert targets(graph) == {"call::save"}


@pytest.mark.parametrize("declaration", ["export const save = (): void => {};",
                                          "export const save = function(): void {};",
                                          "export var save = (): void => {};"])
def test_exported_callable_variables_are_importable(tmp_path, backend, declaration):
    graph = modules(tmp_path, backend, {"main.ts": "import {save} from './storage'; function run(): void { save(); }",
                                         "storage.ts": declaration})
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::save"}


def test_arrow_expression_body_retains_private_call(tmp_path, backend):
    graph = modules(tmp_path, backend, {"main.ts": "import {save} from './storage'; function run(): void { save(); }",
                                         "storage.ts": "function _helper(): void {} export const save = (): void => _helper();"})
    backend[1](graph)
    owner = graph.find_by_qname("file::storage.ts::save")
    assert {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(owner)
            if edge.kind is EdgeKind.CALLS} == {"file::storage.ts::_helper"}


@pytest.mark.parametrize("barrel", ["export type {save} from './storage';", "export {type save} from './storage';"])
def test_type_only_reexports_do_not_forward_runtime_values(tmp_path, backend, barrel):
    graph = modules(tmp_path, backend, {"main.ts": "import {save} from './index'; function run(): void { save(); }",
                                         "index.ts": barrel, "storage.ts": "export function save(): void {}"})
    backend[1](graph)
    assert targets(graph) == {"call::save"}


def test_mixed_type_and_value_imports_keep_only_runtime_bindings(tmp_path, backend):
    graph = modules(tmp_path, backend, {"main.ts": "import {type Item, save} from './storage'; function run(): void { save(); Item(); }",
                                         "storage.ts": "export function Item(): void {} export function save(): void {}"})
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::save", "call::Item"}


@pytest.mark.parametrize("exporter", ["export default function(): void {};", "export default (): void => {};"])
def test_anonymous_default_callable_is_importable(tmp_path, backend, exporter):
    graph = modules(tmp_path, backend, {"main.ts": "import persist from './storage'; function run(): void { persist(); }",
                                         "storage.ts": exporter})
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::callback_1_16"}


def test_namespace_local_function_calls_use_their_own_scope(tmp_path, backend):
    graph = modules(tmp_path, backend, {"main.ts": "namespace API { export function run() { helper(); } function helper() {} }\nnamespace Other { function helper() {} }"})
    backend[1](graph)
    caller = graph.find_by_qname("file::main.ts::API::run")
    assert {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(caller)
            if edge.kind is EdgeKind.CALLS} == {"file::main.ts::API::helper"}


@pytest.mark.parametrize("imported", [False, True])
@pytest.mark.parametrize("exported", [False, True])
def test_namespace_member_calls_require_exported_members(tmp_path, backend, imported, exported):
    namespace = f"export namespace API {{ {'export ' if exported else ''}function save() {{}} }}"
    source = "import {API} from './storage';" if imported else namespace
    sources = {"main.ts": source + " function run() { API.save(); }"}
    if imported:
        sources["storage.ts"] = namespace
    graph = modules(tmp_path, backend, sources)
    backend[1](graph)
    expected = ("file::storage.ts::API::save" if imported else "file::main.ts::API::save") if exported else "call::save"
    assert targets(graph) == {expected}


@pytest.mark.parametrize("exported_inner", [False, True])
def test_nested_namespace_access_checks_each_export_boundary(tmp_path, backend, exported_inner):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {API} from './storage'; function run() { API.Inner.save(); }",
        "storage.ts": "export namespace API { " + ("export " if exported_inner else "")
        + "namespace Inner { export function save() {} } }",
    })
    backend[1](graph)
    expected = "file::storage.ts::API::Inner::save" if exported_inner else "call::save"
    assert targets(graph) == {expected}


def test_namespace_parameter_shadowing_blocks_static_namespace_resolution(tmp_path, backend):
    graph = modules(tmp_path, backend, {"main.ts": "namespace API { export function save() {} } function run(API: unknown) { API.save(); }"})
    backend[1](graph)
    assert targets(graph) == {"call::save"}


def test_namespace_member_is_resolved_through_named_barrel_alias(tmp_path, backend):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {Service} from './barrel'; function run() { Service.save(); }",
        "barrel.ts": "export {API as Service} from './storage';",
        "storage.ts": "export namespace API { export function save() {} }",
    })
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::API::save"}


def test_namespace_exported_through_a_local_alias_resolves_members(tmp_path, backend):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {Service} from './storage'; function run() { Service.save(); }",
        "storage.ts": "namespace API { export function save() {} } export {API as Service};",
    })
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::API::save"}


@pytest.mark.parametrize("explicit_exports", [False, True])
def test_ambient_namespace_implicit_exports_respect_explicit_export_lists(tmp_path, backend, explicit_exports):
    graph = modules(tmp_path, backend, {
        "main.ts": "declare namespace API { function save(): void; "
        + ("export {};" if explicit_exports else "") + "} function run() { API.save(); }",
    })
    backend[1](graph)
    assert targets(graph) == ({"call::save"} if explicit_exports else {"file::main.ts::API::save"})


def test_exported_ambient_namespace_can_be_imported(tmp_path, backend):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {API} from './storage'; function run() { API.save(); }",
        "storage.ts": "export declare namespace API { function save(): void; }",
    })
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::API::save"}


@pytest.mark.parametrize("published", ["save", "save as persist"])
def test_ambient_namespace_explicit_exports_identify_public_members(tmp_path, backend, published):
    public = "persist" if " as " in published else "save"
    graph = modules(tmp_path, backend, {
        "main.ts": "declare namespace API { function save(): void; function hidden(): void; export {"
        + published + "}; } function run() { API." + public + "(); API.hidden(); }",
    })
    backend[1](graph)
    assert targets(graph) == {"file::main.ts::API::save", "call::hidden"}


@pytest.mark.parametrize("specifier", ["./storage", "./storage.js"])
def test_relative_imports_can_resolve_ambient_declaration_files(tmp_path, backend, specifier):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {save} from '" + specifier + "'; function run() { save(); }",
        "storage.d.ts": "export declare function save(): void;",
    })
    backend[1](graph)
    assert targets(graph) == {"file::storage.d.ts::save"}


def test_runtime_implementation_takes_precedence_over_declaration_fallback(tmp_path, backend):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {save} from './storage'; function run() { save(); }",
        "storage.ts": "export function save() {}",
        "storage.d.ts": "export declare function save(): void;",
    })
    backend[1](graph)
    assert targets(graph) == {"file::storage.ts::save"}


@pytest.mark.parametrize("publication,expected", [
    ("import type {Options} from './types';", "file::storage.d.ts::save"),
    ("export {};", "call::save"),
    ("", "call::save"),  # A global declaration script is not an ES module.
])
def test_declaration_module_implicit_exports_require_module_context(tmp_path, backend, publication, expected):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {save} from './storage'; function run() { save(); }",
        "storage.d.ts": publication + " declare function save(): void;",
        "types.ts": "export interface Options {}",
    })
    backend[1](graph)
    assert targets(graph) == {expected}


def test_dotted_local_namespace_implicitly_exports_inner_namespace(tmp_path, backend):
    graph = modules(tmp_path, backend, {"main.ts":
        "namespace API.Inner { export function save() {} } function run() { API.Inner.save(); }"})
    backend[1](graph)
    assert targets(graph) == {"file::main.ts::API::Inner::save"}


@pytest.mark.parametrize("implementation_has_method", [False, True])
def test_partial_method_records_cannot_bypass_implementation_precedence(tmp_path, backend, implementation_has_method):
    from graphician.core import Node, NodeKind

    method = "static save() {}" if implementation_has_method else "static other() {}"
    graph = modules(tmp_path, backend, {
        "main.ts": "import {Service} from './storage'; function run() { Service.save(); }",
        "storage.ts": "export class Service { " + method + " }",
        "storage.d.ts": "export declare class Service { static save(): void; }",
    })
    # Partial/compiler-enriched graphs may carry a declaration method even
    # when the syntax extractor only retained the enclosing ambient class.
    graph.add_node(Node.new(NodeKind.METHOD, "file::storage.d.ts::Service::save")
                   .with_source("storage.d.ts", 1, 1).with_property("is_declaration", True))
    backend[1](graph)
    expected = "file::storage.ts::Service::save" if implementation_has_method else "call::save"
    assert targets(graph) == {expected}


def test_static_method_can_resolve_declaration_file_fallback(tmp_path, backend):
    graph = modules(tmp_path, backend, {
        "main.ts": "import {Service} from './storage'; function run() { Service.save(); }",
        "storage.d.ts": "export declare class Service { static save(): void; }",
    })
    backend[1](graph)
    assert targets(graph) == {"file::storage.d.ts::Service::save"}
