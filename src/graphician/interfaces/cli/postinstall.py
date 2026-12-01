#!/usr/bin/env python3
"""Post-install hook for graphician.

This script runs automatically after `pip install graphician` or `pipx install graphician`.
It performs best-effort setup for Pi and Claude Code integrations:

1. Creates default GRAPHICIAN_DB_PATH environment variable in shell config
2. Prints setup instructions for Pi and Claude Code integration
3. Optionally installs MCP configs for a specific repository (if --repo flag is provided)

This script is designed to be non-blocking — any failures are silently ignored
so that the install process completes successfully.
"""

from __future__ import annotations

import os
import sys
from contextlib import suppress
from pathlib import Path


def get_shell_config() -> Path | None:
    """Detect the user's shell config file."""
    shell = os.environ.get("SHELL", "")
    if "zsh" in shell:
        return Path.home() / ".zshrc"
    elif "bash" in shell:
        return Path.home() / ".bashrc"
    return None


def setup_env_vars() -> None:
    """Add GRAPHICIAN_DB_PATH to shell config if not already present."""
    shell_config = get_shell_config()
    if not shell_config or not shell_config.exists():
        return

    db_path = str(Path.home() / ".graphician" / "default.db")
    env_line = f'export GRAPHICIAN_DB_PATH="{db_path}"'

    content = shell_config.read_text(encoding="utf-8")
    if "GRAPHICIAN_DB_PATH" in content:
        return  # Already configured

    with open(shell_config, "a", encoding="utf-8") as f:
        f.write(f"\n# Graphician MCP database path\n{env_line}\n")


def print_setup_instructions() -> None:
    """Print setup instructions for Pi and Claude Code integration."""
    db_path = str(Path.home() / ".graphician" / "default.db")

    print("\n" + "=" * 60)
    print("  graphician installed successfully!")
    print("=" * 60)
    print(f"\n  Database: {db_path}")
    print("\n  Next steps:")
    print("  1. Build a graph:  graphician build /path/to/project")
    print("  2. For MCP integration, run:")
    print("     graphician install --mcp --agents --repo /path/to/project")
    print("\n  Pi integration:")
    print("    - Add to your AGENTS.md: 'Use graphician for codebase navigation'")
    print("    - Or use the MCP server: python -m graphician mcp-server")
    print("\n  Claude Code integration:")
    print("    - Set GRAPHICIAN_DB_PATH env var to point to your database")
    print("    - Install the plugin from a clone of the repository:")
    print("      claude plugin marketplace add ./plugins")
    print("      claude plugin install graphician@graphician")
    print("=" * 60 + "\n")


def main() -> None:
    """Run post-install setup."""
    try:
        # Parse arguments
        args = sys.argv[1:]
        repo_path = None
        if "--repo" in args:
            idx = args.index("--repo")
            if idx + 1 < len(args):
                repo_path = Path(args[idx + 1])

        # Setup environment variables
        setup_env_vars()

        # Print instructions
        print_setup_instructions()

        # If --repo provided, install MCP configs
        if repo_path and repo_path.exists():
            try:
                from graphician.interfaces.cli.daemon import cmd_install
                db_path = Path.home() / ".graphician" / "default.db"
                result = cmd_install(
                    str(db_path),
                    str(repo_path),
                    force=False,
                    agents=True,
                    mcp=True,
                )
                if result.get("configs_installed"):
                    print(f"  Installed configs: {result['configs_installed']}")
            except Exception as e:  # noqa: BLE001 -- optional installer failures must not abort installation
                # Best effort — don't block install
                print(f"  Note: Could not auto-install MCP configs ({e})")

    except Exception as e:  # noqa: BLE001 -- postinstall must never block installation
        # Never block install on a postinstall failure
        with suppress(Exception):
            print(f"  Note: Postinstall hook skipped ({e})")


if __name__ == "__main__":
    main()
