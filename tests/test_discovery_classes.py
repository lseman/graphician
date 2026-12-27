from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_character_classes_cannot_match_slashes(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("src[!x]main.py\n")
    (tmp_path / "src").mkdir()
    nested = tmp_path / "src/main.py"
    nested.touch()
    (tmp_path / "src-main.py").touch()
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [nested]
