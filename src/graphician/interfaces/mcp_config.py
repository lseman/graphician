"""Plan MCP registrations without changing unrelated client configuration."""
from __future__ import annotations

import json
import os
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CLIENTS = ('logician', 'codex', 'claude', 'cursor', 'vscode')


@dataclass(frozen=True)
class ConfigChange:
    client: str
    path: Path
    before: bytes | None
    after: bytes
    mode: int = 0o600

    @property
    def changed(self) -> bool:
        return self.before != self.after


def config_path(client: str, repo: Path) -> Path:
    home = Path.home()
    if client == 'logician':
        explicit_mcp = os.environ.get('LOGICIAN_MCP_CONFIG')
        if explicit_mcp:
            return Path(explicit_mcp).expanduser()
        selected = os.environ.get('LOGICIAN_CONFIG')
        settings = Path(selected).expanduser() if selected else Path(os.environ.get('XDG_CONFIG_HOME') or home/'.config')/'logician/config.json'
        state = Path(os.environ.get('LOGICIAN_STATE_DIR') or Path(os.environ.get('XDG_DATA_HOME') or home/'.local/share')/'logician-python').expanduser()
        if not selected and not settings.exists() and (state/'config.json').is_file():
            raise ValueError('Logician has unmigrated settings; start Logician once before registering Graphician, or select its active --config explicitly')
        data = json.loads(settings.read_text()) if settings.exists() else {}
        if not isinstance(data, dict):
            raise ValueError(f'{settings} must contain a settings object')
        # Match Logician's current priority; do not hide servers in its state file.
        if 'mcp_servers' not in data and (state/'mcp.json').is_file():
            return state/'mcp.json'
        return settings
    if client == 'codex':
        return Path(os.environ.get('CODEX_HOME') or home/'.codex').expanduser()/'config.toml'
    return repo / {'claude': '.mcp.json', 'cursor': '.cursor/mcp.json', 'vscode': '.vscode/mcp.json'}[client]


def _without_comments(source: str) -> str:
    """Blank JSONC comments without shifting JSON decoder offsets."""
    chars = list(source)
    i = 0
    quoted = False
    while i < len(source):
        if quoted:
            if source[i] == '\\':
                i += 2
                continue
            if source[i] == '"':
                quoted = False
        elif source[i] == '"':
            quoted = True
        elif source.startswith('//', i):
            end = source.find('\n', i)
            end = len(source) if end < 0 else end
            chars[i:end] = ' ' * (end-i)
            i = end
            continue
        elif source.startswith('/*', i):
            end = source.find('*/', i+2)
            if end < 0:
                raise ValueError('Unclosed JSONC comment')
            end += 2
            chars[i:end] = ['\n' if c == '\n' else ' ' for c in source[i:end]]
            i = end
            continue
        i += 1
    return ''.join(chars)


def _jsonc(source: str) -> str:
    chars = list(_without_comments(source))
    quoted = False
    i = 0
    while i < len(chars):
        char = chars[i]
        if quoted:
            if char == '\\':
                i += 2
                continue
            if char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == ',':
            end = i+1
            while end < len(chars) and chars[end].isspace():
                end += 1
            if end < len(chars) and chars[end] in '}]':
                chars[i] = ' '
        i += 1
    return ''.join(chars)


def _object_pairs(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f'Duplicate JSON key: {name}')
        result[name] = value
    return result


def _members(source: str, start: int) -> tuple[dict[str, tuple[int, int]], int]:
    """Locate immediate object values in already validated normalized JSON."""
    decoder = json.JSONDecoder()
    i = start+1
    result: dict[str, tuple[int, int]] = {}
    while True:
        while source[i].isspace():
            i += 1
        if source[i] == '}':
            return result, i
        key, end = decoder.raw_decode(source, i)
        i = end
        while source[i].isspace():
            i += 1
        i += 1  # colon
        while source[i].isspace():
            i += 1
        _, end = decoder.raw_decode(source, i)
        result[key] = (i, end)
        i = end
        while source[i].isspace():
            i += 1
        if source[i] == ',':
            i += 1


def _render(value: Any, indent: str) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False).replace('\n', '\n'+indent)


