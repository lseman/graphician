"""A legacy standalone extension must not override the bundled native engine."""

import subprocess
import sys
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path

import pytest

import graphician._extract as extraction


def test_bundled_extension_precedes_legacy_site_package(tmp_path):
    package = Path(extraction.__file__).parent
    if not any((package / f"graphician_native{suffix}").exists() for suffix in EXTENSION_SUFFIXES):
        pytest.skip("no bundled extension")
    legacy = tmp_path / "graphician_native"
    legacy.mkdir()
    (legacy / "graphician_native.abi3.so").write_bytes(b"invalid legacy binary")
    subprocess.run([
        sys.executable, "-c",
        "import sys; sys.path.insert(0, sys.argv[1]); "
        "import graphician._extract as e; "
        "from pathlib import Path; assert e.available(); "
        "assert e._lib_path.parent == Path(e.__file__).parent",
        str(tmp_path),
    ], check=True, capture_output=True, text=True)
