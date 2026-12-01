"""Pause cyclic garbage collection around bulk graph work.

Building, loading and saving a graph allocates millions of long-lived objects.
Each allocation burst triggers collections that rescan those objects and free
almost nothing; on a large repository this was about 30% of build time.
Reference counting still releases acyclic objects while collection is paused.
"""

from __future__ import annotations

import gc
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def gc_paused() -> Iterator[None]:
    """Disable the cyclic collector, restoring its previous state on exit.

    Usable as a context manager or as a function decorator.
    """
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if was_enabled:
            gc.enable()
