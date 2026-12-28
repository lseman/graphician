import json
import sys

import pytest

from graphician.interfaces import cli


@pytest.mark.parametrize("top", ["0", "501"])
def test_git_risk_bounds_fail_before_opening_store(tmp_path, capsys, monkeypatch, top):
    db = tmp_path / "unused.db"
    monkeypatch.setattr(sys, "argv", [
        "graphician", "--db", str(db), "risk", "--base", "HEAD", "--top", top,
    ])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    assert "--top" in capsys.readouterr().err
    assert not db.exists()


def test_non_git_risk_still_accepts_zero(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", [
        "graphician", "--db", str(tmp_path / "graph.db"), "risk", "--top", "0",
    ])
    cli.main()
    assert json.loads(capsys.readouterr().out)["risk_scores"] == []
