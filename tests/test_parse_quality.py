"""Recovered syntax trees retain usable code and disclose bounded diagnostics."""

from pathlib import Path

import pytest

from graphician._extract import HAS_RUST
from graphician.core import Graph, Node, NodeKind
from graphician.interfaces.cli.response import tool_response
from graphician.persistence.store import GraphStore


@pytest.fixture(params=["python", "javascript", "typescript", "tsx", "go"])
def language(request):
    return request.param


@pytest.fixture(params=[False, True])
def extract(request, language):
    if request.param:
        if not HAS_RUST:
            pytest.skip("native extension unavailable")
        if language == "python":
            from graphician._extract.python import extract_python_file
            return extract_python_file
        if language == "go":
            from graphician._extract.extractors import extract_go_file
            return extract_go_file
        from graphician._extract.extractors import extract_javascript_file, extract_typescript_file
        return extract_javascript_file if language == "javascript" else extract_typescript_file
    if language == "python":
        from graphician.extraction.languages.parsers.python import extract_file
    elif language == "go":
        from graphician.extraction.languages.parsers.go import extract_file
    elif language == "javascript":
        from graphician.extraction.languages.parsers.javascript import extract_file
    else:
        from graphician.extraction.languages.parsers.typescript import extract_file
    return extract_file


def parse(tmp_path, language, extract, broken=False, graph=None, name="main"):
    suffix = {"python": ".py", "javascript": ".js", "typescript": ".ts", "tsx": ".tsx", "go": ".go"}[language]
    source = "def good():\n    work()\n" if language == "python" else "function good() { work(); }\n"
    if language == "go":
        source = "package sample\nfunc good() { work() }\n"
    if language == "tsx":
        source += "const View = () => <div/>;\n"
    if broken:
        source += ("value = (\n" if language == "python" else
                   "var broken = ;\n" if language == "go" else "const broken = ;\n")
    relative = Path(name + suffix)
    path = tmp_path / relative
    path.write_text(source)
    graph = graph if graph is not None else Graph()
    qname = "file::" + str(relative)
    extract(path, graph, file_qn=qname, source_path=relative)
    assert graph.find_by_qname(qname + "::good") is not None
    return graph, graph.node(graph.find_by_qname(qname))


@pytest.mark.parametrize("broken", [False, True])
def test_file_diagnostics_disclose_recovery_without_losing_valid_definitions(tmp_path, language, extract, broken):
    _, file = parse(tmp_path, language, extract, broken)
    assert file.properties["parse_has_errors"] is broken
    count = file.properties["parse_error_count"]
    samples = file.properties["parse_error_samples"]
    if broken:
        assert count >= 1
        assert 1 <= len(samples) <= 8
        assert all(sample["start_line"] >= 1 and sample["start_column"] >= 1 for sample in samples)
        assert all(isinstance(sample["missing"], bool) for sample in samples)
    else:
        assert count == 0
        assert samples == []


def test_status_distinguishes_recovered_and_unchecked_files(tmp_path, language, extract):
    graph, _ = parse(tmp_path, language, extract, name="good")
    graph, bad = parse(tmp_path, language, extract, broken=True, graph=graph, name="broken")
    graph.add_node(Node.new(NodeKind.FILE, "file::legacy").with_source("legacy", 1, 1))
    database = tmp_path / "graph.db"
    with GraphStore(database) as store:
        store.save_graph(graph)
    report = tool_response(str(database), "status", {"no_hints": True})["parsing"]
    assert report == {"checked_files": 2, "unchecked_files": 1, "files_with_errors": 1,
                      "error_nodes": bad.properties["parse_error_count"], "sample_files": [bad.source_uri]}


def test_error_samples_are_bounded_even_for_many_recoveries(tmp_path, language, extract):
    suffix = {"python": ".py", "javascript": ".js", "typescript": ".ts", "tsx": ".tsx", "go": ".go"}[language]
    source = "value = )\n" * 32 if language == "python" else "const broken = ;\n" * 32
    if language == "go":
        source = "package sample\n" + "var broken = ;\n" * 32
    relative = Path("many" + suffix)
    path = tmp_path / relative
    path.write_text(source)
    graph = Graph()
    extract(path, graph, file_qn="file::many", source_path=relative)
    file = graph.node(graph.find_by_qname("file::many"))
    assert file.properties["parse_error_count"] > 8
    assert len(file.properties["parse_error_samples"]) == 8


@pytest.mark.parametrize("language", ["javascript", "typescript", "tsx", "go"], indirect=True)
def test_inserted_missing_tokens_are_included_in_diagnostics(tmp_path, language, extract):
    suffix = {"javascript": ".js", "typescript": ".ts", "tsx": ".tsx", "go": ".go"}[language]
    relative = Path("missing" + suffix)
    path = tmp_path / relative
    path.write_text("package sample\nfunc good() { work();\n" if language == "go"
                    else "function good() { work();\n")
    graph = Graph()
    extract(path, graph, file_qn="file::missing", source_path=relative)
    file = graph.node(graph.find_by_qname("file::missing"))
    assert file.properties["parse_has_errors"] is True
    assert any(sample["missing"] and sample["kind"] == "}" for sample in file.properties["parse_error_samples"])
