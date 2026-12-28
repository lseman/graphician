"""Argument definitions for the Graphician command line."""

from __future__ import annotations

import argparse
import json
import sys

from ...extraction.languages import Language

LANG_FLAGS: tuple[tuple[str, Language], ...] = (
    ("python", Language.PYTHON),
    ("typescript", Language.TYPESCRIPT),
    ("javascript", Language.JAVASCRIPT),
    ("rust", Language.RUST),
    ("java", Language.JAVA),
    ("cpp", Language.CPP),
    ("go", Language.GO),
    ("ruby", Language.RUBY),
    ("php", Language.PHP),
    ("csharp", Language.CSHARP),
    ("kotlin", Language.KOTLIN),
    ("swift", Language.SWIFT),
    ("lua", Language.LUA),
)


def _add_snapshot_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--snapshot", action="store_true",
        help="Keep the previous graph for graph-diff before updating (or GRAPHICIAN_SNAPSHOTS=1)",
    )


def _add_language_flags(p: argparse.ArgumentParser) -> None:
    """Add per-language extraction flags; selecting any limits extraction to those."""
    for flag, _lang in LANG_FLAGS:
        p.add_argument(
            f"--{flag}",
            action="store_true",
            help=f"extract {flag} (selecting any language flag limits extraction to the selected ones)",
        )


GENERIC_OPERATIONS = {
    "traverse": "Budgeted graph traversal",
    "review-context": "Token-budgeted review context",
    "affected-flows": "Flows affected by changes",
    "blast-radius": "Compact impact summary",
    "core": "Rank nodes by graph coreness",
    "gaps": "Structural weaknesses",
    "diagnostics": "Graph health diagnostics",
    "surprises": "Unexpected relationships",
    "suggested-questions": "Suggested review questions",
    "dedup": "Deduplicate semantic nodes",
    "patterns": "Detect framework patterns",
    "rename-preview": "Preview a symbol rename",
    "token-savings": "Estimate token savings",
    "token-benchmark": "Compare retrieval token costs",
}


def _count(raw: str) -> int:
    """Accept counts representable as native sequence lengths."""
    value = int(raw)
    if not 0 <= value <= sys.maxsize:
        raise argparse.ArgumentTypeError(f"expected an integer from 0 to {sys.maxsize}")
    return value


