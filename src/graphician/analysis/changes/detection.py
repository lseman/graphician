"""Change detection: parse diffs and find affected symbols."""

from __future__ import annotations

import ast
import logging
import re
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from ...core.graph import Graph
from ...core.node import NodeKind
from ...extraction.flows import flow_index
from .types import Change

logger = logging.getLogger(__name__)


@dataclass
class DiffHunk:
    """A hunk with inclusive old/new ranges; zero counts denote empty ranges."""
    file_path: str
    line_start: int
    line_end: int
    change_type: str
    content: str
    old_file_path: str | None = None
    old_line_start: int = 0
    old_line_end: int = 0
    old_count: int = 0
    new_count: int = 0


def _git_path(value: str, *, prefixed: bool = True) -> str:
    """Decode Git's C-quoted UTF-8 paths without interpreting shell syntax."""
    value = value.split("\t", 1)[0]
    if value.startswith('"'):
        value = ast.literal_eval(value)
        with suppress(UnicodeEncodeError):
            value = value.encode("latin1").decode("utf-8", errors="surrogateescape")
    return value[2:] if prefixed and value.startswith(("a/", "b/")) else value


def _parse_diff(diff_text: str) -> list[DiffHunk]:
    """Parse unified Git patches, preserving each hunk and metadata-only changes."""
    hunks: list[DiffHunk] = []
    path: str | None = None
    old_path: str | None = None
    kind = "modified"
    header: tuple[int, int, int, int] | None = None
    lines: list[str] = []
    file_has_hunks = False

    def flush_hunk() -> None:
        nonlocal header, lines, file_has_hunks
        if path is not None and header is not None:
            old_start, old_count, start, count = header
            hunks.append(DiffHunk(
                path, start, start + max(count - 1, 0), kind, "\n".join(lines),
                old_path, old_start, old_start + max(old_count - 1, 0), old_count, count,
            ))
            file_has_hunks = True
        header, lines = None, []

    def flush_file() -> None:
        flush_hunk()
        if path is not None and not file_has_hunks:
            hunks.append(DiffHunk(path, 0, 0, kind, "", old_path))

    # Git separates patch records with LF. Unicode separators can be source text.
    for line in diff_text.split("\n"):
        line = line.removesuffix("\r")
        if line.startswith("diff --git "):
            flush_file()
            path, old_path = None, None
            kind, file_has_hunks = "modified", False
            # ---/+++ headers below are authoritative for patches with hunks.
            match = re.match(r'diff --git (".*?"|a/.*?) (".*"|b/.*)$', line)
            if match:
                old_path, path = _git_path(match[1]), _git_path(match[2])
        elif line.startswith("@@ "):
            flush_hunk()
            match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
            if match:
                header = (int(match[1]), int(match[2] or 1),
                          int(match[3]), int(match[4] or 1))
        elif header is not None:
            if line.startswith(("+", "-", " ")):
                lines.append(line)
        elif line.startswith("--- "):
            value = _git_path(line[4:])
            if value != "/dev/null":
                old_path = value
        elif line.startswith("+++ "):
            value = _git_path(line[4:])
            if value != "/dev/null":
                path = value
        elif line.startswith("new file mode "):
            kind = "added"
        elif line.startswith("deleted file mode "):
            kind = "removed"
        elif line.startswith("rename from "):
            old_path, kind = _git_path(line[12:], prefixed=False), "renamed"
        elif line.startswith("rename to "):
            path = _git_path(line[10:], prefixed=False)
    flush_file()
    return hunks


def _find_affected_symbols(graph: Graph, hunk: DiffHunk) -> list:
    """Find symbols affected by a diff hunk."""
    affected = []

    # Look for function/class definitions in the changed region
    for _nid, node in graph.nodes():
        if (
            node.source_uri in (hunk.file_path, hunk.old_file_path)
            and node.line_start
            and node.line_end
            and (
                (hunk.new_count > 0 and node.line_start <= hunk.line_end
                 and node.line_end >= hunk.line_start)
                or (hunk.old_count > 0 and node.line_start <= hunk.old_line_end
                    and node.line_end >= hunk.old_line_start)
                or (hunk.old_count == hunk.new_count == 0)
            )
        ):
            affected.append(node)

    return affected


def _compute_change_risk(graph: Graph, hunk: DiffHunk, affected: list) -> float:
    """Compute risk score for a change."""
    if not affected:
        return 0.0

    risk = 0.0
    for node in affected:
        # Functions and classes are more risky
        if node.kind in (NodeKind.FUNCTION, NodeKind.METHOD):
            risk += 1.0
        elif node.kind == NodeKind.CLASS:
            risk += 2.0

        # Check if the symbol has callers
        nid = graph.find_by_qname(node.qualified_name)
        callers = list(graph.in_neighbors(nid)) if nid is not None else []
        if callers:
            risk += 0.5

    return min(risk, 10.0)


def _find_affected_flows(
    graph: Graph,
    changes: list[Change],
) -> list[dict[str, Any]]:
    """Find flows affected by changes."""
    affected = []
    for flow in flow_index(graph).flows:
        for member in flow.members:
            member_node = graph.node(member)
            if member_node:
                for change in changes:
                    if change.affected_symbols and member_node.qualified_name in change.affected_symbols:
                        affected.append({
                            "flow": flow.qualified_name,
                            "entry": flow.properties.get("entry_qualified_name"),
                            "affected_change": change.file_path,
                        })
                        break
    return affected[:20]


def detect_changes(
    graph: Graph,
    diff_text: str,
    base: str | None = None,
    max_depth: int = 2,
) -> dict[str, Any]:
    """Detect changes from a Git diff text.

    Maps diff hunks to graph symbols and computes risk scores.
    """
    hunks = _parse_diff(diff_text)
    changes: list[Change] = []

    for hunk in hunks:
        # Find affected symbols in the changed region
        affected = _find_affected_symbols(graph, hunk)
        risk = _compute_change_risk(graph, hunk, affected)

        change = Change(
            file_path=hunk.file_path,
            line_start=hunk.line_start,
            line_end=hunk.line_end,
            change_type=hunk.change_type,
            content=hunk.content[:200],  # Truncate for response
            affected_symbols=[s.qualified_name for s in affected],
            risk_score=risk,
        )
        changes.append(change)

    # Find affected flows
    affected_flows = _find_affected_flows(graph, changes)

    return {
        "changes": [
            {
                "file": c.file_path,
                "line_range": f"{c.line_start}-{c.line_end}",
                "type": c.change_type,
                "content": c.content,
                "affected_symbols": c.affected_symbols,
                "risk_score": round(c.risk_score, 4),
            }
            for c in changes
        ],
        "affected_flows": affected_flows,
        "total_changes": len(changes),
        "max_risk": max((c.risk_score for c in changes), default=0.0),
    }
