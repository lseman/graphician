# Community 88

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| _mcp_servers_config | function | src/graphician/interfaces/cli/daemon.py | 244-258 |
| get_shell_config | function | src/graphician/interfaces/cli/postinstall.py | 23-30 |
| setup_env_vars | function | src/graphician/interfaces/cli/postinstall.py | 33-47 |
| _install_mcp_configs | function | src/graphician/interfaces/cli/daemon.py | 191-241 |
| main | function | src/graphician/interfaces/cli/postinstall.py | 73-111 |
| cmd_install | function | src/graphician/interfaces/cli/daemon.py | 47-126 |
| Path.home | function | - | - |
| cmd_install | function | src/graphician/interfaces/cli/__init__.py | 1271-1274 |
| print_setup_instructions | function | src/graphician/interfaces/cli/postinstall.py | 50-70 |

## Execution Flows

- **flow::file::src/graphician/interfaces/cli/postinstall.py::main** (criticality: 0.95, depth: 3)
- **flow::file::src/graphician/interfaces/cli/__init__.py::cmd_install** (criticality: 0.85, depth: 3)

## Dependencies

### Outgoing

- `call::write_text` (6 edge(s))
- `call::mkdir` (5 edge(s))
- `call::exists` (4 edge(s))
- `call::append` (3 edge(s))
- `stub::import::pathlib::Path` (2 edge(s))
- `call::resolve` (2 edge(s))
- `stub::import::os::environ.get` (1 edge(s))
- `call::write` (1 edge(s))
- `call::read_text` (1 edge(s))
- `stub::import::json::dumps` (1 edge(s))
- `call::get` (1 edge(s))
- `call::index` (1 edge(s))
- `stub::import::contextlib::suppress` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `call::chmod` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/postinstall.py` (1 edge(s))
- `file::src/graphician/interfaces/cli/daemon.py` (1 edge(s))
