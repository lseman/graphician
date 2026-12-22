"""Install a checked Graphician MCP server into the selected clients."""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from typing import Any

from .mcp_config import CLIENTS, ConfigChange, plan_registration, write_changes


def add_install_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument('path', nargs='?', help='Project root (defaults to the current directory)')
    parser.add_argument('--repo', help='Project root')
    parser.add_argument('--client', action='append', choices=[*CLIENTS, 'all'], default=[],
                        help='MCP client to configure; repeat to select multiple clients')
    parser.add_argument('--mcp', action='store_true', help='Configure project clients: Claude Code, Cursor and VS Code')
    parser.add_argument('--config', type=Path, help='Override the config file for one selected client')
    parser.add_argument('--name', default='graphician', help='Registered MCP server name')
    parser.add_argument('--build', action='store_true', help='Build or refresh the index before registering')
    parser.add_argument('--dry-run', action='store_true', help='Preview paths and command without running or changing anything')
    parser.add_argument('--force', action='store_true', help='Replace an existing Graphician entry or managed hook')
    parser.add_argument('--agents', action='store_true', help='Merge a Graphician block into the project AGENTS.md')
    parser.add_argument('--hooks', action='store_true', help='Install automatic rebuild hooks in this Git repository')
    parser.add_argument('-d', '--db', default=argparse.SUPPRESS, help='Index path (defaults to PROJECT/graphician.db)')
    parser.add_argument('-v', '--verbose', action='store_true', default=argparse.SUPPRESS)


def _runtime_check(command: list[str], repo: Path, *, check_index: bool = False) -> None:
    requests = [
        {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
            'protocolVersion': '2024-11-05', 'capabilities': {},
            'clientInfo': {'name': 'graphician-installer', 'version': '1'}}},
        {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
        {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
    ]
    if check_index:
        requests.append({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {
            'name': 'status', 'arguments': {'no_hints': True}}})
    try:
        completed = subprocess.run(command, cwd=repo,
            input='\n'.join(json.dumps(r) for r in requests)+'\n',
            text=True, capture_output=True, timeout=30, check=False)
        replies = [json.loads(line) for line in completed.stdout.splitlines()]
        response = next((reply for reply in replies if isinstance(reply, dict) and reply.get('id') == 2), {})
        initialized = next((reply for reply in replies if isinstance(reply, dict) and reply.get('id') == 1), {})
        if 'protocolVersion' not in initialized.get('result', {}):
            raise ValueError('MCP initialization did not succeed')
        tools = {tool['name'] for tool in response.get('result', {}).get('tools', [])}
        if completed.returncode or not {'minimal_context', 'search_graph', 'impact_analysis'} <= tools:
            raise ValueError('MCP startup failed; reinstall Graphician with its required dependencies in this Python environment. '+completed.stderr[-2000:].strip())
        if check_index:
            indexed = next((reply for reply in replies if isinstance(reply, dict) and reply.get('id') == 3), {})
            result = indexed.get('result', {})
            if 'error' in indexed or result.get('isError') or not result.get('content'):
                raise ValueError('MCP could not read the selected index; use --build or select a current index')
            status = json.loads(result['content'][0]['text'])
            if 'error' in status or status.get('_index', {}).get('requires_rebuild'):
                raise ValueError('The selected index needs a refresh; use --build')
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f'MCP startup check failed: {exc}') from exc


def _agent_plan(repo: Path, database: Path) -> ConfigChange:
    path = repo/'AGENTS.md'
    before = path.read_bytes() if path.exists() else None
    source = before.decode('utf-8') if before is not None else ''
    start, end = '<!-- GRAPHICIAN_START -->', '<!-- GRAPHICIAN_END -->'
    block = f'''{start}
## Graphician

Use the Graphician MCP server for this project's index: `{database}`.
Start with `minimal_context(target="...", mode="review")`; use `detect_changes`
before reviewing edits. Expand with `impact_analysis`, `traverse_graph`, and
`review_context`. Use `gaps`, `bridge_nodes`, and `large_functions` to investigate
structural risks. Keep context requests bounded.
{end}'''
    if source.count(start) != source.count(end) or source.count(start) > 1:
        raise ValueError(f'{path} has malformed Graphician markers')
    if start in source:
        left, right = source.index(start), source.index(end)+len(end)
        if source.index(end) < left:
            raise ValueError(f'{path} has reversed Graphician markers')
        output = source[:left]+block+source[right:]
    else:
        output = source.rstrip()+'\n\n'+block+'\n' if source else block+'\n'
    mode = path.stat().st_mode & 0o777 if before is not None else 0o644
    return ConfigChange('agents', path, before, output.encode(), mode)


