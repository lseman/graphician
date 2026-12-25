"""A function passed as an argument links to where its parameter is called."""
from __future__ import annotations

from argparse import Namespace
from pathlib import Path

import pytest

from graphician.core import EdgeKind, Graph
from graphician.extraction.languages import LanguageRegistry
from graphician.extraction.pipeline import ExtractionPipeline
from graphician.extraction.python_callbacks import MAX_PASSED_FUNCTIONS
from graphician.interfaces import cli
from graphician.persistence.store import GraphStore


def _write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def _passed(graph: Graph) -> set[tuple[str, str]]:
    return {
        (graph.node(source).name, graph.node(target).name)
        for _, source, target, edge in graph.edges_of_kind(EdgeKind.CALLS)
        if edge.properties.get("resolved_from") == "call_placeholder::passed_function"
    }


def _build(root: Path, files: dict[str, str]) -> set[tuple[str, str]]:
    _write(root, files)
    return _passed(ExtractionPipeline(LanguageRegistry()).build(root))


HELPER = "def helper(value, fn=None, *, done=None):\n    fn(value)\n    if done:\n        done()\n"
WORK = "def work(value):\n    return value\n\ndef finish():\n    pass\n"


@pytest.mark.parametrize("call, expected", [
    ("helper(1, work)", {("helper", "work")}),
    ("helper(1, fn=work, done=finish)", {("helper", "work"), ("helper", "finish")}),
    ("helper(work, None)", set()),          # ``value`` is never called.
    ("helper(1, work(2))", set()),          # The result is passed, not the function.
    ("helper(*[1], work)", set()),          # The position is unknown.
    ("helper(1, unknown)", set()),
    ("other(1, work)", set()),
])
def test_arguments_are_matched_to_called_parameters(tmp_path: Path, call: str, expected: set) -> None:
    assert _build(tmp_path, {
        "helpers.py": HELPER, "work.py": WORK,
        "app.py": f"from helpers import helper\nfrom work import finish, work\n\ndef run():\n    {call}\n",
    }) == expected


def test_methods_defaults_forwarding_and_wrappers(tmp_path: Path) -> None:
    assert _build(tmp_path, {"app.py": '''
def one(): pass
def two(): pass
def three(): pass
def four(): pass

class Runner:
    def start(self, fn):
        fn()

    def go(self):
        self.start(self.job)

    def job(self): pass

def explicit(runner: Runner):
    Runner.start(runner, one)

def fallback(fn=two):
    fn()

def outer(fn):
    inner(fn)

def inner(callback):
    callback()

def decorate(fn):
    def wrapper():
        return fn()
    return wrapper

def run():
    outer(three)
    decorate(four)
'''}) == {("start", "job"), ("start", "one"), ("fallback", "two"), ("inner", "three"), ("wrapper", "four")}


def test_local_values_are_not_mistaken_for_functions(tmp_path: Path) -> None:
    assert _build(tmp_path, {"app.py": '''
def work(): pass

def helper(fn):
    fn()

def shadowed(work):
    helper(work)

def reassigned():
    work = 3
    helper(work)
'''}) == set()


def test_general_purpose_hooks_and_test_doubles_get_no_links(tmp_path: Path) -> None:
    names = [f"work{index}" for index in range(MAX_PASSED_FUNCTIONS + 1)]
    source = "def hook(fn):\n    fn()\n\ndef quiet(fn):\n    fn()\n\n"
    source += "".join(f"def {name}(): pass\n" for name in names)
    source += "def run():\n" + "".join(f"    hook({name})\n" for name in names)
    test = "from app import quiet\n\ndef fake(): pass\n\ndef test_quiet():\n    quiet(fake)\n"
    assert _build(tmp_path, {"app.py": source, "tests/test_app.py": test}) == set()


def test_updates_change_links_in_unedited_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    app = "from helpers import helper\nfrom work import finish, work\n\ndef run():\n    helper(1, {})\n"
    root = tmp_path / "project"
    _write(root, {"helpers.py": HELPER, "work.py": WORK, "app.py": app.format("work")})
    args = Namespace(path=str(root), db=str(tmp_path / "graph.db"), force=False)
    cli.cmd_build_full(args)
    for passed, expected in (("finish", {("helper", "finish")}), ("3", set()), ("work", {("helper", "work")})):
        _write(root, {"app.py": app.format(passed)})
        cli.cmd_update(args)
        with GraphStore(args.db) as store:
            assert _passed(store.load_graph()) == expected
