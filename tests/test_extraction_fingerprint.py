"""Extraction invalidation follows installed content, not installation paths."""


from graphician.extraction import fingerprint


def test_fingerprint_tracks_sources_native_artifact_and_dependency_versions(tmp_path, monkeypatch):
    first = tmp_path / "first"
    second = tmp_path / "second"
    for root in (first, second):
        for directory in ("core", "extraction", "_extract", "analysis"):
            (root / directory).mkdir(parents=True)
            (root / directory / "example.py").write_text("example = 1\n")
    native = tmp_path / "native.so"
    native.write_bytes(b"native version one")
    monkeypatch.setattr(fingerprint._extract, "HAS_RUST", True)
    monkeypatch.setattr(fingerprint._extract, "_lib_path", native)
    monkeypatch.setattr(fingerprint, "version", lambda _: "1.0")
    monkeypatch.setattr(fingerprint, "__file__", str(first / "extraction" / "fingerprint.py"))
    calculate = fingerprint.extraction_fingerprint.__wrapped__
    original = calculate()
    assert len(original) == 64
    monkeypatch.setattr(fingerprint, "__file__", str(second / "extraction" / "fingerprint.py"))
    assert calculate() == original
    changed = second / "core" / "example.py"
    changed.write_text("example = 2\n")
    assert calculate() != original
    changed.write_text("example = 1\n")
    native.write_bytes(b"native version two")
    assert calculate() != original
    native.write_bytes(b"native version one")
    monkeypatch.setattr(fingerprint, "version", lambda _: "2.0")
    assert calculate() != original
    monkeypatch.setattr(fingerprint, "version", lambda _: "1.0")
    monkeypatch.setattr(fingerprint._extract, "HAS_RUST", False)
    assert calculate() != original
