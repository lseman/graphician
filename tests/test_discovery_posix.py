from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_posix_classes_in_ignore_rules(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text(
        "[[:digit:]].py\n[[:upper:][:digit:]_]x.py\nt[![:alpha:]].py\n"
    )
    for name in ("7.py", "x.py", "Ax.py", "2x.py", "_x.py", "xx.py", "t7.py", "ta.py"):
        (tmp_path / name).touch()
    files = ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path)
    assert [file.name for file in files] == ["ta.py", "x.py", "xx.py"]
