"""Client configuration must preserve other servers and launch the selected index."""
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
import tomllib

import pytest

from graphician.interfaces import mcp_install as install
from graphician.interfaces.mcp_config import CLIENTS, config_path, plan_registration, write_changes


def arguments(repo, *values):
    parser = argparse.ArgumentParser()
    install.add_install_arguments(parser)
    return parser.parse_args(['--repo', str(repo), *values], namespace=argparse.Namespace(db=None))


def command(repo):
    return [sys.executable, '-m', 'graphician', '--db', str(repo/'space "quoted".db'), 'mcp-server']


@pytest.mark.parametrize('client', CLIENTS)
def test_config_formats_round_trip_and_preserve_other_servers(tmp_path, client):
    target = tmp_path/('config.toml' if client == 'codex' else 'config.json')
    namespace = 'mcp_servers' if client in {'logician', 'codex'} else 'servers' if client == 'vscode' else 'mcpServers'
    if client == 'codex':
        target.write_text('# keep my comment\nmodel="keep-model"\n[mcp_servers.other]\ncommand="other-program"\n')
    else:
        target.write_text(json.dumps({'model': 'keep-model', namespace: {'other': {'command': 'other-program'}}}))
    target.chmod(0o640)
    plan = plan_registration(client, tmp_path, command(tmp_path), override=target)
    write_changes([plan])
    source = target.read_text()
    data = tomllib.loads(source) if client == 'codex' else json.loads(source)
    assert data['model'] == 'keep-model'
    assert data[namespace]['other']['command'] == 'other-program'
    assert data[namespace]['graphician']['args'] == command(tmp_path)[1:]
    assert data[namespace]['graphician']['command'] == sys.executable
    assert target.stat().st_mode & 0o777 == 0o640
    if client == 'codex':
        assert '# keep my comment' in source
    if client == 'vscode':
        assert data[namespace]['graphician']['type'] == 'stdio'
    repeated = plan_registration(client, tmp_path, command(tmp_path), override=target)
    assert not repeated.changed
    modified = target.stat().st_mtime_ns
    write_changes([repeated])
    assert target.stat().st_mtime_ns == modified


@pytest.mark.parametrize('client', CLIENTS)
def test_conflict_requires_force_and_changes_only_named_server(tmp_path, client):
    target = tmp_path/'config'
    write_changes([plan_registration(client, tmp_path, command(tmp_path), override=target)])
    previous = target.read_bytes()
    changed = [*command(tmp_path), '--changed']
    with pytest.raises(ValueError, match='--force'):
        plan_registration(client, tmp_path, changed, override=target)
    assert target.read_bytes() == previous
    forced = plan_registration(client, tmp_path, changed, override=target, force=True)
    write_changes([forced])
    assert not plan_registration(client, tmp_path, changed, override=target).changed


@pytest.mark.parametrize('source', [
    '{ // a comment\n "servers": { /* retain this */ "other": {"url":"http://example.test/a/*b*/"}, },\n}',
    '{"servers": {"other": {"args":["a,b", "escaped\\\"quote",],},},}',
    '{"servers": {/*empty comment*/}, "inputs": []}',
])
def test_vscode_jsonc_merge_retains_comments_and_content(tmp_path, source):
    target = tmp_path/'mcp.json'
    target.write_text(source)
    plan = plan_registration('vscode', tmp_path, command(tmp_path), override=target)
    write_changes([plan])
    # A second pass independently parses the output and compares the entry.
    assert not plan_registration('vscode', tmp_path, command(tmp_path), override=target).changed
    for comment in ('// a comment', '/* retain this */', '/*empty comment*/'):
        if comment in source:
            assert comment in target.read_text()
    if 'http://example.test' in source:
        assert 'http://example.test/a/*b*/' in target.read_text()


@pytest.mark.parametrize('source', ['not json', '[]', '{"mcpServers": []}', '{"a":1,"a":2}'])
def test_invalid_json_is_not_overwritten(tmp_path, source):
    target = tmp_path/'mcp.json'
    target.write_text(source)
    with pytest.raises(ValueError):
        plan_registration('claude', tmp_path, command(tmp_path), override=target)
    assert target.read_text() == source


def test_concurrent_config_change_is_not_overwritten(tmp_path):
    target = tmp_path/'mcp.json'
    target.write_text('{}\n')
    plan = plan_registration('claude', tmp_path, command(tmp_path), override=target)
    target.write_text('{"changed":true}\n')
    with pytest.raises(ValueError, match='changed during installation'):
        write_changes([plan])
    assert target.read_text() == '{"changed":true}\n'
    assert not list(tmp_path.glob('.graphician-*'))


