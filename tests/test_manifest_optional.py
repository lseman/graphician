from pathlib import Path

from graphician.core.graph import Graph
from graphician.extraction.manifests import extract_manifest


def test_optional_packages_override_regular_versions(tmp_path: Path) -> None:
    path = tmp_path / "package.json"
    path.write_text("""{
        "name": "demo",
        "dependencies": {"shared": "1"},
        "optionalDependencies": {"shared": "2", "extra": "3"}
    }""")
    graph = Graph()
    result = extract_manifest(path, graph)
    assert result["packages"] == 3
    assert result["edges"] == 2
    owner = graph.find_by_qname("package::demo")
    assert owner is not None
    versions = {dst: edge.properties["version_req"] for dst, edge in graph.out_neighbors(owner)}
    assert versions == {
        graph.find_by_qname("package::shared"): "2",
        graph.find_by_qname("package::extra"): "3",
    }
