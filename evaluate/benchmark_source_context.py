"""Measure excerpt coverage against frozen source spans independent of the graph."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import math
import subprocess
from pathlib import Path
from typing import Any

from graphician.analysis import source_excerpts
from graphician.analysis.context_pack import build_context_pack
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.persistence.store import GraphStore


def _source_lines(root: Path, record: dict) -> tuple[str, set[int]] | None:
    """Verify excerpt lines against disk; only first-line indentation may differ.

    Extractors start source_text at the symbol token, omitting that first line's
    indentation. Other whitespace and every subsequent line must match exactly.
    Legacy context records prepend a synthetic '# kind: qualified_name' header.
    """
    name, content = record.get("source_uri"), record.get("content", "")
    if not name or not content:
        return None
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return None
    snippet = content.splitlines()
    if snippet and snippet[0] == f"# {record.get('kind')}: {record.get('qualified_name')}":
        snippet = snippet[1:]
    if not snippet:
        return None
    source = path.read_text(encoding="utf-8").splitlines()
    declared = record.get("line_start")
    candidates = [declared - 1] if declared is not None else range(len(source))
    for start in candidates:
        end = start + len(snippet)
        if (0 <= start < end <= len(source)
                and source[start].lstrip() == snippet[0].lstrip()
                and source[start + 1:end] == snippet[1:]
                and (record.get("line_end") is None or record["line_end"] == end)):
            return path.relative_to(root).as_posix(), set(range(start + 1, end + 1))
    return None


def benchmark(root: Path, manifest_path: Path, budgets: list[int], *,
              builder=build_context_pack) -> dict[str, Any]:
    root = root.resolve()
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    if not manifest.get("queries"):
        raise ValueError("manifest needs nonempty labeled queries")
    if not budgets or any(budget < 0 or budget > 32000 for budget in budgets):
        raise ValueError("budgets must be between 0 and 32000")
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if commit != manifest["commit"]:
        raise ValueError("checkout does not match frozen commit")
    # Validate the entire manifest before retrieval or partial reporting.
    for query in manifest["queries"]:
        if not query["query"].strip() or not query["relevant_spans"]:
            raise ValueError("every query needs text and independent span labels")
        for span in query["relevant_spans"]:
            path = (root / span["path"]).resolve()
            if not path.is_relative_to(root):
                raise ValueError("label path outside checkout")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != span["source_sha256"]:
                raise ValueError("source differs from frozen label snapshot")
            if not 1 <= span["line_start"] <= span["line_end"] <= len(data.splitlines()):
                raise ValueError("label range outside source")
    rows = []
    database = root / "graphician.db"
    if not database.is_file():
        raise FileNotFoundError(database)
    with GraphStore(database) as store:
        if store.get_metadata("indexed_commit") != commit:
            raise ValueError("index commit mismatch")
        if store.get_metadata("extraction_fingerprint") != extraction_fingerprint():
            raise ValueError("extractor differs from index; rebuild before evaluation")
        indexed = store.get_file_hashes()
        for name, expected in indexed.items():
            path = root / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError("indexed source changed: " + name)
        for query in manifest["queries"]:
            for span in query["relevant_spans"]:
                if indexed.get(span["path"], indexed.get(str(root / span["path"]))) != span["source_sha256"]:
                    raise ValueError("gold source missing from index")
        graph = store.load_graph()
        for query in manifest["queries"]:
            gold = {(span["path"], line) for span in query["relevant_spans"]
                    for line in range(span["line_start"], span["line_end"] + 1)}
            for budget in budgets:
                options = {"token_budget": budget}
                if "store" in inspect.signature(builder).parameters:
                    options["store"] = store
                pack = builder(graph, query["query"], **options)
                records = pack["context_pack"]
                measured = sum(math.ceil(len(json.dumps(record).encode()) / 4) for record in records)
                returned: set[tuple[str, int]] = set()
                invalid = []
                for record in records:
                    located = _source_lines(root, record)
                    if located is None:
                        invalid.append(record["qualified_name"])
                    else:
                        name, lines = located
                        returned.update((name, line) for line in lines)
                complete = sum(all((span["path"], line) in returned
                                   for line in range(span["line_start"], span["line_end"] + 1))
                               for span in query["relevant_spans"])
                recall = len(gold & returned) / len(gold)
                rows.append({
                    "query": query["query"], "budget": budget, "record_tokens_estimate": measured,
                    "reported_tokens": pack["total_tokens"], "within_budget": measured <= budget,
                    "invalid_source_records": invalid, "raw_line_recall": recall,
                    "budget_valid_line_recall": recall if measured <= budget else 0.0,
                    "complete_span_recall": complete / len(query["relevant_spans"]) if measured <= budget else 0.0,
                    "relevant_lines": len(gold), "returned_lines": len(returned),
                    "matched_lines": len(gold & returned), "context_pack": records,
                })
        index_metadata = {name: store.get_metadata(name) for name in
                          ("indexed_commit", "extraction_fingerprint")}
    return {
        "format_version": 1, "manifest": manifest, "index": index_metadata,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "implementation_sha256": hashlib.sha256(Path(inspect.getfile(builder)).read_bytes()).hexdigest(),
        "excerpt_selector_sha256": (
            hashlib.sha256(Path(inspect.getfile(source_excerpts)).read_bytes()).hexdigest()
            if builder is build_context_pack else None
        ),
        "scope": "Frozen development spans; exact source line coverage, not answer sufficiency or agent success",
        "token_estimator": "Per-record ASCII JSON bytes / 4 rounded up; envelope excluded",
        "rows": rows,
        "summary": [{
            "budget": budget,
            "queries": sum(row["budget"] == budget for row in rows),
            "budget_violations": sum(row["budget"] == budget and not row["within_budget"] for row in rows),
            "invalid_source_records": sum(len(row["invalid_source_records"]) for row in rows if row["budget"] == budget),
            **{"mean_" + metric: sum(row[metric] for row in rows if row["budget"] == budget)
               / sum(row["budget"] == budget for row in rows) for metric in
               ("budget_valid_line_recall", "complete_span_recall", "record_tokens_estimate")},
        } for budget in budgets],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--budgets", type=int, nargs="+", default=[1000, 2000, 8000])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = benchmark(args.repo, args.manifest, args.budgets)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["summary"], indent=2))