def test_logician_uses_its_real_settings_path(tmp_path, monkeypatch):
    monkeypatch.delenv('LOGICIAN_CONFIG', raising=False)
    monkeypatch.delenv('LOGICIAN_MCP_CONFIG', raising=False)
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path/'settings'))
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path/'state'))
    monkeypatch.delenv('LOGICIAN_STATE_DIR', raising=False)
    assert config_path('logician', tmp_path) == tmp_path/'settings/logician/config.json'
    monkeypatch.setenv('LOGICIAN_CONFIG', str(tmp_path/'explicit.json'))
    assert config_path('logician', tmp_path) == tmp_path/'explicit.json'


def test_dry_run_has_no_processes_or_filesystem_writes(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError('dry run must not launch a server or build')
    monkeypatch.setattr(subprocess, 'run', fail)
    path = tmp_path/'new/config.json'
    result = install.run_install(arguments(tmp_path, '--client', 'logician', '--config', str(path), '--dry-run', '--build'))
    assert result['database'] == str(tmp_path/'graphician.db')
    assert result['registrations'][0]['status'] == 'planned'
    assert result['command'][0] == sys.executable
    assert not path.parent.exists()
    assert not (tmp_path/'.git').exists()
    assert not (tmp_path/'graphician.db').exists()


def seed_index(path, repo):
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)')
        conn.execute('INSERT INTO meta VALUES (?,?)', ('repository_root', str(repo)))


def test_install_does_not_require_git_or_write_hooks(tmp_path, monkeypatch):
    seed_index(tmp_path/'graphician.db', tmp_path)
    monkeypatch.setattr(install, '_runtime_check', lambda *a, **kw: None)
    path = tmp_path/'settings.json'
    result = install.run_install(arguments(tmp_path, '--client', 'logician', '--config', str(path)))
    assert result['registrations'][0]['status'] == 'installed'
    assert json.loads(path.read_text())['mcp_servers']['graphician']['cwd'] == str(tmp_path)
    assert not (tmp_path/'.git').exists()
    assert not (tmp_path/'AGENTS.md').exists()


def test_failed_runtime_never_changes_config(tmp_path, monkeypatch):
    def fail(*args):
        raise ValueError('MCP startup failed')
    monkeypatch.setattr(install, '_runtime_check', fail)
    target = tmp_path/'settings.json'
    target.write_text('{"other":true}\n')
    with pytest.raises(ValueError, match='startup failed'):
        install.run_install(arguments(tmp_path, '--client', 'logician', '--config', str(target), '--build'))
    assert target.read_text() == '{"other":true}\n'
    assert not (tmp_path/'graphician.db').exists()


def test_agents_are_merged_and_idempotent(tmp_path):
    path = tmp_path/'AGENTS.md'
    path.write_text('# Existing instructions\nKeep these.\n')
    write_changes([install._agent_plan(tmp_path, tmp_path/'graphician.db')])
    assert path.read_text().startswith('# Existing instructions\nKeep these.')
    assert 'impact_analysis' in path.read_text()
    assert not install._agent_plan(tmp_path, tmp_path/'graphician.db').changed


def test_early_install_entrypoint_does_not_import_runtime(tmp_path):
    script = ('import sys; from graphician.interfaces.entrypoint import main; main(); '
              "assert 'graphician.interfaces.cli' not in sys.modules; "
              "assert 'graphician.extraction.pipeline' not in sys.modules")
    target = tmp_path/'settings.json'
    completed = subprocess.run([sys.executable, '-c', script, 'install', '--client', 'logician',
        '--repo', str(tmp_path), '--config', str(target), '--dry-run'],
        check=True, capture_output=True, text=True)
    assert json.loads(completed.stdout)['registrations'][0]['status'] == 'planned'
    assert not target.exists()


def test_real_cli_build_register_and_stdio_query(tmp_path):
    (tmp_path/'source.py').write_text('def installed_mcp_marker(): return 42\n')
    target = tmp_path/'logician.json'
    completed = subprocess.run([sys.executable, '-m', 'graphician', 'install', '--client', 'logician',
        '--repo', str(tmp_path), '--config', str(target), '--build'],
        check=True, capture_output=True, text=True, timeout=30)
    result = json.loads(completed.stdout)
    assert result['registrations'][0]['status'] == 'installed'
    entry = json.loads(target.read_text())['mcp_servers']['graphician']
    request = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {
        'name': 'search_graph', 'arguments': {'query': 'installed_mcp_marker'}}}
    reply = subprocess.run([entry['command'], *entry['args']], cwd=entry['cwd'],
                           input=json.dumps(request)+'\n', capture_output=True, text=True,
                           check=True, timeout=15)
    data = json.loads(json.loads(reply.stdout)['result']['content'][0]['text'])
    assert data['hits'][0]['name'] == 'installed_mcp_marker'


