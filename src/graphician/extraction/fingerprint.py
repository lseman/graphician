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
    "graphician", "tree-sitter", "tree-sitter-language-pack", "tree-sitter-python",
    "tree-sitter-typescript", "tree-sitter-javascript", "tree-sitter-rust",
    "tree-sitter-java", "tree-sitter-cpp", "tree-sitter-go",
    "tree-sitter-ruby", "tree-sitter-php", "tree-sitter-c-sharp",
    "tree-sitter-kotlin", "tree-sitter-swift", "tree-sitter-lua",
)


def _artifact_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@lru_cache(maxsize=1)
def extraction_fingerprint() -> str:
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
    }
    dependencies: dict[str, str | None] = {}
    for name in _DEPENDENCIES:
        try:
            dependencies[name] = version(name)
        except PackageNotFoundError:
            dependencies[name] = None
    native_path = _extract._lib_path
    payload = {
        "format": 1, "python": list(sys.version_info[:2]), "sources": artifacts,
        "dependencies": dependencies, "native_available": _extract.HAS_RUST,
        "native_sha256": _artifact_hash(native_path) if _extract.HAS_RUST and native_path else None,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
