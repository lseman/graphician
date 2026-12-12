"""Independent guards for external fact and degraded-search adapters."""
import json
from pathlib import Path

from benchmarks.five_tool_check import normalize_gitnexus, query_status


def test_gitnexus_locations_are_zero_based_and_case_is_preserved():
    raw = {"nodes": [
        {"id": "A", "name": "Parse", "filePath": "src/a.py", "startLine": 0, "_label": "Function"},
        {"id": "B", "name": "parse", "filePath": "src/b.py", "startLine": 9, "_label": "Method"},
        {"id": "C", "name": "src", "filePath": "src", "startLine": None, "_label": "Folder"},
    ], "edges": [
        {"source": "A", "target": "B", "kind": "CALLS"},
        {"source": "B", "target": "C", "kind": "EXTENDS"},
    ]}
    result = normalize_gitnexus(raw, Path("/example"))
    assert [(n["name"], n["path"], n["line"]) for n in result["nodes"]] == [
        ("Parse", "src/a.py", 1), ("parse", "src/b.py", 10), ("src", "src", None),
    ]
    assert result["edges"] == [
        {"source": "A", "target": "B", "kind": "calls"},
        {"source": "B", "target": "C", "kind": "inherits"},
    ]


def test_disabled_search_is_not_counted_as_a_usable_fast_query(tmp_path):
    artifact = tmp_path / "query.stdout"
    artifact.write_text("GitNexus Query\n" + json.dumps({
        "definitions": [], "processes": [], "warning": "FTS extension failed to load",
    }))
    row = {"status": "ok", "stdout": str(artifact)}
    query_status("gitnexus", row)
    assert row["search_available"] is False
    assert row["result_count"] == 0


def test_empty_available_query_is_distinct_from_disabled_search(tmp_path):
    artifact = tmp_path / "query.stdout"
    artifact.write_text(json.dumps({"definitions": [], "processes": []}))
    row = {"status": "ok", "stdout": str(artifact)}
    query_status("gitnexus", row)
    assert row["search_available"] is True
    assert row["result_count"] == 0