def test_other_project_index_is_not_rebuilt_or_registered(tmp_path, monkeypatch):
    index = tmp_path/'graphician.db'
    seed_index(index, tmp_path/'another-project')
    original = index.read_bytes()
    monkeypatch.setattr(install, '_runtime_check', lambda *a, **kw: None)
    def fail(*args, **kwargs):
        raise AssertionError('do not rebuild an index belonging to a different project')
    monkeypatch.setattr(subprocess, 'run', fail)
    target = tmp_path/'config.json'
    with pytest.raises(ValueError, match='not built for'):
        install.run_install(arguments(tmp_path, '--client', 'logician', '--config', str(target), '--build'))
    assert index.read_bytes() == original
    assert not target.exists()


def test_all_configs_are_validated_before_any_is_written(tmp_path, monkeypatch):
    from graphician.interfaces import mcp_config
    def destination(client, repo):
        return tmp_path/(client+'.json')
    monkeypatch.setattr(mcp_config, 'config_path', destination)
    malformed = destination('vscode', tmp_path)
    malformed.write_text('invalid')
    with pytest.raises(ValueError):
        install.run_install(arguments(tmp_path, '--client', 'claude', '--client', 'vscode', '--dry-run'))
    assert not destination('claude', tmp_path).exists()


@pytest.mark.parametrize('placement', ['before', 'after'])
def test_database_flag_can_precede_or_follow_install(tmp_path, placement):
    index = tmp_path/'selected.sqlite'
    prefix = ['--db', str(index), 'install'] if placement == 'before' else ['install', '--db', str(index)]
    completed = subprocess.run([sys.executable, '-m', 'graphician', *prefix,
        '--client', 'logician', '--repo', str(tmp_path), '--config', str(tmp_path/'config.json'), '--dry-run'],
        capture_output=True, text=True, check=True)
    assert json.loads(completed.stdout)['database'] == str(index)


def test_hook_plan_handles_a_git_worktree(tmp_path):
    main = tmp_path/'main'
    main.mkdir()
    subprocess.run(['git', 'init', '-q', str(main)], check=True)
    subprocess.run(['git', '-C', str(main), '-c', 'user.name=Test', '-c', 'user.email=test@example.test',
                    'commit', '--allow-empty', '-qm', 'initial'], check=True)
    subprocess.run(['git', '-C', str(main), 'config', 'core.hooksPath', str(tmp_path/'hooks')], check=True)
    worktree = tmp_path/'work tree'
    subprocess.run(['git', '-C', str(main), 'worktree', 'add', '-qb', 'installer-test', str(worktree)], check=True)
    plans = install._hook_plans(worktree, command(worktree), force=False)
    assert len(plans) == 3
    assert all(plan.path.is_relative_to(tmp_path) for plan in plans)
    assert all(str(worktree) in plan.after.decode() for plan in plans)
    write_changes(plans)
    assert all(plan.path.stat().st_mode & 0o111 for plan in plans)


def test_logician_existing_active_state_servers_are_not_hidden(tmp_path, monkeypatch):
    settings = tmp_path/'settings.json'
    settings.write_text('{"model":"keep-this"}')
    state = tmp_path/'state'
    state.mkdir()
    active = state/'mcp.json'
    active.write_text('{"mcpServers":{"other":{"command":"keep-other"}}}')
    monkeypatch.setenv('LOGICIAN_CONFIG', str(settings))
    monkeypatch.setenv('LOGICIAN_STATE_DIR', str(state))
    monkeypatch.delenv('LOGICIAN_MCP_CONFIG', raising=False)
    plan = plan_registration('logician', tmp_path, command(tmp_path))
    assert plan.path == active
    write_changes([plan])
    assert json.loads(active.read_text())['mcpServers']['other']['command'] == 'keep-other'
    assert 'graphician' in json.loads(active.read_text())['mcpServers']
    assert settings.read_text() == '{"model":"keep-this"}'


def test_reversed_agent_markers_are_not_overwritten(tmp_path):
    path = tmp_path/'AGENTS.md'
    text = '<!-- GRAPHICIAN_END --><!-- GRAPHICIAN_START -->'
    path.write_text(text)
    with pytest.raises(ValueError, match='reversed'):
        install._agent_plan(tmp_path, tmp_path/'graphician.db')
    assert path.read_text() == text


def test_invalid_toml_is_not_overwritten(tmp_path):
    path = tmp_path/'config.toml'
    path.write_text('this is not [valid TOML')
    with pytest.raises(ValueError):
        plan_registration('codex', tmp_path, command(tmp_path), override=path)
    assert path.read_text() == 'this is not [valid TOML'
