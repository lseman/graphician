"""Discovery must retain real source beneath ignored binary basenames."""

import itertools
import random
import subprocess
from pathlib import Path

import pytest

from graphician.core import EdgeKind, NodeKind
from graphician.extraction.languages import Language, LanguageRegistry
from graphician.extraction.module_paths import ModulePathIndex
from graphician.extraction.pipeline import ExtractionPipeline, _compile_ignore_patterns


def _is_ignored(path, rules, *, is_dir=False):
    """Apply every rule in order; discovery must agree while testing fewer."""
    ignored = False
    for rule in rules:
        if rule.matches(path, tuple(path.split("/")), is_dir=is_dir):
            ignored = not rule.negated
    return ignored


def write(root, name, text="def run():\n    pass\n"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


@pytest.mark.parametrize("name", ["venv", "env"])
def test_importable_environment_named_package_is_source(tmp_path, name):
    package = write(tmp_path, f"{name}/__init__.py", "class Builder: pass\n")
    pipeline = ExtractionPipeline(LanguageRegistry(), workers=1)
    assert package in pipeline.discover_files(tmp_path)
    assert pipeline.build(tmp_path).find_by_qname(f"file::{name}/__init__.py::Builder") is not None
    assert package not in pipeline.discover_files(tmp_path, exclude={name})
    write(tmp_path, ".gitignore", name + "/\n")
    assert package not in pipeline.discover_files(tmp_path)


@pytest.mark.parametrize("marker", ["pyvenv.cfg", "conda-meta/history"])
def test_actual_environment_is_pruned_even_if_it_contains_init(tmp_path, marker):
    package = write(tmp_path, "venv/__init__.py")
    write(tmp_path, "venv/" + marker, "")
    assert package not in ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path)


def test_root_binary_ignore_does_not_hide_nested_go_sources(tmp_path):
    write(tmp_path, ".gitignore", "/codebase-memory-mcp\n/pkg/go/codebase-memory-mcp\n")
    wanted = write(tmp_path, "pkg/go/cmd/codebase-memory-mcp/main.go", "package main\nfunc main() {}\n")
    pipeline = ExtractionPipeline(LanguageRegistry(), workers=1, processes=False)
    assert wanted in pipeline.discover_files(tmp_path)
    graph = pipeline.build(tmp_path)
    assert any(node.name == "main" and node.kind is NodeKind.FUNCTION for _, node in graph.nodes())


def test_ignore_matching_agrees_with_git_on_anchoring_and_directory_globs(tmp_path):
    patterns = "/root*.py\ncache/\nsrc/*.js\n**/generated/*.ts\nlogs/**\n!logs/keep.ts\nfile[0-9].py\n"
    paths = ["root1.py", "root/nested.py", "nested/root1.py", "cache/a.py", "nested/cache/a.py",
             "src/a.js", "src/deep/a.js", "generated/a.ts", "a/generated/b.ts",
             "a/generated/deep/b.ts", "logs/a.ts", "logs/keep.ts", "file1.py", "filex.py"]
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    write(tmp_path, ".gitignore", patterns)
    for path in paths:
        write(tmp_path, path)
    output = subprocess.run(["git", "-C", str(tmp_path), "check-ignore", "--stdin"],
                            input="\n".join(paths) + "\n", text=True,
                            capture_output=True, check=False)
    assert output.returncode in (0, 1), output.stderr
    git_ignored = set(output.stdout.splitlines())
    rules = _compile_ignore_patterns(patterns.splitlines())
    assert {path for path in paths if _is_ignored(path, rules)} == git_ignored


def test_directory_only_rule_does_not_exclude_a_file_with_the_same_name(tmp_path):
    write(tmp_path, ".gitignore", "cache.py/\n")
    kept = write(tmp_path, "cache.py")
    write(tmp_path, "nested/cache.py/hidden.py")
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [kept]


def test_graphician_rules_override_git_rules_and_negation_prevents_pruning(tmp_path):
    write(tmp_path, ".gitignore", "generated/\n")
    write(tmp_path, ".graphicianignore", "!generated/keep.py\n")
    kept = write(tmp_path, "generated/keep.py")
    write(tmp_path, "generated/skip.py")
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [kept]


def test_ignored_tree_is_pruned_before_walking(tmp_path, monkeypatch):
    import os

    write(tmp_path, ".gitignore", "generated/\n")
    write(tmp_path, "generated/deep/hidden.py")
    kept = write(tmp_path, "app.py")
    original = os.walk
    visited = []

    def walk(*args, **kwargs):
        for entry in original(*args, **kwargs):
            visited.append(Path(entry[0]).relative_to(tmp_path).as_posix())
            yield entry

    monkeypatch.setattr("graphician.extraction.pipeline.os.walk", walk)
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [kept]
    assert visited == ["."]


