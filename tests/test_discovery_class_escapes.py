from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_escaped_class_members_and_range_endpoints(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text(
        "a[a\\-z].py\nb[\\]].py\nc[!\\]0-2].py\nd[a-\\c].py\ne[[:digit:]\\-].py\n"
    )
    for name in ("aa", "a-", "am", "az", "b]", "bx", "c]", "c1", "cx", "db", "dd", "e4", "e-"):
        (tmp_path / f"{name}.py").touch()
    files = ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path)
    assert [file.name for file in files] == ["am.py", "bx.py", "c1.py", "c].py", "dd.py"]
