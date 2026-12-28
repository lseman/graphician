import sys

import pytest

from graphician.interfaces import cli


@pytest.mark.parametrize("command", [["gaps"], ["tool", "gaps"]])
@pytest.mark.parametrize("raw", ["{", "[]", "null", "false", "0", '""'])
def test_invalid_params_fail_before_opening_db(tmp_path, monkeypatch, capsys, command, raw):
    db = tmp_path / "unused.db"
    monkeypatch.setattr(sys, "argv", ["graphician", "--db", str(db), *command, "--params", raw])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    assert "--params" in capsys.readouterr().err
    assert not db.exists()
