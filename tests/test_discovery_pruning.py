from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_ignored_directory_cannot_restore_itself(tmp_path: Path) -> None:
    folder = tmp_path / "ignored"
    folder.mkdir()
    (tmp_path / ".gitignore").write_text("ignored/\n")
    (tmp_path / ".graphicianignore").write_text("!ignored/keep.py\n")
    (folder / ".gitignore").write_text("!hidden.py\n")
    (folder / "hidden.py").touch()
    keep = folder / "keep.py"
    keep.touch()
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [keep]
