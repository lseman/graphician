"""Source scanning retains exactly the changed bytes for each extraction pass."""

import hashlib

from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces.cli.refresh import scan_sources


def test_scan_replaces_cached_inputs_across_passes(tmp_path):
    source = tmp_path / "example.py"
    original = b"def run(): return 1\n"
    source.write_bytes(original)
    pipeline = ExtractionPipeline(LanguageRegistry())

    initial = scan_sources(pipeline, tmp_path, {})
    assert initial == {"example.py": hashlib.sha256(original).hexdigest()}
    assert pipeline._source_inputs == {source: original}
    assert pipeline._known_hashes == initial

    assert scan_sources(pipeline, tmp_path, initial) == initial
    assert pipeline._source_inputs == {}

    updated = b"def run(): return 2\n"
    source.write_bytes(updated)
    current = scan_sources(pipeline, tmp_path, initial)
    assert current == {"example.py": hashlib.sha256(updated).hexdigest()}
    assert pipeline._source_inputs == {source: updated}

    source.unlink()
    assert scan_sources(pipeline, tmp_path, current) == {}
    assert pipeline._source_inputs == {}
    assert pipeline._known_hashes == {}


def test_scan_skips_files_that_disappear_after_discovery(tmp_path, monkeypatch):
    source = tmp_path / "gone.py"
    pipeline = ExtractionPipeline(LanguageRegistry())
    monkeypatch.setattr(pipeline, "discover_files", lambda root: [source])
    assert scan_sources(pipeline, tmp_path, {"gone.py": "previous"}) == {}
    assert pipeline._source_inputs == {}
