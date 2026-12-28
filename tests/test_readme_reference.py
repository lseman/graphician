import re
from pathlib import Path

from graphician.interfaces.cli.arguments import create_parser


def test_cli_reference_covers_registered_commands() -> None:
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    section = readme.split("## CLI Reference\n", 1)[1].split("\n## ", 1)[0]
    cells = re.findall(r"^\| ([^|]+) \|", section, re.MULTILINE)
    documented = set(re.findall(r"`([\w-]+)`", " ".join(cells)))
    commands = next(action for action in create_parser()._actions if action.dest == "command")
    assert documented == set(commands.choices)
