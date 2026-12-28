import os
from pathlib import Path

import pytest

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


@pytest.mark.skipif(os.name == "nt", reason="Backslash is a path separator")
def test_only_unpaired_final_backslash_invalidates_pattern(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("open\\\nclosed\\\\\n")
    for directory in ("open\\", "closed\\"):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / "mod.py").touch()
    files = ExtractionPipeline(LanguageRegistry()).discover_files(tmp_path)
    assert files == [tmp_path / "open\\" / "mod.py"]
