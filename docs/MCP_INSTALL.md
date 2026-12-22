# Install Graphician as an MCP server

Run this from the project you want Graphician to index:

```sh
graphician install --client logician --build
```

The command checks that the installed MCP server starts, builds the selected
project's index, checks that the server can read that index, and registers it.
It uses the Python environment running `graphician install`; no client needs to
activate that environment or find `graphician` on its PATH.

`--build` creates or refreshes `PROJECT/graphician.db`. Omit it when that index
already exists and is current. An explicit `--db` is resolved relative to your
working directory, like other Graphician commands. A database belonging to a
different project is rejected before it can be rebuilt.

```sh
# Another project and an explicit database
graphician --db /work/api/graphician.db install --client logician --repo /work/api --build

# Several clients; each registration is previewed without launching or writing
graphician install --client logician --client codex --dry-run

# Every supported client
graphician install --client all --build

# Distinct names for several projects in a user's client settings
graphician install --client logician --name graphician-api --repo /work/api --build
```

The registered command is an argument array, including absolute interpreter and
database paths. Spaces and quotes do not become shell syntax. Each registration
serves a **specific project's index**, including when its client starts elsewhere.

## Clients and locations

| Client | Default configuration | MCP collection |
|---|---|---|
| Logician | `$LOGICIAN_CONFIG` or `$XDG_CONFIG_HOME/logician/config.json`, default `~/.config/logician/config.json` | `mcp_servers` |
| Codex | `$CODEX_HOME/config.toml`, default `~/.codex/config.toml` | `[mcp_servers.NAME]` |
| Claude Code | `PROJECT/.mcp.json` | `mcpServers` |
| Cursor | `PROJECT/.cursor/mcp.json` | `mcpServers` |
| VS Code, editor-managed configuration | `PROJECT/.vscode/mcp.json` | `servers`, with `type = "stdio"` |

Logician's explicit `LOGICIAN_MCP_CONFIG` takes precedence when set. The installer
honors its selected standalone file and existing supported collection format.
If settings have no `mcp_servers` collection and Logician already uses
`STATE/mcp.json`, registration updates that active file. `STATE` follows
`LOGICIAN_STATE_DIR` or the XDG data directory. Unmigrated legacy settings are
reported so they cannot be hidden by a new configuration file.
`--mcp` selects the three project clients (Claude Code, Cursor and VS Code),
without writing user-wide Logician or Codex settings.

Provider references: [Codex MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=cli),
[Claude Code project configuration](https://code.claude.com/docs/en/mcp),
[VS Code MCP configuration](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).
The VS Code target here is its editor-managed configuration; portable Copilot
harness configuration is a separate client surface. Logician integration was
verified against its local `config.py`, `mcp_cli.py`, and real CLI.

Override a single client's configuration for a custom installation or isolated
test. The client must itself be configured to load that non-default file:

```sh
graphician install --client logician --config /tmp/logician.json --build
logician mcp --config /tmp/logician.json tools graphician
logician mcp --config /tmp/logician.json call graphician search_graph '{"query":"my_function"}'
```

Client reload or restart may be needed before newly registered tools appear.
Project-scoped configuration also follows the client's normal project-loading
rules. The installer does not change those client policies.

## Existing configurations

Only the selected server entry is changed. Other servers, model settings, and
credentials outside the selected entry remain intact. Codex TOML comments and VS Code JSONC comments and
trailing commas are preserved. Identical entries are left untouched, including
their file modification times. A differing entry with the same name requires
`--force`; that replaces only that entry.

Malformed JSON/TOML, duplicate JSON keys, conflicting entries, and edits made
while files are staged are reported instead of silently replacing the file.
All selected files are parsed and planned before a server is launched or a
configuration is written. Writes are staged and each file is published with an
atomic replacement. This is not a cross-file transaction: an OS failure during
publication can leave an earlier file installed; rerunning is idempotent.

MCP initialization and an actual `status` tool request check the selected runtime
and index. Missing dependencies, incompatible databases, stale indexes, failed
builds, or unreadable indexes stop registration. `--dry-run` only renders the
plan; it does not test the runtime, build an index, or write files.

## Optional project files

```sh
# Preserve existing AGENTS.md content and add/update a managed Graphician block
graphician install --client logician --build --agents

# Explicitly install Git rebuild hooks too
graphician install --client logician --build --hooks
```

Neither is implicit. Git is unnecessary for MCP-only installation. Hook locations
come from Git, including worktrees and configured hook directories. Existing
hooks are preserved unless `--force` is supplied. Hook commands use the selected
interpreter, project, and database with shell quoting.

The old installer wrote `CLAUDE.md` instead of registering Claude Code, wrote a
VS Code file with the wrong collection name, generated an unused Codex command
file, and overwrote complete client configs. Those writers and the inaccurate
standalone post-install helper have been replaced. Installation does not edit
shell startup files or claim that package installation runs a post-install hook.

## Validation

The installer has 33 tests covering client formats, preservation, conflicts,
index checks, hooks, and an actual MCP build/search workflow. The complete Python
suite passes 1,936 tests. An isolated registration was also loaded by the real
Logician CLI: tool discovery and a `search_graph` call both succeeded.
