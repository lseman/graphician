"""Backend failures must be explicit: no retired engine may mask them."""
from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

from graphician.core import Edge, EdgeKind, Graph, Node, NodeKind
from graphician.extraction import call_resolution


def test_native_call_failure_propagates_without_rewriting_graph(monkeypatch):
    graph = Graph()
    caller = graph.add_node(Node.new(NodeKind.FUNCTION, 'app::run'))
    target = graph.add_node(Node.new(NodeKind.FUNCTION, 'call::save'))
    graph.add_edge(caller, target, Edge.ambiguous(EdgeKind.CALLS))
    graph.add_node(Node.new(NodeKind.FUNCTION, 'app::save'))
    before = [(src, dst, edge.kind) for _, src, dst, edge in graph.edges()]
    def fail(*args):
        raise RuntimeError('native planner unavailable')
    monkeypatch.setattr(call_resolution, 'plan_call_resolution', fail)
    with pytest.raises(RuntimeError, match='native planner unavailable'):
        call_resolution.resolve_call_placeholders(graph)
    assert [(src, dst, edge.kind) for _, src, dst, edge in graph.edges()] == before
    assert graph.find_by_qname('call::save') == target


def test_pipeline_native_extractor_failure_has_no_secondary_backend(tmp_path, monkeypatch):
    from graphician._extract import extractors
    from graphician.extraction.languages import Language
    from graphician.extraction.pipeline import _DEDICATED_EXTRACTORS
    path = tmp_path / 'main.go'
    path.write_text('package main\nfunc main() {}\n')
    def fail(*args, **kwargs):
        raise RuntimeError('native extractor unavailable')
    monkeypatch.setattr(extractors, '_rust_extract_go', fail)
    graph = Graph()
    with pytest.raises(RuntimeError, match='native extractor unavailable'):
        _DEDICATED_EXTRACTORS[Language.GO](path, graph)
    assert graph.node_count() == graph.edge_count() == 0


def test_watcher_uses_os_events_and_rebuilds_once_per_batch(tmp_path, monkeypatch):
    import watchfiles

    from graphician.interfaces.cli import watch
    captured = {}
    updates = []
    def events(root, **kwargs):
        captured.update(kwargs)
        yield {(watchfiles.Change.modified, str(tmp_path/'one.py')),
               (watchfiles.Change.added, str(tmp_path/'two.rs'))}
    monkeypatch.setattr(watchfiles, 'watch', events)
    monkeypatch.setattr(watch, '_run_update', lambda *args: updates.append(args))
    watch._watch_event_driven(None, None, tmp_path, tmp_path/'.graphician')
    assert len(updates) == 1
    assert captured['force_polling'] is False
    assert captured['debounce'] == 500
    relevant = captured['watch_filter']
    assert relevant(watchfiles.Change.modified, str(tmp_path/'one.py'))
    assert not relevant(watchfiles.Change.modified, str(tmp_path/'node_modules'/'one.py'))


def test_install_without_bundled_extension_fails_clearly(tmp_path):
    import graphician._extract as extraction
    package = tmp_path/'graphician'
    destination = package/'_extract'
    destination.mkdir(parents=True)
    (package/'__init__.py').write_text('')
    shutil.copyfile(extraction.__file__, destination/'__init__.py')
    script = 'import sys; sys.path.insert(0, sys.argv[1]); import graphician._extract'
    completed = subprocess.run([sys.executable, '-c', script, str(tmp_path)],
                               text=True, capture_output=True, check=False)
    assert completed.returncode != 0
    assert 'requires its bundled Rust extension' in completed.stderr


def test_mcp_hints_use_advertised_names(tmp_path):
    import json

    from graphician.interfaces.transport.mcp import GraphicianMCP
    from graphician.interfaces.transport.mcp_tools import TOOL_MAP, UNIMPLEMENTED_TOOLS
    server = GraphicianMCP(str(tmp_path/'index.db'))
    reply = server._handle_tool_call({'name': 'search_graph', 'arguments': {'query': 'missing'}}, 1)
    result = json.loads(reply['result']['content'][0]['text'])
    for step in result.get('_hints', {}).get('next_steps', []):
        assert step['tool'] in TOOL_MAP
        assert step['tool'] not in UNIMPLEMENTED_TOOLS