def _put_json(source: str, normalized: str, start: int, key: str, value: Any) -> str:
    members, closing = _members(normalized, start)
    if key in members:
        left, right = members[key]
        line = source.rfind('\n', 0, left)+1
        indent = source[line:left]
        indent = indent[:len(indent)-len(indent.lstrip())]
        return source[:left]+_render(value, indent)+source[right:]
    line = source.rfind('\n', 0, closing)+1
    prefix = source[line:closing]
    start_line = source.rfind('\n', 0, start)+1
    parent_prefix = source[start_line:start]
    closing_indent = prefix if not prefix.strip() else parent_prefix[:len(parent_prefix)-len(parent_prefix.lstrip())]
    insertion = line if not prefix.strip() else closing
    indent = closing_indent+'  '
    addition = f'{indent}{json.dumps(key)}: {_render(value, indent)}\n'
    if insertion == closing:
        addition = '\n'+addition+closing_indent
    if members:
        end = list(members.values())[-1][1]
        uncommented = _without_comments(source)
        i = end
        while i < closing and uncommented[i].isspace():
            i += 1
        if uncommented[i] != ',':
            source = source[:end]+','+source[end:]
            insertion += 1
    return source[:insertion]+addition+source[insertion:]


def _merge_json(source: str, namespace: str, name: str, entry: dict[str, Any], *, force: bool, jsonc: bool) -> str:
    normalized = _jsonc(source) if jsonc else source
    data = json.loads(normalized, object_pairs_hook=_object_pairs)
    if not isinstance(data, dict):
        raise ValueError('Configuration must be an object')
    servers = data.get(namespace, {})
    if not isinstance(servers, dict):
        raise ValueError(f'{namespace} must be an object')
    if name in servers:
        if servers[name] == entry:
            return source
        if not force:
            raise ValueError(f'Server {name!r} already has different settings; use --force to replace that entry')
    start = len(normalized)-len(normalized.lstrip())
    root, _ = _members(normalized, start)
    if namespace in root:
        return _put_json(source, normalized, root[namespace][0], name, entry)
    return _put_json(source, normalized, start, namespace, {name: entry})


def plan_registration(client: str, repo: Path, command: list[str], *, name: str = 'graphician', override: Path | None = None, force: bool = False) -> ConfigChange:
    path = (override or config_path(client, repo)).expanduser().resolve()
    before = path.read_bytes() if path.exists() else None
    mode = stat.S_IMODE(path.stat().st_mode) if before is not None else 0o600
    entry: dict[str, Any] = {'command': command[0], 'args': command[1:]}
    if client in {'logician', 'codex'}:
        entry['cwd'] = str(repo)
    if client == 'vscode':
        entry['type'] = 'stdio'
    try:
        source = before.decode('utf-8') if before is not None else ''
        if client == 'codex':
            import tomlkit
            document = tomlkit.parse(source)
            servers = document.get('mcp_servers')
            if servers is None:
                document['mcp_servers'] = tomlkit.table()
                servers = document['mcp_servers']
            if not hasattr(servers, 'items'):
                raise ValueError('mcp_servers must be a table')
            if name in servers:
                if servers[name] == entry:
                    return ConfigChange(client, path, before, before or b'', mode)
                if not force:
                    raise ValueError(f'Server {name!r} already has different settings; use --force to replace that entry')
            servers[name] = entry
            output = tomlkit.dumps(document)
        else:
            namespace = 'mcp_servers' if client == 'logician' else 'servers' if client == 'vscode' else 'mcpServers'
            # Logician can also explicitly select a standalone MCP JSON file.
            if client == 'logician' and source:
                existing = json.loads(source)
                if isinstance(existing, dict) and 'mcpServers' in existing and 'mcp_servers' not in existing:
                    namespace = 'mcpServers'
            output = _merge_json(source or '{}\n', namespace, name, entry, force=force, jsonc=client=='vscode')
    except (ValueError, TypeError, UnicodeError) as exc:
        raise ValueError(f'{path}: {exc}') from exc
    return ConfigChange(client, path, before, output.encode('utf-8'), mode)


def write_changes(changes: list[ConfigChange]) -> None:
    """Detect edits made while staging and publish each file atomically."""
    staged: list[tuple[ConfigChange, Path]] = []
    try:
        for change in changes:
            if not change.changed:
                continue
            change.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=change.path.parent, prefix='.graphician-', delete=False) as stream:
                temporary = Path(stream.name)
                staged.append((change, temporary))
                stream.write(change.after)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, change.mode)
        for change, _ in staged:
            current = change.path.read_bytes() if change.path.exists() else None
            if current != change.before:
                raise ValueError(f'{change.path} changed during installation; retry')
        for change, temporary in staged:
            os.replace(temporary, change.path)
    finally:
        for _, temporary in staged:
            temporary.unlink(missing_ok=True)
