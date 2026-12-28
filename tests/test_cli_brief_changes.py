import io
import json
import sys

from graphician.interfaces import cli
from graphician.interfaces.cli import response
from graphician.interfaces.cli.arguments import create_parser


def test_brief_changes_use_minimal_pages_without_losing_patch(tmp_path, monkeypatch, capsys):
    def analysis(graph, db_path, params):
        assert params["diff"] == "sample patch"
        return {"operation": "detect_changes", "changed_files": list(range(30))}

    monkeypatch.setattr(response, "analysis_for_params", analysis)
    for flags, expected in [([], 30), (["--brief"], 10)]:
        monkeypatch.setattr(sys, "stdin", io.StringIO("sample patch"))
        args = create_parser().parse_args(["--db", str(tmp_path / "g.db"), "detect-changes", *flags])
        cli.cmd_detect_changes(args)
        result = json.loads(capsys.readouterr().out)
        assert len(result["changed_files"]) == expected
        assert result["guardrails"]["pagination"]["changed_files"]["total"] == 30
        if flags:
            assert "_hints" not in result