def _json_object(raw: str) -> str:
    """Validate --params while preserving the CLI handlers' string input."""
    try:
        value = json.loads(raw)
    except RecursionError as error:
        raise argparse.ArgumentTypeError("JSON nesting is too deep") from error
    except json.JSONDecodeError as error:
        raise argparse.ArgumentTypeError(f"invalid JSON at column {error.colno}: {error.msg}") from error
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("expected a JSON object")
    return raw


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="graphician",
        description="A local-first code graph for navigating, reviewing, and reasoning about a codebase.",
    )
    parser.add_argument("-d", "--db", default=None, help="Path to SQLite database")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # build
    build_p = subparsers.add_parser("build", help="Build graph from a project")
    build_p.add_argument("path", nargs="?", default=".", help="Project root")
    build_p.add_argument("--force", action="store_true",
                         help="Fully re-extract all files, even when source hashes are unchanged")
    _add_snapshot_flag(build_p)
    _add_language_flags(build_p)

    # update
    update_p = subparsers.add_parser("update", help="Incrementally update graph")
    update_p.add_argument("path", nargs="?", default=".", help="Project root")
    _add_snapshot_flag(update_p)
    _add_language_flags(update_p)

    # rebuild — drain pending queue and update
    rebuild_p = subparsers.add_parser("rebuild", help="Drain pending hook changes and update graph")
    rebuild_p.add_argument("path", nargs="?", default=".", help="Project root")
    _add_language_flags(rebuild_p)


    # status
    subparsers.add_parser("status", help="Graph statistics")

    coverage_p = subparsers.add_parser(
        "coverage", help="Graph extraction and relationship coverage"
    )
    coverage_p.add_argument(
        "--top", type=int, default=20, help="Maximum missing/isolated examples"
    )

    ra_p = subparsers.add_parser(
        "rust-analyzer-enrich", help="Enrich Rust calls using rust-analyzer"
    )
    ra_p.add_argument("path", nargs="?", default=".", help="Repository root")
    ra_p.add_argument("--binary", default="rust-analyzer", help="rust-analyzer executable")
    ra_p.add_argument("--max-symbols", type=int, default=2_000)

    # search
    search_p = subparsers.add_parser("search", help="Hybrid search")
    search_p.add_argument("query", help="Search query")
    search_p.add_argument("--intent", help="Search intent")
    search_p.add_argument("--limit", type=int, default=20)

    # impact
    impact_p = subparsers.add_parser("impact", help="Impact analysis")
    impact_p.add_argument("target", help="Target symbol")
    impact_p.add_argument("--max-hops", type=int, default=4)
    impact_p.add_argument("--top", "--limit", dest="limit", type=int, default=25)

    # paths
    paths_p = subparsers.add_parser("paths", help="Find paths between symbols")
    paths_p.add_argument("source", help="Source symbol")
    paths_p.add_argument("target", help="Target symbol")
    paths_p.add_argument("--max-hops", type=_count, default=5)
    paths_p.add_argument("--top", type=_count, default=10)
    paths_p.add_argument("--structural-only", action="store_true")

    # callers
    callers_p = subparsers.add_parser("callers", help="Find callers of a symbol")
    callers_p.add_argument("target", help="Target symbol")

    # callees
    callees_p = subparsers.add_parser("callees", help="Find callees of a symbol")
    callees_p.add_argument("target", help="Target symbol")

    # flows
    flows_p = subparsers.add_parser("flows", help="List execution flows")
    flows_p.add_argument("--top", type=_count, default=20)

    # architecture
    architecture_p = subparsers.add_parser("architecture", help="Architecture overview")
    architecture_p.add_argument("--detail-level", default="standard")
    architecture_p.add_argument("--include-synthetic", action="store_true",
                                help="Analyze the full graph, including variables and stubs")

    # communities
    comm_p = subparsers.add_parser("communities", help="Community detection")
    comm_p.add_argument("--algorithm", default="louvain", choices=["louvain", "leiden", "infomap"])
    comm_p.add_argument("--top", type=int, help="Maximum entries per list (default: all)")

    # bridge-nodes
    bridge_p = subparsers.add_parser("bridge-nodes", help="Find bridge/chokepoint nodes")
    bridge_p.add_argument("--top", type=int, default=25)

    # god-nodes
    god_p = subparsers.add_parser("god-nodes", help="Find top PageRank nodes")
    god_p.add_argument("--top", type=int, default=10)
    god_p.add_argument("--seed")

    # cycles
    cycles_p = subparsers.add_parser("cycles", help="Find dependency cycles")
    cycles_p.add_argument("--top", type=int, default=25)

    # articulation
    articulation_p = subparsers.add_parser("articulation", help="Find articulation points")
    articulation_p.add_argument("--top", type=int, default=25)

    # large-functions
    lf_p = subparsers.add_parser("large-functions", help="Find large functions")
    lf_p.add_argument("--min-lines", type=int, default=80)
    lf_p.add_argument("--top", type=int, default=50)

    # dead-code
    subparsers.add_parser("dead-code", help="Find unreachable code")

    # counterfactual
    cf_p = subparsers.add_parser("counterfactual", help="What breaks if removed?")
    cf_p.add_argument("target", help="Target symbol")
    cf_p.add_argument("--direction", choices=["in", "out", "both"], default="out")
    cf_p.add_argument("--max-depth", type=int, default=5)

    # context (minimal_context)
    ctx_p = subparsers.add_parser("context", help="Bounded bidirectional neighborhood")
    ctx_p.add_argument("target", help="Target symbol")
    ctx_p.add_argument("--max-hops", type=int, default=2)
    ctx_p.add_argument("--mode", default="review")

    # motifs
    motif_p = subparsers.add_parser("motifs", help="Subgraph motif matching")
    motif_p.add_argument("--built-in", "--pattern", dest="pattern", default="security_audit")
    motif_p.add_argument("--limit", type=int, default=50)

    # detect-changes
    dc_p = subparsers.add_parser("detect-changes", help="Detect changes from Git diff")
    dc_p.add_argument("--base", help="Git base reference")
    dc_p.add_argument("--max-depth", type=int, default=2)
    dc_p.add_argument("--mode", choices=["worktree", "committed", "staged", "unstaged"], default="worktree")
    dc_p.add_argument("--brief", action="store_true", help="Brief output")

    # risk
    risk_p = subparsers.add_parser("risk", help="Risk assessment")
    risk_p.add_argument("--base", help="Git base reference")
    risk_p.add_argument("--top", type=_count, default=25)

    # test-coverage
    coverage_p = subparsers.add_parser("test-coverage", help="Test coverage analysis")
    coverage_p.add_argument("target", nargs="?")
    coverage_p.add_argument("--base")

    for name, help_text in GENERIC_OPERATIONS.items():
        operation_p = subparsers.add_parser(name, help=help_text, argument_default=argparse.SUPPRESS)
        defaults: dict[str, object] = {}
        operation_p.set_defaults(operation_defaults=defaults)
        operation_p.add_argument("--params", type=_json_object, default="{}", help="JSON operation parameters")
        if name in {"traverse", "rename-preview"}:
            operation_p.add_argument("target")
        if name == "rename-preview":
            operation_p.add_argument("new_name")
        if name in {"review-context", "affected-flows", "blast-radius", "suggested-questions"}:
            defaults["base"] = "HEAD~1"
            operation_p.add_argument("--base")
        if name in {"affected-flows", "blast-radius", "core", "gaps", "diagnostics", "surprises", "suggested-questions"}:
            operation_p.add_argument("--top", dest="limit", type=int, metavar="TOP")
        if name == "traverse":
            defaults["direction"] = "both"
            operation_p.add_argument("--direction")
            defaults["max_depth"] = 3
            operation_p.add_argument("--max-depth", type=int)
            defaults["token_budget"] = 1200
            operation_p.add_argument("--token-budget", type=int)
        if name == "review-context":
            defaults["max_lines_per_file"] = 200
            operation_p.add_argument("--max-lines-per-file", type=int)
            defaults["token_budget"] = 1600
            operation_p.add_argument("--token-budget", type=int)
        if name == "blast-radius":
            defaults["max_depth"] = 2
            operation_p.add_argument("--max-depth", type=int)
        if name == "dedup":
            defaults["threshold"] = 0.92
            operation_p.add_argument("--threshold", type=float)
            defaults["community_boost"] = 0.05
            operation_p.add_argument("--community-boost", type=float)
            operation_p.add_argument("--community-algo")
        if name == "patterns":
            defaults["format"] = "json"
            operation_p.add_argument("--format")
        if name == "token-savings":
            defaults["mode"] = "json"
            operation_p.add_argument("--mode")
            defaults["include_files"] = False
            operation_p.add_argument("--include-files", action="store_true")
        if name == "token-benchmark":
            operation_p.add_argument("-q", "--question", action="append")
            defaults["mode"] = "json"
            operation_p.add_argument("--mode")

    diff_p = subparsers.add_parser("graph-diff", help="Diff two stored revisions")
    diff_p.add_argument("base_pos", nargs="?")
    diff_p.add_argument("head_pos", nargs="?")
    diff_p.add_argument("--base", default="HEAD~1")
    diff_p.add_argument("--head", default="HEAD")
    diff_p.add_argument("--top", type=int, help="Maximum entries per list (default: all)")

    snapshot_p = subparsers.add_parser("snapshot-diff", help="Diff two graph databases")
    snapshot_p.add_argument("databases", nargs="+")
    snapshot_p.add_argument("--top", type=int, help="Maximum entries per list (default: all)")

    subparsers.add_parser("snapshots", help="List stored graph snapshots")
    subparsers.add_parser("rebuild-fts", help="Rebuild the FTS index")

    subparsers.add_parser("compact", help="Shrink the index file by reclaiming unused space")

    embed_p = subparsers.add_parser("embed", help="Build persistent local embeddings")
    embed_p.add_argument("--model", default="all-MiniLM-L6-v2")

    external_p = subparsers.add_parser("embed-external", help="Build persistent remote embeddings")
    external_p.add_argument(
        "--provider",
        required=True,
        choices=["openai", "google", "ollama", "openai-embedding", "google-embedding", "ollama-embedding"],
    )
    external_p.add_argument("--model")
    external_p.add_argument("--api-key")
    external_p.add_argument("--api-key-env")
    external_p.add_argument("--base-url")
    external_p.add_argument("--dimension", type=int)
    external_p.add_argument("--batch-size", type=int, default=64)

    subparsers.add_parser("jedi-enrich", help="Enrich Python call edges using Jedi")
    subparsers.add_parser("spring-di-resolve", help="Resolve Spring dependency injection")

    eval_p = subparsers.add_parser("eval", help="Run evaluation benchmarks")
    eval_p.add_argument("--repos", nargs="*")
    eval_p.add_argument("--benchmarks", help="Comma-separated benchmark names")
    eval_p.add_argument("--output-dir", default="evaluate/results")
    eval_p.add_argument("--configs-dir", default="evaluate/configs", help="Benchmark config directory")
    eval_p.add_argument("--repo-path", help="Checkout path when evaluating a single repository")
    eval_p.add_argument("--embed", action="store_true")

    # watch
    watch_p = subparsers.add_parser("watch", help="Watch project and update graph")
    watch_p.add_argument("path", nargs="?", default=".", help="Project root")

    # serve
    serve_p = subparsers.add_parser("serve", help="Start graph explorer HTTP server")
    serve_p.add_argument("--bind", help="Address:port to bind")
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8787)
    serve_p.add_argument("--algorithm", default="louvain", choices=["louvain", "leiden", "infomap"])

    # tool
    tool_p = subparsers.add_parser("tool", help="JSON tool interface")
    tool_p.add_argument("operation", help="Operation name")
    tool_p.add_argument("--params", type=_json_object, help="JSON parameters", default="{}")

    # mcp-server
    subparsers.add_parser("mcp-server", help="Start MCP server")
    subparsers.add_parser("worker", help="Start the persistent JSONL worker (stdin/stdout)")

    # wiki
    wiki_p = subparsers.add_parser("wiki", help="Generate markdown wiki from communities")
    wiki_p.add_argument("--output", default="docs/wiki", help="Output directory")
    wiki_p.add_argument("--force", action="store_true", help="Overwrite existing files")

    # daemon
    daemon_p = subparsers.add_parser("daemon", help="Multi-repo daemon")
    daemon_p.add_argument("subcommand", choices=["add", "start", "status"], help="Daemon subcommand")
    daemon_p.add_argument("path", nargs="?", default=".", help="Repository path")
    daemon_p.add_argument("--alias", default="", help="Repository alias")
    daemon_p.add_argument("--interval", type=int, default=5, help="Poll interval (s)")

    # report
    report_p = subparsers.add_parser("report", help="Write a Markdown report to a file")
    report_p.add_argument("output", help="Output file path")
    report_p.add_argument("--top", type=int, default=25, help="Max items per section")

    from ..mcp_install import add_install_arguments
    install_p = subparsers.add_parser("install", help="Register Graphician as an MCP server")
    add_install_arguments(install_p)

    return parser
