"""Size numeric thread pools for short queries.

BLAS and OpenMP read these variables when first loaded, so call
:func:`limit_math_threads` before anything imports NumPy or PyTorch.
"""

from __future__ import annotations

import contextlib
import os

_SERVER_THREADS = 4
_SERVERS = frozenset({"mcp-server", "serve"})
# Bulk encoding and long-running workers benefit from the libraries' defaults.
_UNLIMITED = frozenset({"daemon", "embed", "embed-external", "eval", "watch", "worker"})


def limit_math_threads(maximum: int) -> None:
    """Cap math threads unless the user already chose a value."""
    if "OMP_NUM_THREADS" in os.environ or "MKL_NUM_THREADS" in os.environ:
        return
    cpus = os.cpu_count() or 1
    if hasattr(os, "sched_getaffinity"):
        with contextlib.suppress(OSError):
            cpus = len(os.sched_getaffinity(0))
    os.environ["OMP_NUM_THREADS"] = str(max(1, min(maximum, cpus)))


def limit_command_threads(command: str | None) -> None:
    """Apply the default for ``command``. One query gains nothing from a pool."""
    if command not in _UNLIMITED:
        limit_math_threads(_SERVER_THREADS if command in _SERVERS else 1)
