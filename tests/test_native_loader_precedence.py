"""A legacy standalone extension must not override the bundled native engine."""

import subprocess
import sys


def test_bundled_extension_precedes_legacy_site_package(tmp_path):
    legacy = tmp_path / "graphician_native"
    legacy.mkdir()
    (legacy / "graphician_native.abi3.so").write_bytes(b"invalid legacy binary")
    subprocess.run([
        sys.executable, "-c",
        "import sys; sys.path.insert(0, sys.argv[1]); "
        "import graphician._extract as e; "
        "from pathlib import Path; assert e.NativeGraph([], []).node_count == 0; "
        "assert e._lib_path.parent == Path(e.__file__).parent",
        str(tmp_path),
    ], check=True, capture_output=True, text=True)
