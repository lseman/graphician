from pathlib import Path

import pytest

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


@pytest.mark.parametrize("filename", [".gitignore", ".graphicianignore"])
def test_first_ignore_rule_after_utf8_bom(tmp_path: Path, filename: str) -> None:
    (tmp_path / filename).write_text("generated.py\n", encoding="utf-8-sig")
    (tmp_path / "generated.py").touch()
    assert ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path) == []
