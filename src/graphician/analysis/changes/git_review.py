"""Git-backed review analysis. Never equate unavailable mapping with a clean diff."""

from __future__ import annotations

import hashlib
import subprocess
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from ...core.edge import EdgeKind
from ...core.graph import Graph
from ...core.id import NodeId
from ...core.node import NodeKind
from ..reach_from_tests import nearest_tests
from .detection import DiffHunk, _parse_diff

_SYMBOLS = {NodeKind.FUNCTION, NodeKind.METHOD, NodeKind.CLASS}
_DEPENDENCIES = {EdgeKind.CALLS, EdgeKind.IMPORTS, EdgeKind.DEPENDS_ON,
                 EdgeKind.INHERITS, EdgeKind.IMPLEMENTS}
# Listing every test of a well-covered symbol crowds out the rest of a review.
_MAX_TESTS = 10
_MAX_INDIRECT_TESTS = 3
_MODES = {"worktree", "committed", "staged", "unstaged"}


def _git(root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "--no-pager", "-C", str(root), *args],
        capture_output=True, check=False, timeout=30,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip() or "Git failed")
    return result.stdout


def _read(root: Path, relative: str) -> bytes | None:
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        return None
    try:
        return path.read_bytes()
    except OSError:
        return None


def _digest(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


def _empty(base: str, mode: str) -> dict[str, Any]:
    return {
        "operation": "detect_changes", "base": base, "mode": mode,
        "changed_files": [], "changed_ranges": [], "changed_symbols": [],
        "changed_nodes": [], "temporal": None, "impacted": [],
        "test_coverage": {"covered": [], "missing": [], "missing_count": 0},
        "affected_flows": {"hits": [], "total": 0, "truncated": False},
        "risk_score": None, "risk": "unknown", "risk_assessments": [],
        "mapping_precision": "none", "analysis_state": "unavailable",
        "warnings": [], "suggested_next_tools": ["review_context", "impact", "traverse"],
    }


def _collect_diff(root: Path, base: str, mode: str) -> tuple[str, str, str | None]:
    base_sha = _git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
    options = ["diff", "--no-ext-diff", "--no-textconv", "--unified=0", "--find-renames", "--relative"]
    if mode == "committed":
        args = [*options, base_sha, "HEAD", "--"]
        old_revision, new_revision = base_sha, "HEAD"
    elif mode == "staged":
        args = [*options, "--cached", "HEAD", "--"]
        old_revision, new_revision = "HEAD", ""
    elif mode == "unstaged":
        args = [*options, "--"]
        old_revision, new_revision = "", None
    else:
        args = [*options, base_sha, "--"]
        old_revision, new_revision = base_sha, None
    return _git(root, *args).decode("utf-8", errors="replace"), old_revision, new_revision


def _blob(root: Path, revision: str, path: str) -> bytes | None:
    try:
        return _git(root, "show", f"{revision}:./{path}")
    except ValueError:
        return None


def _range_json(hunk: DiffHunk) -> dict[str, Any]:
    return {
        "file": hunk.file_path, "old_file": hunk.old_file_path,
        "line_start": hunk.line_start, "line_end": hunk.line_end,
        "old_line_start": hunk.old_line_start, "old_line_end": hunk.old_line_end,
        "old_count": hunk.old_count, "new_count": hunk.new_count,
        "change_type": hunk.change_type,
    }


def _overlaps(node, hunk: DiffHunk, coordinates: str) -> bool:
    if node.line_start is None or node.line_end is None:
        return False
    if hunk.old_count == hunk.new_count == 0:
        return True  # rename, binary, mode-only, or empty-file change
    ranges = []
    if coordinates in {"old", "both"}:
        if hunk.old_count:
            ranges.append((hunk.old_line_start, hunk.old_line_end))
        elif node.line_start <= hunk.old_line_start < node.line_end:
            return True  # insertion strictly inside the indexed symbol
    if coordinates in {"new", "both"}:
        if hunk.new_count:
            ranges.append((hunk.line_start, hunk.line_end))
        elif node.line_start <= hunk.line_start < node.line_end:
            return True  # deletion strictly inside the indexed symbol
    return any(node.line_start <= end and node.line_end >= start for start, end in ranges)


def _effects(graph: Graph, seeds: set, depth: int) -> list[dict[str, Any]]:
    seen = set(seeds)
    queue = deque((nid, 0) for nid in sorted(seeds, key=lambda n: n.value))
    hits = []
    while queue:
        current, distance = queue.popleft()
        if distance >= depth:
            continue
        for nid, edge in graph.in_neighbors(current):
            if nid in seen or edge.kind not in _DEPENDENCIES:
                continue
            seen.add(nid)
            node = graph.node(nid)
            if node is not None:
                hits.append({"qualified_name": node.qualified_name, "kind": node.kind.value,
                             "source_uri": node.source_uri, "distance": distance + 1})
                queue.append((nid, distance + 1))
    return sorted(hits, key=lambda x: (x["distance"], x["qualified_name"]))


def analyze_git_changes(
    graph: Graph, base: str, *, repo_root: str | Path | None = None,
    indexed_hashes: dict[str, str] | None = None, mode: str = "worktree",
    max_depth: int = 2, top: int = 25, diff: str | None = None,
) -> dict[str, Any]:
    """Analyze tracked changes; worktree mode additionally includes untracked files.

    worktree: base -> working tree (commits, index, unstaged and untracked).
    committed: base -> HEAD. staged: HEAD -> index. unstaged: index -> worktree.
    Staged/unstaged ignore base for comparison, but still validate the supplied ref.
    Explicit patches bypass Git collection and have unverified coordinates.
    """
    if not isinstance(base, str) or not base or mode not in _MODES:
        raise ValueError("base must be a nonempty ref and mode must be worktree, committed, staged, or unstaged")
    if not 0 <= max_depth <= 8 or not 1 <= top <= 500:
        raise ValueError("max_depth must be 0..8 and limit must be 1..500")
    result = _empty(base, mode)
    if repo_root is None:
        result["error"] = "Indexed repository metadata missing; rebuild or update the index"
        return result
    root = Path(repo_root).resolve()
    hashes = indexed_hashes or {}
    supplied_diff = diff is not None
    try:
        old_revision, new_revision = base, None
        if diff is None:
            diff, old_revision, new_revision = _collect_diff(root, base, mode)
        hunks = _parse_diff(diff)
        if mode == "worktree" and not supplied_diff:
            # Explicit patches describe only their supplied files.
            untracked = _git(
                root, "ls-files", "--others", "--exclude-standard", "-z",
            ).decode("utf-8", errors="surrogateescape").split("\0")
            for path in filter(None, untracked):
                data = _read(root, path)
                count = len(data.splitlines()) if data is not None else 0
                hunks.append(DiffHunk(path, 1 if count else 0, count, "added", "", None,
                                      0, 0, 0, count))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        result["error"] = f"Git change analysis unavailable: {exc}"
        return result

    result["repository_root"] = str(root)
    result["changed_files"] = sorted({h.file_path for h in hunks})
    result["changed_ranges"] = [_range_json(h) for h in hunks]
    result["changed_files_count"] = len(result["changed_files"])
    if not hunks:
        result.update(analysis_state="clean", risk="low", risk_score=0.0)
        return result

    by_file: dict[str, list] = defaultdict(list)
    for nid, node in graph.nodes():
        if node.kind not in _SYMBOLS or not node.source_uri:
            continue
        source_path = Path(node.source_uri)
        if source_path.is_absolute():
            try:
                source_path = source_path.relative_to(root)
            except ValueError:
                continue
        by_file[source_path.as_posix()].append((nid, node))

    seeds: set[NodeId] = set()
    uncertain: set[str] = set()
    unmapped: set[str] = set()
    snapshots: dict[str, tuple[str, str]] = {}
    for hunk in hunks:
        path, old_path = hunk.file_path, hunk.old_file_path or hunk.file_path
        if path not in snapshots:
            new_bytes = _read(root, path) if new_revision is None else _blob(root, new_revision, path)
            old_bytes = _blob(root, old_revision, old_path)
            if hashes.get(path) is not None and hashes[path] == _digest(new_bytes):
                snapshots[path] = (path, "new")
            elif hashes.get(old_path) is not None and hashes[old_path] == _digest(old_bytes):
                snapshots[path] = (old_path, "old")
            else:
                snapshots[path] = (path if by_file.get(path) else old_path, "both")
        indexed_path, coordinates = snapshots[path]
        if coordinates == "both":
            uncertain.add(path)
        matched = [(nid, node) for nid, node in by_file.get(indexed_path, [])
                   if _overlaps(node, hunk, coordinates)]
        if not matched:
            unmapped.add(path)
        seeds.update(nid for nid, _ in matched)

    symbols = []
    covered: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    assessments: list[dict[str, Any]] = []
    seed_nodes = [(nid, graph.node(nid)) for nid in seeds]
    for nid, changed_node in sorted(seed_nodes, key=lambda pair: pair[1].qualified_name if pair[1] else ""):
        assert changed_node is not None
        entry = {"qualified_name": changed_node.qualified_name, "kind": changed_node.kind.value,
                 "source_uri": changed_node.source_uri, "line_start": changed_node.line_start,
                 "line_end": changed_node.line_end}
        symbols.append(entry)
        tests = [test_node.qualified_name for test, edge in graph.out_neighbors(nid)
                 if edge.kind == EdgeKind.TESTED_BY and (test_node := graph.node(test)) is not None]
        # Tests that only run the symbol through other functions.
        indirect = [] if tests else [
            {"qualified_name": test_node.qualified_name, "distance": distance}
            for test_node, distance in nearest_tests(graph, nid)]
        if not changed_node.properties.get("is_test"):
            (covered if tests or indirect else missing).append(
                {**entry, "test_count": len(tests), "tests": tests[:_MAX_TESTS],
                 "indirect_tests": indirect[:_MAX_INDIRECT_TESTS]})
        callers = sum(edge.kind in _DEPENDENCIES for _, edge in graph.in_neighbors(nid))
        score = min(10.0, 1.0 + min(callers, 10) * 0.5 + (0 if tests else 0.5 if indirect else 1.0))
        assessments.append({**entry, "risk_score": score, "caller_count": callers,
                            "test_count": len(tests), "indirectly_tested": bool(indirect)})
    from ...extraction.flows import flow_index

    flows = [{"qualified_name": flow.qualified_name,
              "entry": flow.properties.get("entry_qualified_name")}
             for flow in flow_index(graph).flows if seeds.intersection(flow.members)]
    impacts = _effects(graph, seeds, max_depth)
    partial = bool(uncertain or unmapped)
    risk = max((a["risk_score"] for a in assessments), default=0.0)
    result.update(
        analysis_state="partial" if partial else "complete",
        mapping_precision="approximate" if partial else "snapshot_verified",
        changed_symbols=symbols[:top], changed_symbols_count=len(symbols),
        changed_nodes=[n.value for n in sorted(seeds, key=lambda n: n.value)][:top],
        impacted=impacts[:top], impacted_count=len(impacts),
        test_coverage={"covered": covered[:top], "covered_count": len(covered),
                       "missing": missing[:top], "missing_count": len(missing)},
        affected_flows={"hits": flows[:top], "total": len(flows), "truncated": len(flows) > top},
        risk_score=None if partial else risk,
        risk="unknown" if partial else "high" if risk >= 7 else "medium" if risk >= 3 else "low",
        risk_assessments=sorted(assessments, key=lambda a: (-a["risk_score"], a["qualified_name"]))[:top],
        unmapped_files=sorted(unmapped), unverified_files=sorted(uncertain),
        mapping_snapshots=[{"file": path, "indexed_path": indexed_path, "coordinates": coordinates}
                           for path, (indexed_path, coordinates) in sorted(snapshots.items())],
        truncated=len(symbols) > top or len(impacts) > top or len(flows) > top,
    )
    if uncertain:
        result["warnings"].append("Some index snapshots match neither diff endpoint; symbol mapping is approximate")
    if unmapped:
        result["warnings"].append("Some changed files or ranges have no indexed symbols; aggregate risk is unknown")
    return result