def _hook_plans(repo: Path, command: list[str], *, force: bool) -> list[ConfigChange]:
    completed = subprocess.run(['git', '-C', str(repo), 'rev-parse', '--git-path', 'hooks'],
                               capture_output=True, text=True, check=False)
    if completed.returncode:
        raise ValueError(f'{repo} is not a Git repository')
    hooks = Path(completed.stdout.strip())
    if not hooks.is_absolute():
        hooks = repo/hooks
    rebuild = [*command[:-1], 'rebuild', str(repo)]
    script = ('#!/bin/sh\n# Graphician managed hook\n'
              f'cd {shlex.quote(str(repo))} || exit 1\nexec {shlex.join(rebuild)}\n').encode()
    plans = []
    for name in ('post-commit', 'post-merge', 'post-checkout'):
        path = hooks/name
        before = path.read_bytes() if path.exists() else None
        if before is not None and before != script and not force:
            raise ValueError(f'{path} already exists; use --force to replace this hook')
        plans.append(ConfigChange('hooks', path, before, script, 0o755))
    return plans


def run_install(args: argparse.Namespace) -> dict[str, Any]:
    if args.repo and args.path and Path(args.repo).resolve() != Path(args.path).resolve():
        raise ValueError('Choose one project root: positional path or --repo')
    repo = Path(args.repo or args.path or '.').expanduser().resolve()
    if not repo.is_dir():
        raise ValueError(f'Project directory does not exist: {repo}')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', args.name):
        raise ValueError('Server name must start with a letter and contain letters, digits, underscores or hyphens')
    selected = list(dict.fromkeys(args.client))
    if 'all' in selected:
        selected = list(CLIENTS)
    if args.mcp and not selected:
        selected = ['claude', 'cursor', 'vscode']
    if not selected and not (args.hooks or args.agents):
        raise ValueError('Choose --client logician (or another client), --mcp, --agents, or --hooks')
    if args.config and len(selected) != 1:
        raise ValueError('--config requires exactly one --client')
    database = Path(args.db).expanduser().resolve() if args.db else repo/'graphician.db'
    if database.is_dir():
        raise ValueError(f'Database path is a directory: {database}')
    # Do not resolve this symlink: .venv/bin/python must retain its environment.
    executable = os.path.abspath(sys.executable)
    command = [executable, '-m', 'graphician', '--db', str(database), 'mcp-server']
    changes = [plan_registration(client, repo, command, name=args.name,
                                  override=args.config, force=args.force) for client in selected]
    if args.agents:
        changes.append(_agent_plan(repo, database))
    if args.hooks:
        changes.extend(_hook_plans(repo, command, force=args.force))
    if len({change.path for change in changes}) != len(changes):
        raise ValueError('Selected configuration files overlap; install each distinct format separately')
    result = {'server': args.name, 'database': str(database), 'command': command,
              'dry_run': args.dry_run, 'registrations': [
                  {'client': change.client, 'path': str(change.path),
                   'status': 'unchanged' if not change.changed else 'planned' if args.dry_run else 'installed'}
                  for change in changes]}
    if args.dry_run:
        return result
    _runtime_check(command, repo)
    if database.is_file():
        _validate_index(database, repo)
    if args.build:
        database.parent.mkdir(parents=True, exist_ok=True)
        completed = subprocess.run([*command[:-1], 'build', str(repo)], cwd=repo,
                                   text=True, stdout=sys.stderr, check=False)
        if completed.returncode:
            raise ValueError('Index build failed; no client configuration was changed')
    elif not database.is_file():
        raise ValueError(f'No index at {database}; add --build to create it, or select an existing --db')
    _validate_index(database, repo)
    _runtime_check(command, repo, check_index=True)
    write_changes(changes)
    return result


def _validate_index(database: Path, repo: Path) -> None:
    """Refuse another project's database before a build can modify it."""
    with closing(sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)) as connection:
        indexed_root = connection.execute("SELECT value FROM meta WHERE key='repository_root'").fetchone()
        if indexed_root is None or Path(indexed_root[0]).resolve() != repo:
            raise ValueError(f'{database} was not built for {repo}; select the matching index or a fresh --db')


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog='graphician')
    parser.add_argument('-d', '--db')
    parser.add_argument('-v', '--verbose', action='store_true')
    commands = parser.add_subparsers(dest='command', required=True)
    install = commands.add_parser('install', help='Register Graphician as an MCP server')
    add_install_arguments(install)
    args = parser.parse_args(arguments)
    try:
        result = run_install(args)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f'graphician install: {exc}\n')
    print(json.dumps(result, indent=2))
