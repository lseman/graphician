"""Check documented CLI syntax without executing examples or shell expansions."""

import json
import re
import shlex
from pathlib import Path

import pytest

from graphician.interfaces.cli.arguments import create_parser

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
EXAMPLES = re.findall(r"^graphician (.+)$", README, re.MULTILINE)
EXAMPLES.extend(re.findall(r"`graphician ([^`\n]+)`", README))


@pytest.mark.parametrize("example", EXAMPLES)
def test_readme_command(example: str) -> None:
    args = create_parser().parse_args(shlex.split(example))
    if args.command == "tool":
        assert isinstance(json.loads(args.params), dict)
