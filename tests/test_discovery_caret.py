from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_caret_negates_only_at_class_start(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("[^a].py\nfile[a^].py\n")
    for name in ("a.py", "b.py", "file^.py", "fileb.py"):
        (tmp_path / name).touch()
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [
        tmp_path / "a.py", tmp_path / "fileb.py",
    ]
