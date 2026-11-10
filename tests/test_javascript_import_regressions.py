"""Imported JS symbols resolve through their module and lexical binding evidence."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph
from graphician.extraction.call_resolution import (
    _resolve_call_placeholders_native,
    _resolve_call_placeholders_python,
)
from graphician.extraction.languages.parsers.javascript import extract_file
from graphician.extraction.library_stubs import resolve_library_stubs
from graphician.persistence.store import GraphStore


@pytest.fixture(params=["python", "native"])
def backend(request):
    if request.param == "native":
        if not HAS_RUST:
            pytest.skip("native extension is unavailable")
        from graphician._extract.extractors import extract_javascript_file

        return extract_javascript_file, _resolve_call_placeholders_native
    return extract_file, _resolve_call_placeholders_python


def modules(tmp_path, extract, sources):
    graph = Graph()
    for name, text in sources.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        extract(path, graph, file_qn=f"file::{name}", source_path=Path(name))
    return graph


def targets(graph, caller):
    source = graph.find_by_qname(caller)
    assert source is not None
    return {graph.node(dst).qualified_name for dst, edge in graph.out_neighbors(source)
            if edge.kind is EdgeKind.CALLS}


@pytest.mark.parametrize("statement,exporter,target", [
    ("const persist = require('./storage').save;", "exports.save = function() {};", "exports::save"),
    ("const {save: persist} = require('./storage');", "exports.save = function() {};", "exports::save"),
    ("import {save as persist} from './storage.js';", "export function save() {}", "save"),
    ("import {save as persist} from './storage.js';", "export const save = () => {};", "save"),
    ("const persist = require('./storage');", "module.exports = function save() {};", "module::exports"),
    ("import persist from './storage.js';", "export default function save() {}", "save"),
])
def test_static_imports_resolve_the_exported_symbol(tmp_path, backend, statement, exporter, target):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": statement + "\nfunction run() { persist(); }",
        "storage.js": exporter,
        "other.js": "exports.save = function() {};",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {f"file::storage.js::{target}"}


@pytest.mark.parametrize("statement,exporter,target", [
    ("const storage = require('./storage');", "exports.save = function() {};", "exports::save"),
    ("import * as storage from './storage.js';", "export function save() {}", "save"),
])
def test_namespace_imports_resolve_public_members(tmp_path, backend, statement, exporter, target):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": statement + "\nfunction run() { storage.save(); }",
        "storage.js": exporter,
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {f"file::storage.js::{target}"}


@pytest.mark.parametrize("statement,call", [
    ("const resolve = require('node:path').resolve;", "resolve()"),
    ("import {resolve as lookup} from 'node:path';", "lookup()"),
    ("const resolve = require('external-package').resolve;", "resolve()"),
])
def test_external_imports_do_not_retarget_project_definitions(tmp_path, backend, statement, call):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": statement + f"\nfunction run() {{ {call}; }}",
        "other.js": "exports.resolve = function() {};",
    })
    resolve(graph)
    assert all(name.startswith("call::") for name in targets(graph, "file::main.js::run"))


def test_parameters_shadow_outer_imports(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {save as persist} from './storage.js';\nfunction run(persist) { persist(); }",
        "storage.js": "export function save() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::persist"}


def test_function_local_require_aliases_do_not_leak_between_scopes(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "function one() { const persist = require('./one').save; persist(); }\n"
                   "function two() { const persist = require('./two').save; persist(); }",
        "one.js": "exports.save = function() {};",
        "two.js": "exports.save = function() {};",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::one") == {"file::one.js::exports::save"}
    assert targets(graph, "file::main.js::two") == {"file::two.js::exports::save"}


@pytest.mark.parametrize("statement,call", [
    ("import {save} from './storage.js';", "save()"),
    ("import * as storage from './storage.js';", "storage.save()"),
])
def test_private_module_functions_are_not_public_import_targets(tmp_path, backend, statement, call):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": statement + f"\nfunction run() {{ {call}; }}",
        "storage.js": "function save() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::save"}


def test_default_arrow_export_is_a_callable_import(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import persist from './storage.js';\nfunction run() { persist(); }",
        "storage.js": "export default () => 1;",
    })
    resolve(graph)
    exported = {node.qualified_name for _, node in graph.nodes()
                if node.source_uri == "storage.js" and "default" in node.properties.get("exported_names", [])}
    assert len(exported) == 1
    assert targets(graph, "file::main.js::run") == exported


def test_import_evidence_survives_database_round_trip(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "const {save: persist} = require('./storage');\nfunction run() { persist(); }",
        "storage.js": "exports.save = function() {};",
    })
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        graph = store.load_graph()
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"file::storage.js::exports::save"}


def test_reassigned_import_alias_does_not_keep_a_stale_module_target(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "var persist = require('./storage').save;\npersist = replacement;\nfunction run() { persist(); }",
        "storage.js": "exports.save = function() {};",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::persist"}


def test_shadowed_require_is_not_treated_as_a_module_loader(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "function run(require) { const persist = require('./storage').save; persist(); }",
        "storage.js": "exports.save = function() {};",
    })
    assert not any(edge.kind is EdgeKind.IMPORTS for _, _, _, edge in graph.edges())
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::require", "call::persist"}


@pytest.mark.parametrize("statement,receiver", [
    ("import {Store as S} from './storage.js';", "S"),
    ("import S from './storage.js';", "S"),
    ("import * as storage from './storage.js';", "storage.Store"),
])
def test_exported_class_aliases_resolve_methods(tmp_path, backend, statement, receiver):
    extract, resolve = backend
    declaration = "export default class Store" if "import S from" in statement else "export class Store"
    graph = modules(tmp_path, extract, {
        "main.js": statement + f"\nfunction run() {{ {receiver}.save(); }}",
        "storage.js": declaration + " { static save() {} }",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"file::storage.js::Store::save"}


def test_imports_do_not_claim_definition_locations_in_the_caller(tmp_path, backend):
    extract, _ = backend
    graph = modules(tmp_path, extract, {"main.js": "const storage = require('./storage');"})
    node = graph.node(graph.find_by_qname("module::./storage"))
    assert node.source_uri in (None, ".")
    assert not node.source_text


def test_merging_file_fragments_keeps_each_import_alias(tmp_path, backend):
    extract, resolve = backend
    fragment = modules(tmp_path, extract, {
        "main.js": "const one = require('./storage').first;\n"
                   "const two = require('./storage').second;\nfunction run() { one(); two(); }",
        "storage.js": "exports.first = function() {};\nexports.second = function() {};",
    })
    graph = Graph()
    graph.merge(fragment)
    graph.merge(fragment)
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {
        "file::storage.js::exports::first", "file::storage.js::exports::second",
    }


@pytest.mark.parametrize("module,original", [("node:path", "resolve"), ("node:querystring", "parse")])
def test_external_stubs_keep_import_identity_instead_of_guessing_a_library_type(tmp_path, backend, module, original):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": f"const operation = require('{module}').{original};\nfunction run() {{ operation(); }}",
    })
    resolve(graph)
    resolve_library_stubs(graph)
    assert targets(graph, "file::main.js::run") == {f"stub::import::{module}::{original}"}


def test_import_stubs_cannot_become_global_project_candidates_on_a_later_pass(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "const operation = require('node:path').resolve;\nfunction run() { operation(); }",
    })
    resolve(graph)
    resolve_library_stubs(graph)
    path = tmp_path / "other.js"
    path.write_text("function run() { resolve(); }")
    extract(path, graph, file_qn="file::other.js", source_path=Path("other.js"))
    assert resolve(graph) == 0
    assert targets(graph, "file::other.js::run") == {"call::resolve"}


@pytest.mark.parametrize("barrel,expected", [
    ("export {save as persist} from './storage.js';", "file::storage.js::save"),
    ("export * from './storage.js';", "file::storage.js::persist"),
    ("export * from './storage.js'; export * from './other.js';", None),
    ("export * from './other.js'; export {save as persist} from './storage.js';", "file::storage.js::save"),
    ("export {persist} from './loop.js';", None),
])
def test_export_forwarding_conflicts_and_cycles(tmp_path, backend, barrel, expected):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {persist} from './index.js'; function run() { persist(); }",
        "index.js": barrel,
        "storage.js": "export function save() {} export function persist() {}",
        "other.js": "export function persist() {}",
        "loop.js": "export {persist} from './index.js';",
    })
    resolve(graph)
    actual = targets(graph, "file::main.js::run")
    assert actual == ({expected} if expected else {"call::persist"})


def test_wildcard_export_excludes_default(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import persist from './index.js'; function run() { persist(); }",
        "index.js": "export * from './storage.js';",
        "storage.js": "export default function persist() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::persist"}


@pytest.mark.parametrize("barrel,importer,expected", [
    ("import {save as local} from './storage.js'; export {local as persist};", "{persist}", "save"),
    ("function local() {} export {local as persist};", "{persist}", "local"),
    ("import {save as local} from './storage.js'; export default local;", "persist", "save"),
    ("export {default as persist} from './storage.js';", "{persist}", "save"),
    ("import {save as local} from './storage.js'; export {local as spare}; export {local as persist};", "{persist}", "save"),
])
def test_local_and_default_export_forwarding(tmp_path, backend, barrel, importer, expected):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": f"import {importer} from './index.js'; function run() {{ persist(); }}",
        "index.js": barrel,
        "storage.js": "export default function save() {} export {save};",
    })
    resolve(graph)
    owner = "index.js" if expected == "local" else "storage.js"
    assert targets(graph, "file::main.js::run") == {f"file::{owner}::{expected}"}


def test_reexport_metadata_is_not_a_local_import_binding(tmp_path, backend):
    extract, _ = backend
    graph = modules(tmp_path, extract, {"index.js": "export {save as persist} from './storage.js';"})
    edges = [edge for _, _, _, edge in graph.edges() if edge.kind is EdgeKind.IMPORTS]
    assert len(edges) == 1
    assert edges[0].properties.get("imported_symbols", {}) == {}
    assert edges[0].properties["reexported_symbols"] == {"persist": "save"}


def test_wildcard_cycle_preserves_reachable_exit(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {persist} from './index.js'; function run() { persist(); }",
        "index.js": "export * from './loop.js'; export * from './storage.js';",
        "loop.js": "export * from './index.js';",
        "storage.js": "export function persist() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"file::storage.js::persist"}


def test_reassigned_export_binding_does_not_retarget_original_import(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {persist} from './index.js'; function run() { persist(); }",
        "index.js": "import {save as local} from './storage.js'; local = unknown; export {local as persist};",
        "storage.js": "export function save() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::persist"}


def test_same_binding_through_two_wildcard_paths_is_not_ambiguous(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {persist} from './index.js'; function run() { persist(); }",
        "index.js": "export * from './left.js'; export * from './right.js';",
        "left.js": "import {save} from './storage.js'; export {save as persist};",
        "right.js": "export {save as persist} from './storage.js';",
        "storage.js": "export function save() {}",
    })
    with GraphStore(tmp_path / "graph.db") as store:
        store.save_graph(graph)
        graph = store.load_graph()
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"file::storage.js::save"}


@pytest.mark.parametrize("barrel,statement,call", [
    ("export * as storage from './storage.js';", "import {storage} from './index.js';", "storage.save()"),
    ("export * as storage from './storage.js';", "import * as api from './index.js';", "api.storage.save()"),
    ("import * as local from './storage.js'; export {local as storage};", "import {storage as alias} from './index.js';", "alias.save()"),
    ("export {storage} from './bridge.js';", "import {storage} from './index.js';", "storage.save()"),
])
def test_forwarded_namespace_members(tmp_path, backend, barrel, statement, call):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": statement + f" function run() {{ {call}; }}",
        "index.js": barrel,
        "bridge.js": "export * as storage from './storage.js';",
        "storage.js": "export function save() {}",
        "other.js": "export function save() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"file::storage.js::save"}


def test_namespace_export_is_not_itself_callable(tmp_path, backend):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {storage} from './index.js'; function run() { storage(); }",
        "index.js": "export * as storage from './storage.js';",
        "storage.js": "export default function storage() {}",
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"call::storage"}


@pytest.mark.parametrize("definition", [
    "export default function() { work(); }",
    "export default () => work();",
    "export default function*() { work(); }",
])
def test_anonymous_default_callable_is_reachable_through_barrel(tmp_path, backend, definition):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {persist} from './index.js'; function run() { persist(); }",
        "index.js": "export {default as persist} from './storage.js';",
        "storage.js": definition,
    })
    resolve(graph)
    assert targets(graph, "file::main.js::run") == {"file::storage.js::callback_1_16"}
    assert targets(graph, "file::storage.js::callback_1_16") == {"call::work"}


@pytest.mark.parametrize("barrel", [False, True])
def test_imported_class_identity_excludes_same_named_classes(tmp_path, backend, barrel):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {Store as S} from './index.js'; function run() { S.save(); }",
        "index.js": ("export {Store} from './storage.js';" if barrel else "export class Store { static save() {} }"),
        "storage.js": "export class Store { static save() {} }",
        "other.js": "export class Store { static save() {} }",
    })
    resolve(graph)
    owner = "storage.js" if barrel else "index.js"
    assert targets(graph, "file::main.js::run") == {f"file::{owner}::Store::save"}


@pytest.mark.parametrize("base,override", [("local", False), ("imported", False), ("imported", True)])
def test_imported_class_inherits_by_module_identity(tmp_path, backend, base, override):
    extract, resolve = backend
    parent = ("class Base { static save() {} }" if base == "local"
              else "import {Base} from './base.js';")
    graph = modules(tmp_path, extract, {
        "main.js": "import {Store as S} from './index.js'; function run() { S.save(); }",
        "index.js": "export {Store} from './storage.js';",
        "storage.js": parent + " export class Store extends Base {" + ("static save() {}" if override else "") + "}",
        "base.js": "export class Base { static save() {} }",
        "other.js": "export class Base { static save() {} } export class Store { static save() {} }",
    })
    resolve(graph)
    owner = "storage.js::Store" if override else ("storage.js::Base" if base == "local" else "base.js::Base")
    assert targets(graph, "file::main.js::run") == {f"file::{owner}::save"}


@pytest.mark.parametrize("base", ["api.Base", "Missing", "Cycle"])
def test_class_inheritance_uses_namespace_bindings_and_terminates_cycles(tmp_path, backend, base):
    extract, resolve = backend
    graph = modules(tmp_path, extract, {
        "main.js": "import {Store as S} from './storage.js'; function run() { S.save(); }",
        "storage.js": "import * as api from './base.js'; export class Store extends " + base + " {} class Cycle extends Store {}",
        "base.js": "export class Base { static save() {} }",
        "other.js": "export class Missing { static save() {} } export class Cycle { static save() {} }",
    })
    resolve(graph)
    expected = "file::base.js::Base::save" if base == "api.Base" else "call::save"
    assert targets(graph, "file::main.js::run") == {expected}
