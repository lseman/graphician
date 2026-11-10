"""Compare extraction backends for all seven supported languages without executing inspected source code."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from graphician._extract import HAS_RUST
from graphician.core import EdgeKind, Graph, NodeKind
from graphician.extraction.fingerprint import extraction_fingerprint


def records(graph: Graph, relative: str, *, include_variables: bool = False, include_containment: bool = False) -> dict[str, set[str]]:
    """Compare semantic records independently of allocated graph IDs."""
    result: dict[str, set[str]] = {"definitions": set(), "calls": set(), "imports": set(), "heritage": set(), "parsing": set()}
    kinds = {NodeKind.FUNCTION, NodeKind.METHOD, NodeKind.CLASS, NodeKind.TRAIT, NodeKind.TYPE}
    if include_variables:
        kinds.add(NodeKind.VARIABLE)
    if include_containment:
        kinds.add(NodeKind.MODULE)
        result["containment"] = set()
    selected = set()
    for _, node in graph.nodes():
        if node.kind is NodeKind.FILE and node.source_uri == relative:
            result["parsing"].add(json.dumps([node.qualified_name, {key: node.properties[key] for key in ("parse_has_errors", "parse_error_count", "parse_error_samples") if key in node.properties}], sort_keys=True))
        if node.source_uri == relative and (node.kind in kinds or node.properties.get("is_namespace")):
            selected.add(node.qualified_name)
            result["definitions"].add(json.dumps([
                node.qualified_name, node.kind.value, node.line_start, node.line_end,
                hashlib.sha256((node.source_text or "").encode()).hexdigest(),
                {key: node.properties[key] for key in ("is_declaration", "is_abstract", "role", "lexical_this") if key in node.properties},
            ]))
    for _, source, target, edge in graph.edges():
        owner, destination = graph.node(source), graph.node(target)
        if (include_containment and edge.kind is EdgeKind.DEFINES
                and destination.qualified_name in selected and owner.source_uri == relative):
            result["containment"].add(json.dumps([owner.qualified_name, destination.qualified_name]))
        if edge.kind is EdgeKind.CALLS:
            result["calls"].add(json.dumps([
                owner.qualified_name, destination.qualified_name,
                edge.properties.get("call_receiver"),
                edge.properties.get("call_shadowed_bindings", []),
            ]))
        elif edge.kind is EdgeKind.IMPORTS:
            result["imports"].add(json.dumps([
                owner.qualified_name, destination.qualified_name,
                edge.properties.get("module_path"),
                edge.properties.get("loaded_module"),
                edge.properties.get("imported_symbols", {}),
                {key: edge.properties[key] for key in ("type_imported_symbols", "reexported_symbols", "type_reexported_symbols", "reexport_all", "type_reexport_all") if key in edge.properties},
            ], sort_keys=True))
        elif edge.kind in {EdgeKind.INHERITS, EdgeKind.IMPLEMENTS}:
            result["heritage"].add(json.dumps([owner.qualified_name, destination.qualified_name, edge.kind.value]))
    return result


def compare(root: Path, source_dir: Path, language: str = "python") -> dict:
    if language == "python":
        from graphician._extract.python import extract_python_file as native_extract
        from graphician.extraction.languages.parsers.python import extract_file
        extensions = {".py"}
    elif language == "javascript":
        from graphician._extract.extractors import extract_javascript_file as native_extract
        from graphician.extraction.languages.parsers.javascript import extract_file
        extensions = {".js", ".jsx", ".mjs", ".cjs"}
    elif language == "typescript":
        from graphician._extract.extractors import extract_typescript_file as native_extract
        from graphician.extraction.languages.parsers.typescript import extract_file
        extensions = {".ts", ".tsx"}
    elif language == "go":
        from graphician._extract.extractors import extract_go_file as native_extract
        from graphician.extraction.languages.parsers.go import extract_file
        extensions = {".go"}
    elif language in {"rust", "java", "cpp"}:
        import importlib
        native_module = importlib.import_module("graphician._extract.extractors")
        native_extract = getattr(native_module, "extract_" + language + "_file")
        extract_file = importlib.import_module(
            "graphician.extraction.languages.parsers." + language
        ).extract_file
        extensions = {"rust": {".rs"}, "java": {".java"},
                      "cpp": {".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx", ".h"}}[language]
    else:
        raise ValueError(f"Unsupported comparison language: {language}")
    if not HAS_RUST:
        raise RuntimeError("Native extension required; comparing fallback with itself is invalid")
    root = root.resolve()
    source_root = (root / source_dir).resolve()
    source_root.relative_to(root)
    paths = sorted(path for path in source_root.rglob("*") if path.is_file() and path.suffix in extensions)
    if not paths:
        raise ValueError(f"No {language} files under {source_root}")
    files = {}
    differences = []
    parse_findings = {name: {"unchecked_files": [], "files_with_errors": {}} for name in ("fallback", "native")}
    totals = {"definitions": 0, "calls": 0, "imports": 0, "heritage": 0, "parsing": 0}
    if language == "cpp":
        totals["containment"] = 0
    for path in paths:
        relative = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        files[relative] = hashlib.sha256(raw).hexdigest()
        extracted = []
        for backend_name, backend in (("fallback", extract_file), ("native", native_extract)):
            graph = Graph()
            backend(path, graph, file_qn="file::" + relative, source_path=Path(relative))
            extracted.append(records(graph, relative, include_variables=language in {"go", "rust"},
                                     include_containment=language == "cpp"))
            file = graph.node(graph.find_by_qname("file::" + relative))
            state = file.properties.get("parse_has_errors")
            if not isinstance(state, bool):
                parse_findings[backend_name]["unchecked_files"].append(relative)
            elif state:
                parse_findings[backend_name]["files_with_errors"][relative] = file.properties.get("parse_error_count")
        if path.read_bytes() != raw:
            raise RuntimeError(f"Source changed during comparison: {relative}")
        for category in totals:
            totals[category] += len(extracted[0][category])
            fallback_only = extracted[0][category] - extracted[1][category]
            native_only = extracted[1][category] - extracted[0][category]
            if fallback_only or native_only:
                differences.append({
                    "file": relative, "category": category,
                    "fallback_only": [json.loads(row) for row in sorted(fallback_only)],
                    "native_only": [json.loads(row) for row in sorted(native_only)],
                })
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output([
        "git", "-C", str(root), "status", "--porcelain", "--untracked-files=no",
    ], text=True).strip()
    return {
        "format_version": 5, "language": language,
        "include_namespace_containment": language == "cpp",
        "include_variable_definitions": language in {"go", "rust"},
        "scope": "Definition identity/kind/line range/source-text hash/declaration flags, raw call ownership/receiver/shadowed bindings, import/re-export binding ownership, heritage, and parser-recovery diagnostics; C++ also includes source-backed namespace definitions and selected-definition containment; set comparison excludes duplicate counts, resolved calls, and data flow. Backend agreement is not an accuracy oracle.",
        "commit": commit, "tracked_checkout_dirty": bool(dirty),
        "extraction_fingerprint": extraction_fingerprint(),
        "source_directory": str(source_dir), "file_count": len(files),
        "files": files,
        "corpus_sha256": hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
        "fallback_record_counts": totals, "native_backend_available": True,
        "parse_findings": parse_findings,
        "matching": not differences, "differences": differences,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_path", type=Path)
    parser.add_argument("--source-dir", type=Path, default=Path("src"))
    parser.add_argument("--language", choices=["python", "javascript", "typescript", "go", "rust", "java", "cpp"], default="python")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare(args.repo_path, args.source_dir, args.language)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("file_count", "matching", "fallback_record_counts")}))
    raise SystemExit(0 if report["matching"] else 1)


if __name__ == "__main__":
    main()