def test_discovery_agrees_with_applying_every_rule_in_order(tmp_path):
    names = ["a", "b", "gen"]
    paths = [f"{'/'.join(parts)}/{leaf}" for depth in (1, 2, 3)
             for parts in itertools.product(names, repeat=depth) for leaf in ("x.py", "keep.py")]
    for path in ["x.py", "keep.py", *paths]:
        write(tmp_path, path, "")
    patterns = ["a", "a/", "/a", "/a/", "a/b", "a/*", "a/**", "**/gen", "gen/", "g*/", "*.py", "x.py", "keep.*",
                "/b/gen/", "b/**/x.py", "a/b/keep.py", "/x.py", "[ab]", "?/gen"]
    pipeline = ExtractionPipeline(LanguageRegistry())
    choose = random.Random(7)
    kept_some = 0
    for _ in range(300):
        lines = [choose.choice(["", "", "!"]) + choose.choice(patterns) for _ in range(choose.randint(1, 6))]
        (tmp_path / ".gitignore").write_text("\n".join(lines))
        rules = _compile_ignore_patterns(lines)
        expected = {path for path in ["x.py", "keep.py", *paths] if not _is_ignored(path, rules)}
        found = {path.relative_to(tmp_path).as_posix() for path in pipeline.discover_files(tmp_path)}
        assert found == expected, lines
        kept_some += 0 < len(expected) < len(paths)
    assert kept_some > 100


def test_ignored_tree_is_pruned_despite_an_earlier_exception(tmp_path, monkeypatch):
    import os

    write(tmp_path, ".gitignore", "*.log\n!keep.py\ngenerated/\n")
    write(tmp_path, "generated/deep/keep.py")
    kept = write(tmp_path, "keep.py")
    original, visited = os.walk, []

    def walk(*args, **kwargs):
        for entry in original(*args, **kwargs):
            visited.append(entry[0])
            yield entry

    monkeypatch.setattr("graphician.extraction.pipeline.os.walk", walk)
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [kept]
    assert visited == [str(tmp_path)]


@pytest.mark.parametrize("extension,language,source", [
    (".mts", Language.TYPESCRIPT, "export function run(): number { return 1; }\n"),
    (".cts", Language.TYPESCRIPT, "export function run(): number { return 1; }\n"),
    (".jsx", Language.JAVASCRIPT, "export function run() { return <div/>; }\n"),
    (".pyi", Language.PYTHON, "def run() -> int: ...\n"),
])
def test_extension_variants_are_discovered_and_extract_definitions(tmp_path, extension, language, source):
    path = write(tmp_path, "source" + extension, source)
    registry = LanguageRegistry(frozenset({language}))
    pipeline = ExtractionPipeline(registry, workers=1, processes=False)
    assert pipeline.discover_files(tmp_path) == [path]
    graph = pipeline.build(tmp_path)
    assert any(node.name == "run" and node.kind is NodeKind.FUNCTION for _, node in graph.nodes())
    assert any(node.kind is NodeKind.FILE and node.properties.get("parse_has_errors") is not True
               for _, node in graph.nodes())
    assert path not in ExtractionPipeline(LanguageRegistry(frozenset({Language.RUST}))).discover_files(tmp_path)


@pytest.mark.parametrize("extension,import_extension", [("mts", "mjs"), ("cts", "cjs"), ("jsx", "jsx")])
def test_variant_imports_resolve_to_the_exported_implementation(tmp_path, extension, import_extension):
    write(tmp_path, f"lib.{extension}", "export function perform() { return 1; }\n")
    write(tmp_path, f"main.{extension}",
          f"import {{ perform }} from './lib.{import_extension}';\nexport function run() {{ perform(); }}\n")
    graph = ExtractionPipeline(LanguageRegistry(), workers=1, processes=False).build(tmp_path)
    assert any(graph.node(src).name == "run" and graph.node(dst).qualified_name == f"file::lib.{extension}::perform"
               for _, src, dst, edge in graph.edges() if edge.kind is EdgeKind.CALLS)


@pytest.mark.parametrize("extension", ["mts", "cts"])
def test_implementation_precedes_companion_declaration(extension):
    index = ModulePathIndex([f"lib.d.{extension}", f"lib.{extension}"])
    assert index.candidates("./lib", f"main.{extension}") == [f"lib.{extension}"]


def test_python_companion_stub_does_not_make_runtime_import_ambiguous(tmp_path):
    write(tmp_path, "lib.pyi", "def perform() -> int: ...\n")
    write(tmp_path, "lib.py", "def perform():\n    return 1\n")
    write(tmp_path, "main.py", "from lib import perform\ndef run():\n    return perform()\n")
    graph = ExtractionPipeline(LanguageRegistry(), workers=1, processes=False).build(tmp_path)
    assert any(graph.node(src).name == "run" and graph.node(dst).qualified_name == "file::lib.py::perform"
               for _, src, dst, edge in graph.edges() if edge.kind is EdgeKind.CALLS)
    index = ModulePathIndex(["src/lib.pyi", "src/lib.py", "other/lib.pyi"])
    assert index.candidates("lib", "main.py") == ["src/lib.py", "other/lib.pyi"]
    assert ModulePathIndex(["lib.pyi"]).candidates("lib", "main.py") == ["lib.pyi"]
