"""Simple CLI requests must not initialize numerical analysis runtimes."""

import subprocess
import sys


def test_cli_import_defers_numerical_and_networkx_dependencies():
    subprocess.run([
        sys.executable, "-c",
        "import sys; import graphician.interfaces.cli; "
        "assert 'numpy' not in sys.modules; assert 'networkx' not in sys.modules",
    ], check=True, capture_output=True, text=True)


def test_lazy_analysis_exports_remain_discoverable_and_importable():
    subprocess.run([
        sys.executable, "-c",
        "import graphician.analysis as a; "
        "assert set(a.__all__) <= set(dir(a)); "
        "from graphician.analysis import *; "
        "assert callable(compute_impact); assert callable(hybrid_search)",
    ], check=True, capture_output=True, text=True)
