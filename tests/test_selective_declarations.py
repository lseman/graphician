"""Declaration deltas must rebind unchanged callers exactly like clean builds."""
from argparse import Namespace

import pytest

from graphician.interfaces import cli
from graphician.persistence.store import GraphStore
from graphician.persistence.utils import graph_to_payload


def contents(path):
    with GraphStore(path) as store:
        rows = graph_to_payload(store.load_graph())
        return {k: sorted(map(repr, v)) for k, v in rows.items()}


@pytest.mark.parametrize('replacement', [
    'def missing(): return 1\n',
    'def renamed(): return 2\n',
    'def existing(): return missing()\ndef missing(): return 3\n',
    '',
])
def test_changed_declarations_reopen_raw_references_without_rebuild(tmp_path, monkeypatch, replacement):
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'a.py').write_text('def existing(): return 1\n')
    (root / 'b.py').write_text('from a import existing\ndef run(): return existing() + missing()\n')
    (root / 'c.py').write_text('from b import run\ndef entry(): return run()\n')
    (root / 'unrelated.py').write_text('def separate(): return 42\n')
    args = Namespace(path=str(root), db=str(tmp_path / 'index.db'), force=False)
    cli.cmd_build_full(args)
    (root / 'a.py').write_text(replacement)
    rebuild = cli.refresh_graph
    calls = []
    def counted(*args, **kwargs):
        calls.append(True)
        return rebuild(*args, **kwargs)
    monkeypatch.setattr(cli, 'refresh_graph', counted)
    cli.cmd_update(args)
    # Empty-file extraction is deliberately conservative.
    if replacement:
        assert not calls
    clean = Namespace(path=str(root), db=str(tmp_path / 'clean.db'), force=False)
    cli.cmd_build_full(clean)
    assert contents(args.db) == contents(clean.db)


@pytest.mark.parametrize('imports', [
    ('from a import missing as alias\n', 'from b import alias\n'),
    ('from a import *\n', 'from b import missing as alias\n'),
])
def test_new_definition_retries_aliases_and_forwarding_files(tmp_path, imports):
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'a.py').write_text('def existing(): return 1\n')
    (root / 'b.py').write_text(imports[0])
    (root / 'c.py').write_text(imports[1] + 'def entry(): return alias()\n')
    args = Namespace(path=str(root), db=str(tmp_path / 'index.db'), force=False)
    cli.cmd_build_full(args)
    (root / 'a.py').write_text('def existing(): return 1\ndef missing(): return 3\n')
    cli.cmd_update(args)
    clean = Namespace(path=str(root), db=str(tmp_path / 'clean.db'), force=False)
    cli.cmd_build_full(clean)
    assert contents(args.db) == contents(clean.db)


@pytest.mark.parametrize('declaration,forwarder,consumer', [
    ('export default function newly() {}', '', "import alias from './a.js';"),
    ('export default function newly() {}', "export {default as forwarded} from './a.js';", "import {forwarded as alias} from './b.js';"),
    ('function hidden() {}\nexport {hidden as exposed};', '', "import {exposed as alias} from './a.js';"),
])
def test_javascript_public_export_names_rebind_aliases(tmp_path, declaration, forwarder, consumer):
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'a.js').write_text('export function existing() {}\n')
    (root / 'b.js').write_text(forwarder)
    (root / 'c.js').write_text(consumer + '\nexport function caller() { alias(); }\n')
    args = Namespace(path=str(root), db=str(tmp_path / 'index.db'), force=False)
    cli.cmd_build_full(args)
    (root / 'a.js').write_text('export function existing() {}\n' + declaration + '\n')
    cli.cmd_update(args)
    clean = Namespace(path=str(root), db=str(tmp_path / 'clean.db'), force=False)
    cli.cmd_build_full(clean)
    assert contents(args.db) == contents(clean.db)
    with GraphStore(args.db) as store:
        graph = store.load_graph()
        target = 'hidden' if 'hidden' in declaration else 'newly'
        assert any(graph.node(src).qualified_name == 'file::c.js::caller'
                   and graph.node(dst).qualified_name == 'file::a.js::' + target
                   and edge.kind.value == 'calls'
                   for _, src, dst, edge in graph.edges())
