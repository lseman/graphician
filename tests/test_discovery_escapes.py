from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_literal_ignore_names(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text(
        "\\#notes.py\n\\!run.py\n leading.py\nkeep.py   \nspace\\ \n"
    )
    for name in ("#notes.py", "!run.py", " leading.py", "leading.py", "keep.py", "space /a.py"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.touch()
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == [tmp_path / "leading.py"]
