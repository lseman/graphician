"""Method calls resolve through inferred receiver types, never through guesses."""
from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from graphician.core import EdgeKind
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.interfaces import cli
from graphician.persistence.store import GraphStore

LIBRARY = '''
from __future__ import annotations
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TypeVar
T = TypeVar("T", bound="Store")

class Graph:
    def size(self): return 1
    def walk(self) -> Iterator[tuple[int, Item]]: ...

class Item:
    def size(self): return 2
    def label(self): return ""

class Store:
    def __init__(self, graph: Graph) -> None:
        self.current = graph
        self.items: dict[str, Item] = {}
    def __enter__(self: T) -> T: return self
    def __exit__(self, *args): ...
    @property
    def latest(self) -> Graph | None: return self.current
    def load(self) -> "Graph": ...
    def size(self): return 3

class Cached(Store):
    def load(self): return super().load()

@contextmanager
def opened() -> Iterator[Store]:
    yield Store(Graph())

def make():
    store = Store(Graph())
    return store

SHARED = make()
'''


def _calls(root: Path, caller: str) -> set[str]:
    graph = ExtractionPipeline(LanguageRegistry()).build(root)
    source = next(nid for nid, node in graph.nodes() if node.qualified_name.endswith("::" + caller)
                  and not node.qualified_name.startswith("call::"))
    names = {target.qualified_name for nid, edge in graph.out_neighbors(source)
             if edge.kind is EdgeKind.CALLS and (target := graph.node(nid)) is not None}
    return {name.split("lib.py::")[-1] for name in names if not name.startswith(("call::", "stub::"))}


@pytest.mark.parametrize(("body", "expected"), [
    ("with Store(Graph()) as s:\n        s.load()", "Store::load"),
    ("with opened() as s:\n        s.load()", "Store::load"),
    ("s = make()\n    s.size()", "Store::size"),
    ("make().load().size()", "Graph::size"),
    ("make().current.size()", "Graph::size"),
    ("make().latest.size()", "Graph::size"),
    ("for _, item in Graph().walk():\n        item.size()", "Item::size"),
    ("for item in make().items.values():\n        item.size()", "Item::size"),
    ("make().items['a'].size()", "Item::size"),
    ("Cached(Graph()).size()", "Store::size"),
    ("SHARED.size()", "Store::size"),
    ("x = None\n    if x is None:\n        x = Item()\n    x.size()", "Item::size"),
])
def test_receivers_are_typed_through_project_evidence(tmp_path, body, expected):
    (tmp_path / "lib.py").write_text(LIBRARY)
    (tmp_path / "app.py").write_text(
        f"from lib import SHARED, Cached, Graph, Item, Store, make, opened\n\ndef run():\n    {body}\n")
    assert expected in _calls(tmp_path, "run")


@pytest.mark.parametrize("body", [
    "x = {}\n    x.size()",
    "for x in unknown():\n        x.size()",
])
def test_uncertain_receivers_stay_unresolved(tmp_path, body):
    (tmp_path / "lib.py").write_text(LIBRARY)
    (tmp_path / "app.py").write_text(
        f"from lib import Graph, Item\n\ndef run(flag, unknown):\n    {body}\n")
    assert not {name for name in _calls(tmp_path, "run") if name.endswith("::size")}


def test_super_skips_the_calling_class(tmp_path):
    (tmp_path / "lib.py").write_text(LIBRARY)
    assert _calls(tmp_path, "Cached::load") == {"Store::load"}


def test_iterator_returning_itself_terminates(tmp_path):
    (tmp_path / "lib.py").write_text(
        "class Loop:\n    def __iter__(self): return self\n    def __next__(self): return self.make()\n"
        "    def make(self): return self.make()\n"
        "def run():\n    for item in Loop():\n        item.make()\n")
    _calls(tmp_path, "run")


FIXTURE = "import pytest\nfrom lib import Graph, Item\n\n@pytest.fixture\ndef subject():\n    yield {}()\n"


def test_fixtures_type_test_parameters_and_updates_match_a_clean_build(tmp_path, monkeypatch):
    monkeypatch.delenv("GRAPHICIAN_INCREMENTAL", raising=False)
    root = tmp_path / "project"
    root.mkdir()
    (root / "lib.py").write_text(LIBRARY)
    (root / "conftest.py").write_text(FIXTURE.format("Graph"))
    (root / "test_app.py").write_text("def test_subject(subject):\n    assert subject.size()\n")
    args = Namespace(path=str(root), db=str(tmp_path / "graph.db"), force=False)
    cli.cmd_build_full(args)

    def edges(db: str) -> list[str]:
        with GraphStore(db) as store:
            graph = store.load_graph()
        name = {nid.value: node.qualified_name for nid, node in graph.nodes()}
        return sorted(json.dumps([name[a], name[b], edge.kind, edge.properties], sort_keys=True)
                      for _, a, b, edge in graph.edge_records())

    def called() -> set[str]:
        return {row.split("lib.py::")[1].split('"')[0] for row in edges(args.db)
                if "test_subject" in row and '"calls"' in row and "lib.py::" in row}

    assert called() == {"Graph::size"}
    (root / "conftest.py").write_text(FIXTURE.format("Item"))
    cli.cmd_update(args)
    assert called() == {"Item::size"}
    clean = Namespace(path=str(root), db=str(tmp_path / "clean.db"), force=False)
    cli.cmd_build_full(clean)
    assert edges(args.db) == edges(clean.db)
