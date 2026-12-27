from pathlib import Path

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_nested_rules_are_relative_and_respect_overrides(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("shared.py\n")
    (tmp_path / ".graphicianignore").write_text("!a/gen/keep.py\na/private.py\n")
    for folder in ("a", "b"):
        base = tmp_path / folder
        (base / "gen").mkdir(parents=True)
        for name in ("shared.py", "private.py", "top.py", "gen/top.py", "gen/keep.py", "gen/tmp.py"):
            (base / name).touch()
    (tmp_path / "a/.gitignore").write_text("/top.py\ntmp.py\n!shared.py\n!private.py\ngen/keep.py\n")
    files = ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path)
    assert {path.relative_to(tmp_path).as_posix() for path in files} == {
        "a/shared.py", "a/gen/top.py", "a/gen/keep.py",
        "b/top.py", "b/private.py", "b/gen/top.py", "b/gen/keep.py", "b/gen/tmp.py",
    }
