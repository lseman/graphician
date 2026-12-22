"""Daemon and git hooks installation for Graphician.

Provides:
- ``cmd_daemon``: multi-repo watch daemon (add/start/status)
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Config paths
_DAEMON_CONFIG_DIR = Path.home() / ".graphician"
_DAEMON_REPOS_FILE = _DAEMON_CONFIG_DIR / "repos.json"


def cmd_daemon(command: str, db_path: str, path: str = "", alias: str = "",
               interval: int = 30) -> dict[str, Any]:
    """Execute a daemon command.

    Args:
        command: One of "add", "start", "status".
        db_path: Path to the Graphician SQLite database.
        path: Repository path (required for "add" and "start").
        alias: Repository alias (optional for "add").
        interval: Poll interval in seconds (for "start").

    Returns:
        Result dict.
    """
    if command == "add":
        return _daemon_add(db_path, path, alias)
    elif command == "status":
        return _daemon_status()
    elif command == "start":
        return _daemon_start(db_path, path or str(Path.cwd()), interval)
    else:
        return {"error": f"Unknown daemon command: {command}"}


# ── Daemon implementation ──────────────────────────────────────────


def _daemon_add(db_path: str, path: str, alias: str) -> dict[str, Any]:
    """Register a repository with the daemon."""
    repo_path = Path(path).resolve()
    if not repo_path.exists():
        return {"error": f"Path does not exist: {repo_path}"}

    if not alias:
        alias = repo_path.name or "repo"

    repos = _load_daemon_repos()
    repos.append({"alias": alias, "path": str(repo_path)})
    _save_daemon_repos(repos)

    return {"registered": str(repo_path), "alias": alias}


def _daemon_status() -> dict[str, Any]:
    """Show registered repositories."""
    return {"repos": _load_daemon_repos()}


def _daemon_start(db_path: str, path: str, interval: int) -> dict[str, Any]:
    """Start the daemon (returns config, caller runs the loop).

    Returns the list of repos and poll interval for the caller to
    execute the watch loop.
    """
    repos = _load_daemon_repos()
    if not repos:
        return {"error": "No repositories registered; run 'daemon add <path>' first"}

    paths = [r["path"] for r in repos]
    return {
        "repos": paths,
        "db_path": db_path,
        "interval": max(interval, 1),
        "repo_count": len(repos),
    }


def _load_daemon_repos() -> list[dict[str, str]]:
    """Load registered daemon repos from config file."""
    if _DAEMON_REPOS_FILE.exists():
        try:
            return json.loads(_DAEMON_REPOS_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return []
    return []


def _save_daemon_repos(repos: list[dict[str, str]]) -> None:
    """Save registered daemon repos to config file."""
    _DAEMON_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    _DAEMON_REPOS_FILE.write_text(json.dumps(repos, indent=2), encoding="utf-8")
