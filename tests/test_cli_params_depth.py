import pytest

from graphician.interfaces.cli.arguments import create_parser


def test_excessive_parameter_nesting_is_a_usage_error(capsys):
    depth = 10_000
    raw = '{"items":' + "[" * depth + "]" * depth + "}"
    with pytest.raises(SystemExit) as error:
        create_parser().parse_args(["gaps", "--params", raw])
    assert error.value.code == 2
    assert "--params" in capsys.readouterr().err
