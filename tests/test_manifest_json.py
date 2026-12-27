from pathlib import Path

import pytest

from graphician.core.graph import Graph
from graphician.extraction.manifests import extract_manifest


@pytest.mark.parametrize("source", ["[]", "true", "null", '"demo"', "42", '{"name": ["bad"]}'])
def test_invalid_package_json(tmp_path: Path, source: str) -> None:
    path = tmp_path / "package.json"
    path.write_text(source)
    result = extract_manifest(path, Graph())
    assert result["error"]
    assert result["packages"] == result["edges"] == 0
