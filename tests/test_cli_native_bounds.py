import sys

import pytest

from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser


@pytest.mark.parametrize("command", [
    ["paths", "a", "b", "--top"],
    ["paths", "a", "b", "--max-hops"],
    ["flows", "--top"],
    ["risk", "--top"],
])
@pytest.mark.parametrize("value", ["-1", str(1 << 100)])
def test_out_of_range_counts_fail_before_database_access(tmp_path, capsys, monkeypatch, command, value):
    db = tmp_path / "unused.db"
    monkeypatch.setattr(sys, "argv", ["graphician", "--db", str(db), *command, value])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2
    error = capsys.readouterr().err
    assert command[-1] in error
    assert "Traceback" not in error
    assert not db.exists()


def test_paths_accept_zero_bounds():
    args = create_parser().parse_args(["paths", "a", "b", "--top", "0", "--max-hops", "0"])
    assert args.top == args.max_hops == 0
