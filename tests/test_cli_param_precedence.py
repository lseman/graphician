import json

import pytest

from graphician.interfaces import cli
from graphician.interfaces.cli.arguments import create_parser


@pytest.mark.parametrize(("argv", "values", "expected"), [
    (["traverse", "root"], {"direction": "out", "max_depth": 1, "token_budget": 80},
     {"target": "root", "direction": "out", "max_depth": 1, "token_budget": 80}),
    (["traverse", "root", "--max-depth", "3"], {"max_depth": 1},
     {"target": "root", "direction": "both", "max_depth": 3, "token_budget": 1200}),
    (["review-context"], {"base": "main", "token_budget": 500},
     {"base": "main", "token_budget": 500, "max_lines_per_file": 200}),
    (["token-savings"], {"include_files": True}, {"mode": "json", "include_files": True}),
])
def test_generic_parameter_precedence(monkeypatch, argv, values, expected):
    args = create_parser().parse_args([*argv, "--params", json.dumps(values)])
    received = {}
    monkeypatch.setattr(cli, "cmd_tool", lambda args: received.update(json.loads(args.params)))
    cli.cmd_generic_operation(args)
    assert received == expected
