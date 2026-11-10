"""Supertype identities follow each source scope, including shared placeholders."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Edge, EdgeKind, Graph
from graphician.extraction import type_resolution
from graphician.extraction.languages.parsers.javascript import extract_file


@pytest.fixture(params=["python", "native"])
def resolve(request, monkeypatch):
    if request.param == "python":
        return type_resolution._resolve_type_placeholders_python
    if not HAS_RUST:
        pytest.skip("native extension unavailable")
    def fail(_graph):
        raise AssertionError("native resolution must not silently fall back")
    monkeypatch.setattr(type_resolution, "_resolve_type_placeholders_python", fail)
    return type_resolution.resolve_type_placeholders


def build(tmp_path, sources):
    graph = Graph()
    for name, text in sources.items():
        path = tmp_path / name
        path.write_text(text)
        extract_file(path, graph, file_qn="file::" + name, source_path=Path(name))
    return graph


def bases(graph, owner):
    source = graph.find_by_qname(owner)
    return {graph.node(target).qualified_name for target, edge in graph.out_neighbors(source)
            if edge.kind is EdgeKind.INHERITS}


def test_shared_placeholder_resolves_per_importing_source(tmp_path, resolve):
    graph = build(tmp_path, {
        "one.js": "import {Base} from './a.js'; class One extends Base {}",
        "two.js": "import {Base} from './b.js'; class Two extends Base {}",
        "a.js": "export class Base {}",
        "b.js": "export class Base {}",
    })
    assert resolve(graph) == 2
    assert bases(graph, "file::one.js::One") == {"file::a.js::Base"}
    assert bases(graph, "file::two.js::Two") == {"file::b.js::Base"}
    assert resolve(graph) == 0


@pytest.mark.parametrize("binding", ["", "import {Base} from 'external';"])
def test_unique_project_name_does_not_prove_supertype_identity(tmp_path, resolve, binding):
    graph = build(tmp_path, {
        "main.js": binding + " class Child extends Base {}",
        "other.js": "export class Base {}",
    })
    assert resolve(graph) == 0
    assert bases(graph, "file::main.js::Child") == {"type::Base"}


def test_supertype_reexport_alias_and_edge_evidence_survive(tmp_path, resolve):
    graph = build(tmp_path, {
        "main.js": "import * as api from './index.js'; class Child extends api.Public {}",
        "index.js": "export {Base as Public} from './base.js';",
        "base.js": "export class Base {}",
        "other.js": "export class Base {}",
    })
    for _, _, _, edge in graph.edges():
        if edge.kind is EdgeKind.INHERITS:
            edge.confidence = Edge.inferred(EdgeKind.INHERITS, 0.6).confidence
            edge.properties["origin"] = "regression"
    assert resolve(graph) == 1
    assert bases(graph, "file::main.js::Child") == {"file::base.js::Base"}
    edge = next(edge for _, _, _, edge in graph.edges() if edge.kind is EdgeKind.INHERITS)
    assert edge.properties == {"origin": "regression"}
    assert edge.confidence == Edge.inferred(EdgeKind.INHERITS, 0.6).confidence


def test_full_build_preserves_distinct_imported_supertypes(tmp_path):
    from graphician.extraction.languages import LanguageRegistry
    from graphician.extraction.pipeline import ExtractionPipeline

    build(tmp_path, {
        "one.js": "import {Base} from './a.js'; export class One extends Base {}",
        "two.js": "import {Base} from './b.js'; export class Two extends Base {}",
        "a.js": "export class Base { static save() {} }",
        "b.js": "export class Base { static save() {} }",
        "main.js": "import {One} from './one.js'; function run() { One.save(); }",
    })
    graph = ExtractionPipeline(LanguageRegistry(), strict=True, workers=1).build(tmp_path)
    assert bases(graph, "file::one.js::One") == {"file::a.js::Base"}
    assert bases(graph, "file::two.js::Two") == {"file::b.js::Base"}
    caller = graph.find_by_qname("file::main.js::run")
    assert {graph.node(target).qualified_name for target, edge in graph.out_neighbors(caller)
            if edge.kind is EdgeKind.CALLS} == {"file::a.js::Base::save"}


@pytest.mark.parametrize("native_extraction", [False, True])
@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("alternative", [None, "class Base: pass\n", "from primary import Base\n"])
def test_conditional_python_supertype_imports_require_consistent_targets(
    tmp_path, resolve, native_extraction, qualified, alternative,
):
    from graphician.extraction.languages.parsers.python import extract_file as extract_python
    if native_extraction:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        from graphician._extract.python import extract_python_file as extract_python
    if qualified:
        source = "try:\n    import primary as api\nexcept ImportError:\n    import alternative as api\nclass Child(api.Base): pass\n"
    else:
        source = "try:\n    from primary import Base\nexcept ImportError:\n    from alternative import Base\nclass Child(Base): pass\n"
    sources = {"main.py": source, "primary.py": "class Base: pass\n"}
    if alternative is not None:
        sources["alternative.py"] = alternative
    graph = Graph()
    for filename, text in sources.items():
        path = tmp_path / filename
        path.write_text(text)
        extract_python(path, graph, file_qn="file::" + filename, source_path=Path(filename))
    resolve(graph)
    expected = ("file::primary.py::Base" if alternative == "from primary import Base\n"
                else "type::" + ("api.Base" if qualified else "Base"))
    assert bases(graph, "file::main.py::Child") == {expected}
