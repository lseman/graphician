"""Metadata-only updates retain complete graph content and transactional guards."""
from argparse import Namespace

import pytest

from graphician.core import Graph, Node, NodeKind
from graphician.extraction.incremental import GraphDelta
from graphician.interfaces import cli
from graphician.persistence.delta import DeltaMismatchError, apply_delta
from graphician.persistence.store import GraphStore
from graphician.persistence.utils import graph_to_payload


def facts(path):
    with GraphStore(path) as store:
        payload = graph_to_payload(store.load_graph())
    return {key: sorted(map(repr, values)) for key, values in payload.items()}


def build(tmp_path, text):
    root = tmp_path / 'project'
    root.mkdir()
    path = root / 'app.py'
    path.write_text(text)
    args = Namespace(path=str(root), db=str(tmp_path/'index.db'), force=False)
    cli.cmd_build_full(args)
    return root, path, args


def test_trailing_comment_updates_file_extent_without_loading_global_interfaces(tmp_path, monkeypatch):
    # Comments after the stored excerpt leave every resolver input unchanged.
    root, path, args = build(tmp_path, 'def work(): return 1\n' + '# padding\n' * 1300)
    path.write_text(path.read_text() + '# new metadata-only footer\n')
    def unexpected(*args, **kwargs):
        raise AssertionError('metadata-only edit must not assemble global resolution context')
    monkeypatch.setattr(GraphStore, 'load_interfaces', unexpected)
    monkeypatch.setattr(cli.ExtractionPipeline, 'resolve_contribution', unexpected)
    cli.cmd_update(args)
    clean = Namespace(path=str(root), db=str(tmp_path/'clean.db'), force=False)
    cli.cmd_build_full(clean)
    assert facts(args.db) == facts(clean.db)
    with GraphStore(args.db) as store:
        row = store.conn.execute("SELECT line_end FROM nodes WHERE kind='file'").fetchone()
        assert row[0] == len(path.read_text().splitlines()) + 1


@pytest.mark.parametrize('replacement', [
    'def work(): return 2\n',
    '# shift a callable\ndef work(): return 1\n',
    'def work(): return 1\n# visible comment\n',
])
def test_changed_source_or_callable_coordinates_keep_general_resolution(tmp_path, monkeypatch, replacement):
    root, path, args = build(tmp_path, 'def work(): return 1\n')
    path.write_text(replacement)
    calls = []
    resolve = cli.ExtractionPipeline.resolve_contribution
    def counted(self, graph, indexes=None):
        calls.append(True)
        return resolve(self, graph, indexes)
    monkeypatch.setattr(cli.ExtractionPipeline, 'resolve_contribution', counted)
    cli.cmd_update(args)
    assert calls
    clean = Namespace(path=str(root), db=str(tmp_path/'clean.db'), force=False)
    cli.cmd_build_full(clean)
    assert facts(args.db) == facts(clean.db)


def test_extent_mismatch_rolls_back_every_metadata_write(tmp_path):
    with GraphStore(tmp_path/'index.db') as store:
        graph = Graph()
        for name in ('a', 'b'):
            graph.add_node(Node.new(NodeKind.FILE, name).with_source(name+'.py', 1, 10))
        store.save_graph(graph)
        delta = GraphDelta(file_extents={'a': (10, 20), 'b': (999, 20)})
        with pytest.raises(DeltaMismatchError):
            apply_delta(store, delta, fragment_key='test', fragments={}, interfaces={}, revision=None)
        assert [r[0] for r in store.conn.execute('SELECT line_end FROM nodes ORDER BY id')] == [10, 10]
