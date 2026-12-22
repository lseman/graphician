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


def test_cache_identities_follow_stage_dependencies(tmp_path, monkeypatch):
    root = tmp_path / 'package'
    for name in ('core/graph.py', 'extraction/languages/parsers/python.py',
                 'extraction/call_resolution.py', 'analysis/search/search.py'):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('version = 1\n')
    monkeypatch.setattr(fingerprint, '__file__', str(root / 'extraction/fingerprint.py'))
    monkeypatch.setattr(fingerprint, 'version', lambda _: '1')
    def identities():
        return tuple(fingerprint._fingerprint(stage) for stage in ('parse', 'resolve', 'search'))
    initial = identities()
    (root / 'analysis/search/search.py').write_text('version = 2\n')
    search = identities()
    assert initial[:2] == search[:2] and initial[2] != search[2]
    (root / 'extraction/call_resolution.py').write_text('version = 2\n')
    resolve = identities()
    assert search[0] == resolve[0] and search[1] != resolve[1]
    (root / 'extraction/languages/parsers/python.py').write_text('version = 2\n')
    parse = identities()
    assert parse[0] != resolve[0] and parse[1] != resolve[1]


def test_resolution_only_upgrade_replays_fragments_without_parsing(tmp_path, monkeypatch):
    from argparse import Namespace

    from graphician.extraction.pipeline import ExtractionPipeline
    from graphician.interfaces import cli
    from graphician.persistence.store import GraphStore

    root = tmp_path / 'project'
    root.mkdir()
    (root / 'a.py').write_text('def original(): return 1\n')
    args = Namespace(path=str(root), db=str(tmp_path / 'index.db'), force=False)
    cli.cmd_build_full(args)
    monkeypatch.setattr(cli, 'extraction_fingerprint', lambda: 'resolver-v2')
    def unexpected_parse(*args, **kwargs):
        raise AssertionError('resolution-only update must reuse parser fragments')
    monkeypatch.setattr(ExtractionPipeline, '_process_file', unexpected_parse)
    cli.cmd_update(args)
    with GraphStore(args.db) as store:
        assert store.get_metadata('extraction_fingerprint') == 'resolver-v2'
        assert store.load_graph().find_by_qname('file::a.py::original') is not None
