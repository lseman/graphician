"""Inventory experimental analyzer support; does not measure semantic accuracy."""

from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import subprocess
import tokenize
from collections import Counter
from pathlib import Path

from graphician.analysis import python_statement_slice
from graphician.analysis.python_statement_slice import (
    StatementAnalysisLimitError,
    backward_return_slice,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.repository.resolve()
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.py"], cwd=root,
    ).decode().split("\0")
    records = []
    manifest = []
    parse_errors = []
    for relative in sorted(filter(None, files)):
        path = root / relative
        raw = path.read_bytes()
        manifest.append({"path": relative, "sha256": hashlib.sha256(raw).hexdigest()})
        try:
            # Match Python's declared source encoding without importing target code.
            tree = compile(raw, relative, "exec", flags=ast.PyCF_ONLY_AST)
            with tokenize.open(path) as stream:
                source = stream.read()
        except (SyntaxError, UnicodeError) as error:
            parse_errors.append({"path": relative, "error": type(error).__name__})
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            snippet = ast.get_source_segment(source, node) or ""
            record = {"path": relative, "name": node.name, "line": node.lineno,
                      "source_sha256": hashlib.sha256(snippet.encode()).hexdigest()}
            try:
                result = backward_return_slice(snippet, node.name)
                record.update(status=result["analysis_status"], unsupported=result["unsupported"],
                              work_steps=result["work_steps"], nodes=result["analysis_node_count"],
                              slice_node_kinds=dict(Counter(node["kind"] for node in result["nodes"])),
                              returned_parameter_names=result["parameter_names"])
            except StatementAnalysisLimitError:
                record.update(status="budget_exhausted")
            except (SyntaxError, ValueError, RecursionError) as error:
                record.update(status="unavailable", error=type(error).__name__)
            records.append(record)
    analyzer = Path(inspect.getfile(python_statement_slice))
    report = {
        "format_version": 1,
        "purpose": "development support inventory, not correctness or repository accuracy",
        "source_execution": False,
        "scope": "all tracked Python files, including tests and nested functions",
        "source_scope": "full source function snippets; stored snapshot caps are not tested",
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root).decode().strip(),
        "tracked_worktree_status": subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"], cwd=root,
        ).decode(),
        "analyzer_sha256": hashlib.sha256(analyzer.read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "corpus_manifest_sha256": hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest(),
        "files": manifest,
        "parse_errors": parse_errors,
        "statuses": dict(Counter(record["status"] for record in records)),
        "unsupported": dict(Counter(tag for record in records for tag in record.get("unsupported", []))),
        "functions": records,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("commit", "statuses", "unsupported", "parse_errors")}))


if __name__ == "__main__":
    main()
