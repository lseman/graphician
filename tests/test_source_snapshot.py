"""Hashing and parsing share scoped bytes, without a persistent stat shortcut."""
from pathlib import Path

from graphician.core.source import source_bytes, source_snapshot
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline


def test_nested_snapshot_is_scoped_and_next_read_observes_same_size_edit(tmp_path):
    path = tmp_path / 'a.py'
    path.write_bytes(b'old')
    with source_snapshot(path, b'old'):
        path.write_bytes(b'new')
        assert source_bytes(path) == b'old'
        with source_snapshot(path, b'nested'):
            assert source_bytes(path) == b'nested'
        assert source_bytes(path) == b'old'
    assert source_bytes(path) == b'new'


def test_hash_and_native_or_python_extractor_read_source_once(tmp_path, monkeypatch):
    path = tmp_path / 'example.py'
    path.write_text('def example(): return 1\n')
    original = Path.read_bytes
    reads = []
    def counted(self):
        if self == path:
            reads.append(self)
        return original(self)
    monkeypatch.setattr(Path, 'read_bytes', counted)
    pipeline = ExtractionPipeline(LanguageRegistry(), workers=1)
    graph = pipeline.build(tmp_path)
    assert len(reads) == 1
    assert graph.find_by_qname('file::example.py::example') is not None


def test_update_hash_and_parser_share_changed_file_bytes(tmp_path, monkeypatch):
    from argparse import Namespace

    from graphician.interfaces import cli

    root = tmp_path / 'project'
    root.mkdir()
    first, second = root / 'a.py', root / 'b.py'
    first.write_text('def helper(): return 1\n')
    second.write_text('from a import helper\ndef run(): return helper()\n')
    args = Namespace(path=str(root), db=str(tmp_path / 'index.db'), force=False)
    cli.cmd_build_full(args)
    first.write_text('def helper(): return 2\n')
    original = Path.read_bytes
    reads = []
    def counted(path):
        if path in (first, second):
            reads.append(path)
        return original(path)
    monkeypatch.setattr(Path, 'read_bytes', counted)
    cli.cmd_update(args)
    assert reads.count(first) == 1
    assert reads.count(second) == 1
