from pathlib import Path

import pytest

from graphician.core.graph import Graph
from graphician.extraction.manifests import extract_manifest, pyproject_toml


@pytest.mark.parametrize("suffix", [
    " @ https://example.org/a.zip?ref=main",
    "[tls] @ https://example.org/a.zip",
    " (>=1, <2)",
    "~=1.2",
    "!=1",
    '[tls]>=1; python_version < "3.12"',
])
def test_package_identity(tmp_path: Path, suffix: str) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text(f"""[project]
name = "demo"
dependencies = ['my.lib-core{suffix}']
""")
    for extract in (extract_manifest, pyproject_toml.extract_pyproject_toml):
        graph = Graph()
        extract(path, graph)
        assert graph.find_by_qname("package::my.lib-core") is not None


def test_extras_and_versions() -> None:
    from graphician.extraction.manifests import _split_pep508

    assert _split_pep508("demo[tls] (>=1, <2)") == ("demo", ">=1, <2")
    assert pyproject_toml._parse_dependency("demo[tls]>=1") == ("demo", "tls")
    assert pyproject_toml._parse_dependency("demo[") == ("demo", None)
