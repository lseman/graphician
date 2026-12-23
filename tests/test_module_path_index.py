"""Indexed candidates preserve exact module/source matching semantics."""

import pytest

from graphician.extraction.module_paths import ModulePathIndex, module_matches_source


@pytest.mark.parametrize("caller", ["main.py", "src/pkg/main.py", "/repo/src/pkg/main.py",
                                     "src/main.js", "src/main.ts", r"src\main.js"])
def test_index_matches_reference_scan(caller):
    paths = ["pkg.py", "pkg/__init__.py", "src/pkg/__init__.py", "src/pkg/tools.py",
             "src/pkg/tools/other.py", "/repo/src/pkg/tools.py", "tools.py", "src/tools.py",
             "src/tools.js", "src/tools/index.js", "src/tools.mjs", "src/tools.ts",
             r"src\tools.js", "src/other/tools.js", "src/../tools.js"]
    index = ModulePathIndex(paths)
    for module in ["pkg", "pkg.tools", "tools", ".", ".tools", "..tools", "...tools",
                   "./tools", "./tools.js", "../tools", "node:path", "", "./other/../tools"]:
        expected = [path for path in paths if module_matches_source(module, caller, path, exact=True)]
        assert index.candidates(module, caller) == expected, (caller, module)


def test_index_does_not_conflate_source_roots_or_package_descendants():
    index = ModulePathIndex(["src/pkg/a.py", "tests/pkg/a.py", "src/pkg/a/child.py"])
    assert index.candidates("pkg.a", "main.py") == ["src/pkg/a.py", "tests/pkg/a.py"]
    assert index.candidates(".a", "src/pkg/main.py") == ["src/pkg/a.py"]


def test_import_resolution_queries_index_once_per_module(monkeypatch):
    from graphician.core import Graph, Node, NodeKind
    from graphician.extraction.import_resolution import ImportVisibility, ModuleResolver

    graph = Graph()
    by_name = {}
    size = 80
    for index in range(size):
        uri = f"src/pkg/m{index}.py"
        graph.add_node(Node.new(NodeKind.FILE, "file::" + uri).with_source(uri, 1, 1))
        by_name[f"f{index}"] = [graph.add_node(Node.new(NodeKind.FUNCTION, f"file::{uri}::f{index}")
                                             .with_source(uri, 1, 1))]
    resolver = ModuleResolver(ImportVisibility(graph, {}), by_name)
    candidates = resolver.path_index.candidates
    checks = []

    def counted(module, caller):
        checks.append(module)
        return candidates(module, caller)

    monkeypatch.setattr(resolver.path_index, "candidates", counted)
    for _ in range(2):
        for index in range(size):
            assert resolver.resolve("main.py", f"pkg.m{index}", f"f{index}") == by_name[f"f{index}"]
    assert len(checks) == size


def test_declaration_fallback_supports_directory_indexes_and_prefers_source():
    paths = ["src/storage/index.d.ts", "src/service.d.ts", "src/service.ts"]
    index = ModulePathIndex(paths)
    assert index.candidates("./storage", "src/main.ts") == ["src/storage/index.d.ts"]
    assert index.candidates("./service.js", "src/main.ts") == ["src/service.ts"]
    assert module_matches_source("./storage", "src/main.ts", "src/storage/index.d.ts", exact=True)
    assert module_matches_source("./service.js", "src/main.ts", "src/service.d.ts", exact=True)
