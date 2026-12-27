from pathlib import Path

from graphician.core.graph import Graph
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.manifests import extract_manifest
from graphician.extraction.pipeline import ExtractionPipeline


def test_legacy_setup_files_are_not_manifests(tmp_path: Path) -> None:
    script = tmp_path / "setup.py"
    script.write_text("def build_package(): pass\n")
    config = tmp_path / "setup.cfg"
    config.write_text("[metadata]\nname = demo\n")
    graph = Graph()
    for path in (script, config):
        assert "Unsupported manifest" in extract_manifest(path, graph)["error"]
    assert not list(graph.nodes())

    pipeline = ExtractionPipeline(LanguageRegistry(), strict=True)
    assert not pipeline.is_supported(config)
    assert pipeline.is_supported(script)
    fragment, _ = pipeline.extract_file(script, tmp_path)
    assert any(node.name == "build_package" for _, node in fragment.nodes())
