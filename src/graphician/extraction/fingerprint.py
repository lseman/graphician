"""Identify extraction code and backend artifacts used by a CLI build."""

from __future__ import annotations

import hashlib
import json
import sys
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .. import _extract

_DEPENDENCIES = (
    "tree-sitter", "tree-sitter-language-pack", "tree-sitter-python",
    "tree-sitter-typescript", "tree-sitter-javascript", "tree-sitter-rust",
    "tree-sitter-java", "tree-sitter-cpp", "tree-sitter-go",
    "tree-sitter-ruby", "tree-sitter-php", "tree-sitter-c-sharp",
    "tree-sitter-kotlin", "tree-sitter-swift", "tree-sitter-lua", "markdown-it-py",
)


def _artifact_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _fingerprint(stage: str) -> str:
    """Hash installed extraction sources, dependencies and the native artifact.

    Cached for the process lifetime: running processes must restart to load new
    code. Paths are relative to the package so installation location is irrelevant.
    This is an invalidation token, not an attestation of graph correctness.
    """
    package = Path(__file__).resolve().parent.parent
    artifacts = {
        path.relative_to(package).as_posix(): _artifact_hash(path)
        for directory in ("core", "extraction", "_extract", "analysis")
        for path in sorted((package / directory).rglob("*.py"))
        if _belongs_to_stage(path.relative_to(package), stage)
    }
    dependencies: dict[str, str | None] = {}
    for name in (() if stage == "search" else _DEPENDENCIES):
        try:
            dependencies[name] = version(name)
        except PackageNotFoundError:
            dependencies[name] = None
    native_path = _extract._lib_path
    payload = {
        "format": 2, "stage": stage, "python": list(sys.version_info[:2]), "sources": artifacts,
        "dependencies": dependencies, "native_available": stage != "search",
        "native_sha256": _artifact_hash(native_path) if stage != "search" and native_path else None,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _belongs_to_stage(path: Path, stage: str) -> bool:
    parts = path.parts
    if stage == "search":
        return parts[:2] == ("analysis", "search") or str(path) == "core/normalize.py"
    if parts[:2] == ("analysis", "search"):
        return False
    if stage == "parse":
        if parts[0] == "analysis":
            return False
        if parts[0] == "extraction" and (
            path.stem.startswith(("call_resolution", "type_resolution", "cross_language", "incremental"))
            or "library_stubs" in parts
        ):
            return False
    return True


@lru_cache(maxsize=1)
def extraction_fingerprint() -> str:
    """Identity of the resolved graph, excluding retrieval-only code."""
    return _fingerprint("resolve")


@lru_cache(maxsize=1)
def parser_fingerprint() -> str:
    """Identity of raw file fragments, independent of downstream resolution."""
    return _fingerprint("parse")


@lru_cache(maxsize=1)
def search_fingerprint() -> str:
    """Identity of persisted retrieval projections."""
    return _fingerprint("search")
