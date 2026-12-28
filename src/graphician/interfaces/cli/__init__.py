"""CLI interface for Graphician.

Project indexing, graph queries, and client integrations:
- build, update, status, search, impact, paths
- callers, callees, flows, architecture
- detect-changes, risk, test-coverage
- communities, bridge-nodes, cycles, god-nodes
- tool (JSON tool interface)
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import os
import sqlite3
import sys
from collections.abc import Iterator
from pathlib import Path

from ...analysis import (
    find_articulation_points,
    find_counterfactual,
    find_cycles,
    find_dead_code,
    find_god_nodes,
    find_large_functions,
)
from ...analysis.architecture import architecture_graph
from ...analysis.changes import compute_risk, compute_test_coverage
from ...analysis.communities import (
    detect_communities,
    find_bridge_nodes,
    find_hub_nodes,
)
from ...analysis.coverage import graph_coverage
from ...analysis.diff import graph_diff
from ...analysis.search import hybrid_search
from ...core.graph import Graph
from ...extraction.fingerprint import extraction_fingerprint, parser_fingerprint
from ...extraction.flows import flow_index
from ...extraction.jedi import enrich_jedi_calls
from ...extraction.languages import LanguageRegistry
from ...extraction.pipeline import ExtractionPipeline
from ...extraction.rust_analyzer import RustAnalyzerOptions, enrich_with_rust_analyzer
from ...extraction.spring_di import resolve_spring_injections
from ...persistence.embeddings import build_external_embeddings, build_local_embeddings
from ...persistence.embeddings.local import DEFAULT_EMBEDDING_MODEL
from ...persistence.store import GraphStore
from ..threads import limit_math_threads
from .arguments import GENERIC_OPERATIONS, LANG_FLAGS, create_parser
from .git import git_commit_hash, graph_freshness
from .refresh import full_graph, mark_current, refresh_graph, scan_sources, update_in_place
from .response import _minimal_context, _motifs
from .response.impact import handle_impact
from .response.paths import handle_paths

logger = logging.getLogger(__name__)


def _registry_from_args(args: argparse.Namespace) -> LanguageRegistry:
    selected = {lang for flag, lang in LANG_FLAGS if getattr(args, flag, False)}
    return LanguageRegistry(frozenset(selected) if selected else None)


def main() -> None:
    """Entry point for the graphician CLI."""
    parser = create_parser()
    args = parser.parse_args()
    if args.command == "risk" and args.base and not 1 <= args.top <= 500:
        parser.error("risk --top must be between 1 and 500 when using --base")
    if args.command != "install" and args.db is None:
        args.db = "graphician.db"

    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.WARNING)

    if not args.command:
        parser.print_help()
        return

    # Execute command
    commands = {
        "build": cmd_build,
        "update": cmd_update,
        "rebuild": cmd_rebuild,
        "status": cmd_status,
        "coverage": cmd_coverage,
        "rust-analyzer-enrich": cmd_rust_analyzer_enrich,
        "search": cmd_search,
        "impact": cmd_impact,
        "paths": cmd_paths,
        "callers": cmd_callers,
        "callees": cmd_callees,
        "flows": cmd_flows,
        "architecture": cmd_architecture,
        "communities": cmd_communities,
        "bridge-nodes": cmd_bridge_nodes,
        "god-nodes": cmd_god_nodes,
        "cycles": cmd_cycles,
        "articulation": cmd_articulation,
        "large-functions": cmd_large_functions,
        "dead-code": cmd_dead_code,
        "counterfactual": cmd_counterfactual,
        "context": cmd_context,
        "motifs": cmd_motifs,
        "detect-changes": cmd_detect_changes,
        "risk": cmd_risk,
        "test-coverage": cmd_test_coverage,
        "tool": cmd_tool,
        "mcp-server": cmd_mcp_server,
        "worker": cmd_worker,
        "report": cmd_report,
        **{name: cmd_generic_operation for name in GENERIC_OPERATIONS},
        "graph-diff": cmd_graph_diff,
        "snapshot-diff": cmd_snapshot_diff,
        "snapshots": cmd_snapshots,
        "rebuild-fts": cmd_rebuild_fts,
        "compact": cmd_compact,
        "embed": cmd_embed,
        "embed-external": cmd_embed_external,
        "jedi-enrich": cmd_jedi_enrich,
        "spring-di-resolve": cmd_spring_di_resolve,
        "eval": cmd_eval,
        "watch": cmd_watch,
        "serve": cmd_serve,
        "wiki": cmd_wiki,
        "daemon": cmd_daemon,
        "install": cmd_install,
    }

    handler = commands.get(args.command)
    if handler:
        handler(args)
    else:
        print(f"Unknown command: {args.command}", file=sys.stderr)
        sys.exit(1)


def _load_store(args: argparse.Namespace) -> GraphStore:
    """Load or create a GraphStore."""
    return GraphStore(args.db)


@contextlib.contextmanager
def _foreground_index_lock(path: str | Path) -> Iterator[Path]:
    """Foreground commands wait rather than discard an explicit build request."""
    from .rebuild import rebuild_lock

    root = Path(path).resolve()
    if not root.is_dir():
        print(f"Error: {root} is not a project directory", file=sys.stderr)
        sys.exit(1)
    with rebuild_lock(root / ".graphician") as acquired:
        if acquired:
            yield root
            return
    print("Waiting for another graph writer to finish...", file=sys.stderr)
    with rebuild_lock(root / ".graphician", blocking=True):
        yield root


def cmd_build(args: argparse.Namespace) -> None:
    """Serialize a requested build with other writers for this project."""
    with _foreground_index_lock(args.path) as root:
        locked_args = argparse.Namespace(**vars(args))
        locked_args.path = str(root)
        _cmd_build_locked(locked_args)


def _cmd_build_locked(args: argparse.Namespace) -> None:
    """Build a graph from a project root — smart, auto-incremental."""
    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Error: {root} does not exist", file=sys.stderr)
        sys.exit(1)

    if getattr(args, "force", False):
        cmd_build_full(args)
        return

    store = _load_store(args)

    # Check if a graph already exists
    existing_status = store.status()
    has_graph = existing_status.get("node_count", 0) > 0
    has_file_hashes = store.get_file_hashes()

    if has_graph and store.get_metadata("extraction_fingerprint") != extraction_fingerprint():
        print("Extraction code or backend changed; refreshing the graph", file=sys.stderr)
        if store.get_metadata("parser_fingerprint") == parser_fingerprint():
            pipeline = ExtractionPipeline(_registry_from_args(args), strict=True, processes=True)
            _refresh_stored_graph(store, pipeline, root)
            store.set_metadata("extraction_fingerprint", extraction_fingerprint())
            store.close()
        else:
            print("Extraction code or backend changed; rebuilding the graph", file=sys.stderr)
            store.close()
            cmd_build_full(args)
        return

    if has_graph and has_file_hashes:
        # Compute current file hashes
        registry = _registry_from_args(args)
        pipeline = ExtractionPipeline(registry, strict=True, processes=True)
        current_hashes = scan_sources(pipeline, root, has_file_hashes)
        # Detect changes
        changed, deleted = store.get_changed_files(current_hashes)

        if not changed and not deleted:
            print(f"Graph is up to date ({existing_status['node_count']} nodes, {existing_status['edge_count']} edges)", file=sys.stderr)
            store.close()
            return

        print(f"Incremental update: {len(changed)} changed, {len(deleted)} deleted files", file=sys.stderr)
        _refresh_stored_graph(store, pipeline, root, snapshot=_wants_snapshot(args))
        store.close()
    else:
        # No existing graph — do full build
        store.close()
        cmd_build_full(args)
        return

def _compact_if_sparse(store: GraphStore) -> None:
    """Reclaim space after large deletions; a busy database can wait."""
    try:
        reclaimed = store.compact(only_if_sparse=True)
    except sqlite3.OperationalError as exc:
        logging.getLogger(__name__).debug("compaction skipped: %s", exc)
        return
    if reclaimed:
        print(f"Reclaimed {reclaimed / 1e6:.0f} MB of unused index space", file=sys.stderr)


def cmd_compact(args: argparse.Namespace) -> None:
    """Shrink the index file without changing the graph."""
    if not Path(args.db).is_file():
        print(f"Error: {args.db} does not exist", file=sys.stderr)
        sys.exit(1)
    with _load_store(args) as store:
        reclaimed = store.compact()
        print(json.dumps({"operation": "compact", "reclaimed_bytes": reclaimed,
                          "size_bytes": Path(args.db).stat().st_size}))


def _wants_snapshot(args: argparse.Namespace) -> bool:
    return bool(getattr(args, "snapshot", False)) or os.environ.get("GRAPHICIAN_SNAPSHOTS") == "1"


def _refresh_stored_graph(
    store: GraphStore,
    pipeline: ExtractionPipeline,
    root: Path,
    *,
    snapshot: bool = False,
    hashes: dict[str, str] | None = None,
) -> None:
    """Bring the stored graph up to date, optionally keeping a snapshot."""
    if snapshot:
        previous_revision = store.get_metadata("indexed_commit") or store.get_metadata("last_updated")
        if previous_revision and store.status()["node_count"]:
            store.create_snapshot(previous_revision)
    commit = git_commit_hash(root)
    parsed: dict[str, tuple[str, bytes]] = {}
    if not update_in_place(store, pipeline, root, hashes, revision=commit, parsed=parsed):
        graph = refresh_graph(store, pipeline, root, parsed=parsed)
        if commit is not None:
            _stamp_valid_from(graph, commit)
        store.save_graph_incremental(graph, pipeline._file_hashes)
        mark_current(store, root, pipeline._file_hashes)
    store.set_metadata("repository_root", str(root))
    if commit is not None:
        store.set_metadata("indexed_commit", commit)
    print(
        f"Updated: {store.get_metadata('node_count')} nodes, "
        f"{store.get_metadata('edge_count')} edges",
        file=sys.stderr,
    )
    _compact_if_sparse(store)


def cmd_build_full(args: argparse.Namespace) -> None:
    """Full graph build from a project root."""
    root = Path(args.path).resolve()
    with _load_store(args) as store:
        registry = _registry_from_args(args)
        pipeline = ExtractionPipeline(registry, strict=True, processes=True)

        print(f"Building graph from {root}...", file=sys.stderr)
        graph = full_graph(store, pipeline, root)

        commit = git_commit_hash(root)
        if commit is not None:
            _stamp_valid_from(graph, commit)
        store.save_graph(graph, pipeline._file_hashes)
        mark_current(store, root, pipeline._file_hashes)
        store.set_metadata("extraction_fingerprint", extraction_fingerprint())
        store.set_metadata("repository_root", str(root))
        if commit is not None:
            store.set_metadata("indexed_commit", commit)
        print(f"Built: {graph.node_count()} nodes, {graph.edge_count()} edges", file=sys.stderr)
        _compact_if_sparse(store)


def cmd_update(args: argparse.Namespace) -> None:
    """Wait for the project writer before applying an incremental update."""
    with _foreground_index_lock(args.path) as root:
        locked_args = argparse.Namespace(**vars(args))
        locked_args.path = str(root)
        _cmd_update_locked(locked_args)


def _cmd_update_locked(args: argparse.Namespace) -> None:
    """Incrementally update graph."""
    root = Path(args.path).resolve()
    store = _load_store(args)

    if store.get_metadata("extraction_fingerprint") != extraction_fingerprint():
        print("Extraction code or backend changed; rebuilding the graph", file=sys.stderr)
        if store.get_metadata("parser_fingerprint") == parser_fingerprint():
            pipeline = ExtractionPipeline(_registry_from_args(args), strict=True, processes=True)
            _refresh_stored_graph(store, pipeline, root)
            store.set_metadata("extraction_fingerprint", extraction_fingerprint())
            store.close()
        else:
            store.close()
            cmd_build_full(args)
        return

    registry = _registry_from_args(args)
    pipeline = ExtractionPipeline(registry, strict=True, processes=True)

    current_hashes = scan_sources(pipeline, root, store.get_file_hashes())
    changed, deleted = store.get_changed_files(current_hashes)
    print(f"Changed: {len(changed)}, Deleted: {len(deleted)}", file=sys.stderr)

    if not changed and not deleted:
        print("No changes detected.", file=sys.stderr)
        store.close()
        return

    _refresh_stored_graph(
        store, pipeline, root, snapshot=_wants_snapshot(args), hashes=current_hashes,
    )
    store.close()


def cmd_rebuild(args: argparse.Namespace) -> None:
    """Serialize hook rebuilds with the watcher; queue work while busy."""
    from .rebuild import queue_pending_changes, rebuild_lock

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"Error: {root} is not a project directory", file=sys.stderr)
        sys.exit(1)
    out_dir = root / ".graphician"
    with rebuild_lock(out_dir) as acquired:
        if not acquired:
            pipeline = ExtractionPipeline(_registry_from_args(args), strict=True, processes=True)
            queue_pending_changes(out_dir, pipeline.discover_files(root))
            print("Rebuild already running; queued project files", file=sys.stderr)
            return
        _cmd_rebuild_locked(args)


def _cmd_rebuild_locked(args: argparse.Namespace) -> None:
    """Apply a hook rebuild while the project rebuild lock is held."""
    root = Path(args.path).resolve()
    out_dir = root / ".graphician"
    store = _load_store(args)
    from .rebuild import classify_pending_changes, drain_pending_changes, queue_pending_changes
    pending: list[Path] = []
    try:
        # Drain pending changes from hook queue.
        pending = drain_pending_changes(out_dir)
        if pending:
            logger.info("drained %d pending change(s) from hook queue", len(pending))


        if store.get_metadata("extraction_fingerprint") != extraction_fingerprint():
            print("Extraction code or backend changed; rebuilding the graph", file=sys.stderr)
            cmd_build_full(args)
            return

        registry = _registry_from_args(args)
        pipeline = ExtractionPipeline(registry, strict=True, processes=True)

        stored_hashes = store.get_file_hashes()
        current_hashes = scan_sources(pipeline, root, stored_hashes)
        changed, deleted = store.get_changed_files(current_hashes)

        pending_changed, pending_deleted = classify_pending_changes(root, pending, current_hashes, stored_hashes)
        changed = list(dict.fromkeys([*changed, *pending_changed]))
        deleted = list(dict.fromkeys([*deleted, *pending_deleted]))

        if not changed and not deleted:
            print("No changes detected.", file=sys.stderr)
            return

        parsed: dict[str, tuple[str, bytes]] = {}
        if not update_in_place(store, pipeline, root, current_hashes, parsed=parsed):
            graph = refresh_graph(store, pipeline, root, parsed=parsed)
            store.save_graph(graph, pipeline._file_hashes)
            mark_current(store, root, pipeline._file_hashes)

        # Stamp git HEAD for provenance.
        from .rebuild import get_git_head
        head = get_git_head(root)
        if head:
            store.set_metadata("git_head", head)
            store.set_metadata("indexed_commit", head)

        logger.info(
            "rebuild: %s nodes, %s edges (changed=%d, deleted=%d)",
            store.get_metadata("node_count"),
            store.get_metadata("edge_count"),
            len(changed),
            len(deleted),
        )

    except Exception:
        queue_pending_changes(out_dir, pending)
        raise
    finally:
        store.close()


def cmd_status(args: argparse.Namespace) -> None:
    """Show graph statistics."""
    store = _load_store(args)
    status = store.status()
    status["graph_freshness"] = graph_freshness(store)
    print(json.dumps(status, indent=2))
    store.close()


def cmd_coverage(args: argparse.Namespace) -> None:
    """Show graph extraction and relationship coverage."""
    if args.top < 0:
        raise SystemExit("coverage: --top must be non-negative")
    with _load_store(args) as store:
        result = graph_coverage(
            store.load_graph(),
            expected_files=store.get_file_hashes(),
            example_limit=args.top,
        )
    print(json.dumps(result, indent=2))


def cmd_rust_analyzer_enrich(args: argparse.Namespace) -> None:
    """Enrich persisted Rust call edges through rust-analyzer."""
    store = _load_store(args)
    graph = store.load_graph()
    report = enrich_with_rust_analyzer(
        graph,
        Path(args.path),
        RustAnalyzerOptions(Path(args.binary), args.max_symbols),
    )
    store.save_graph(graph, store.get_file_hashes())
    print(
        json.dumps(
            {
                "symbols_queried": report.symbols_queried,
                "compiler_edges": report.compiler_edges,
                "added": report.enrichment.added,
                "upgraded": report.enrichment.upgraded,
                "unresolved": report.adapter_unresolved + report.enrichment.unresolved,
            },
            indent=2,
        )
    )
    store.close()


def cmd_search(args: argparse.Namespace) -> None:
    """Run hybrid search."""
    store = _load_store(args)
    graph = store.load_query_graph(args.query)

    result = hybrid_search(
        graph,
        args.query,
        intent=args.intent,
        limit=args.limit,
        store=store,
    )

    print(json.dumps(result, indent=2))
    store.close()


def cmd_impact(args: argparse.Namespace) -> None:
    """Run impact analysis."""
    store = _load_store(args)
    graph = store.load_graph()

    result = handle_impact(graph, {"target": args.target, "max_hops": args.max_hops,
                                  "limit": args.limit, "direction": "in"})

    print(json.dumps(result, indent=2))
    store.close()


def cmd_paths(args: argparse.Namespace) -> None:
    """Find paths between symbols."""
    with _load_store(args) as store:
        graph = store.load_graph()

    result = handle_paths(graph, {
        "from": args.source,
        "to": args.target,
        "max_hops": args.max_hops,
        "limit": args.top,
        "structural_only": args.structural_only,
    })

    print(json.dumps(result, indent=2))


def cmd_callers(args: argparse.Namespace) -> None:
    """Find callers of a symbol."""
    store = _load_store(args)
    graph = store.load_graph()

    target_id = graph.find_by_qname(args.target)
    if target_id is None:
        print(f"Symbol not found: {args.target}")
        store.close()
        return

    callers = []
    for src, edge in graph.in_neighbors(target_id):
        src_node = graph.node(src)
        if src_node:
            callers.append({
                "qualified_name": src_node.qualified_name,
                "kind": src_node.kind.value,
                "edge_kind": edge.kind.value,
            })

    print(json.dumps({"callers": callers, "total": len(callers)}, indent=2))
    store.close()


def cmd_callees(args: argparse.Namespace) -> None:
    """Find callees of a symbol."""
    store = _load_store(args)
    graph = store.load_graph()

    target_id = graph.find_by_qname(args.target)
    if target_id is None:
        print(f"Symbol not found: {args.target}")
        store.close()
        return

    callees = []
    for dst, edge in graph.out_neighbors(target_id):
        dst_node = graph.node(dst)
        if dst_node:
            callees.append({
                "qualified_name": dst_node.qualified_name,
                "kind": dst_node.kind.value,
                "edge_kind": edge.kind.value,
            })

    print(json.dumps({"callees": callees, "total": len(callees)}, indent=2))
    store.close()


def cmd_flows(args: argparse.Namespace) -> None:
    """List execution flows."""
    store = _load_store(args)
    graph = store.load_graph()

    flows = [
        {
            "qualified_name": flow.qualified_name,
            "entry": flow.properties.get("entry_qualified_name"),
            "size": flow.properties.get("node_count", 0),
        }
        for flow in flow_index(graph).flows
    ]
    flows.sort(key=lambda f: f["size"], reverse=True)
    print(json.dumps({"flows": flows[:args.top], "total": len(flows)}, indent=2))
    store.close()


def cmd_architecture(args: argparse.Namespace) -> None:
    """Architecture overview."""
    from .response.architecture import _limit_for_detail

    store = _load_store(args)
    graph = store.load_graph()

    original_nodes, original_edges = graph.node_count(), graph.edge_count()
    if not args.include_synthetic:
        graph = architecture_graph(graph)
    comm = detect_communities(graph)
    top = _limit_for_detail(args.detail_level, 10)
    hubs = find_hub_nodes(graph, top=top)
    gods = find_god_nodes(graph, top=top)

    result = {
        "projection": "full" if args.include_synthetic else "code",
        "node_count": graph.node_count(),
        "edge_count": graph.edge_count(),
        "original_node_count": original_nodes,
        "original_edge_count": original_edges,
        "communities": comm["community_count"],
        "modularity": comm["quality"],
        "top_hubs": hubs["hub_nodes"],
        "top_god_nodes": gods["god_nodes"],
    }

    print(json.dumps(result, indent=2))
    store.close()


def _print_collections(result: dict, top: int | None) -> None:
    """Limit each top-level list independently, retaining aggregate fields."""
    if top is not None:
        result = {
            key: value[:max(0, top)] if isinstance(value, list) else value
            for key, value in result.items()
        }
    print(json.dumps(result, indent=2))


def cmd_communities(args: argparse.Namespace) -> None:
    """Community detection."""
    store = _load_store(args)
    graph = store.load_graph()

    result = detect_communities(graph, algorithm=args.algorithm)
    _print_collections(result, args.top)
    store.close()


def cmd_bridge_nodes(args: argparse.Namespace) -> None:
    """Find bridge nodes."""
    store = _load_store(args)
    graph = store.load_graph()

    result = find_bridge_nodes(graph, top=max(0, args.top))
    print(json.dumps(result, indent=2))
    store.close()


def cmd_god_nodes(args: argparse.Namespace) -> None:
    """Find god nodes."""
    with contextlib.closing(_load_store(args)) as store:
        graph = store.load_graph()

    from .response.parameters import resolve_target

    seed = None
    if args.seed is not None:
        seed = resolve_target(graph, args.seed, unique=True)
        if seed is None:
            raise SystemExit(f"Unknown or ambiguous PageRank seed: {args.seed}")
    result = find_god_nodes(graph, top=max(0, args.top), seed=seed)
    print(json.dumps(result, indent=2))


def cmd_cycles(args: argparse.Namespace) -> None:
    """Find cycles."""
    store = _load_store(args)
    graph = store.load_graph()

    result = find_cycles(graph, max_cycles=max(0, args.top))
    print(json.dumps(result, indent=2))
    store.close()


def cmd_articulation(args: argparse.Namespace) -> None:
    """Find articulation points."""
    store = _load_store(args)
    graph = store.load_graph()

    result = find_articulation_points(graph)
    result["articulation_points"] = result["articulation_points"][:max(0, args.top)]
    print(json.dumps(result, indent=2))
    store.close()


def cmd_large_functions(args: argparse.Namespace) -> None:
    """Find large functions."""
    store = _load_store(args)
    graph = store.load_graph()

    result = find_large_functions(graph, min_lines=args.min_lines)
    result["large_functions"] = result["large_functions"][:max(0, args.top)]
    print(json.dumps(result, indent=2))
    store.close()


def cmd_dead_code(args: argparse.Namespace) -> None:
    """Find dead code."""
    store = _load_store(args)
    graph = store.load_graph()

    result = find_dead_code(graph)
    print(json.dumps(result, indent=2))
    store.close()


def cmd_counterfactual(args: argparse.Namespace) -> None:
    """Counterfactual analysis."""
    with _load_store(args) as store:
        graph = store.load_graph()

    if args.max_depth < 0:
        raise SystemExit("--max-depth must be nonnegative")
    result = find_counterfactual(graph, args.target, direction=args.direction, max_depth=args.max_depth)
    print(json.dumps(result, indent=2))


def cmd_context(args: argparse.Namespace) -> None:
    """Minimal context: bounded bidirectional neighborhood."""
    store = _load_store(args)
    graph = store.load_graph()

    result = _minimal_context(graph, {
        "target": args.target,
        "max_hops": args.max_hops,
        "mode": args.mode,
    }, store=store)
    print(json.dumps(result, indent=2))
    store.close()


def cmd_motifs(args: argparse.Namespace) -> None:
    """Motif detection."""
    store = _load_store(args)
    graph = store.load_graph()

    result = _motifs(graph, {"built_in": args.pattern, "limit": max(0, args.limit)})
    print(json.dumps(result, indent=2))
    store.close()


def cmd_detect_changes(args: argparse.Namespace) -> None:
    """Review the indexed repository, or an explicitly piped patch."""
    from .response import tool_response

    patch = sys.stdin.read() if not sys.stdin.isatty() else ""
    params = {"base": args.base or "HEAD~1", "max_depth": args.max_depth,
              "mode": args.mode}
    if args.brief:
        params.update(detail_level="minimal", no_hints=True)
    if patch:
        params["diff"] = patch
    print(json.dumps(tool_response(str(args.db), "detect_changes", params), indent=2))


def cmd_risk(args: argparse.Namespace) -> None:
    """Risk assessment."""
    store = _load_store(args)
    graph = store.load_graph()

    if args.base:
        from .response.temporal import analysis_for_params, risk_json

        analysis = analysis_for_params(graph, str(args.db), {"base": args.base, "limit": args.top})
        result = risk_json(graph, args.base, args.top, analysis=analysis)
    else:
        result = compute_risk(graph, top=args.top)
    print(json.dumps(result, indent=2))
    store.close()


def cmd_test_coverage(args: argparse.Namespace) -> None:
    """Test coverage analysis."""
    from .response.parameters import resolve_target
    from .response.temporal import analysis_for_params

    with _load_store(args) as store:
        graph = store.load_graph()

    symbols = None
    if args.target is not None:
        target = resolve_target(graph, args.target, unique=True)
        node = graph.node(target) if target is not None else None
        if node is None:
            raise SystemExit(f"Unknown or ambiguous coverage target: {args.target}")
        symbols = {node.qualified_name}

    if args.base is not None:
        changes = analysis_for_params(graph, str(args.db), {"base": args.base, "limit": 500})
        if changes.get("error"):
            raise SystemExit(changes["error"])
        changed = {row["qualified_name"] for row in changes["changed_symbols"]}
        if changes.get("changed_symbols_count", 0) > len(changed):
            raise SystemExit("Too many changed symbols for a complete coverage report")
        for warning in changes.get("warnings", []):
            print(warning, file=sys.stderr)
        symbols = changed if symbols is None else symbols & changed

    result = compute_test_coverage(graph, symbols=symbols)
    print(json.dumps(result, indent=2))


def cmd_tool(args: argparse.Namespace) -> None:
    """JSON tool interface."""
    params = json.loads(args.params)
    from .response import tool_response

    result = tool_response(
        str(args.db),
        args.operation.replace("-", "_"),
        params,
    )

    # Indentation is a quarter of the output, and agents pay for it.
    if sys.stdout.isatty():
        print(json.dumps(result, indent=2))
    else:
        print(json.dumps(result, separators=(",", ":")))


def cmd_worker(args: argparse.Namespace) -> None:
    """Run the persistent JSONL worker (stdin/stdout)."""
    from ..transport import jsonl_worker

    jsonl_worker.serve()


def cmd_generic_operation(args: argparse.Namespace) -> None:
    args.operation = args.command.replace("-", "_")
    # Parser defaults fill gaps only. Explicit CLI arguments take precedence.
    params = {**args.operation_defaults, **json.loads(args.params)}
    ignored = {"command", "db", "verbose", "params", "operation", "operation_defaults"}
    for key, value in vars(args).items():
        if key not in ignored and value is not None:
            params[key] = value
    if "question" in params:
        params["questions"] = params.pop("question")
    args.params = json.dumps(params)
    cmd_tool(args)


def cmd_graph_diff(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        base = args.base_pos or args.base
        head = args.head_pos or args.head
        _print_collections(graph_diff(store.load_graph_at(base), store.load_graph_at(head)), args.top)


def cmd_snapshot_diff(args: argparse.Namespace) -> None:
    if len(args.databases) == 1:
        base_db, head_db = args.db, args.databases[0]
    elif len(args.databases) == 2:
        base_db, head_db = args.databases
    else:
        raise ValueError("snapshot-diff expects HEAD_DB or BASE_DB HEAD_DB")
    with GraphStore(base_db) as base, GraphStore(head_db) as head:
        _print_collections(graph_diff(base.load_graph(), head.load_graph()), args.top)


def cmd_snapshots(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        print(json.dumps({"snapshots": store.list_snapshots()}, indent=2))


def cmd_rebuild_fts(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        print(json.dumps({"indexed": store.rebuild_fts()}))


def cmd_embed(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        if args.model == DEFAULT_EMBEDDING_MODEL:
            print(json.dumps({"model": args.model, "indexed": store.rebuild_embeddings()}))
            return
        vectors = build_local_embeddings(store.load_graph(), args.model)
        store.save_embeddings(args.model, vectors)
        print(json.dumps({"model": args.model, "indexed": len(vectors)}))


def cmd_embed_external(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        provider = args.provider.removesuffix("-embedding")
        model = args.model or {
            "openai": "text-embedding-3-small",
            "google": "text-embedding-004",
            "ollama": "nomic-embed-text",
        }[provider]
        api_key = args.api_key or (os.getenv(args.api_key_env) if args.api_key_env else None)
        vectors = build_external_embeddings(
            store.load_graph(),
            provider=provider,
            model=model,
            api_key=api_key,
            base_url=args.base_url,
            batch_size=args.batch_size,
        )
        model_key = f"{provider}:{model}"
        store.save_embeddings(model_key, vectors)
        print(json.dumps({"model": model_key, "indexed": len(vectors)}))


def cmd_jedi_enrich(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        graph = store.load_graph()
        root = Path(store.get_metadata("repository_root") or ".")
        added = enrich_jedi_calls(graph, root)
        store.save_graph_incremental(graph, store.get_file_hashes())
        print(json.dumps({"operation": "jedi_enrich", "added": added}))


def cmd_spring_di_resolve(args: argparse.Namespace) -> None:
    with _load_store(args) as store:
        graph = store.load_graph()
        added = resolve_spring_injections(graph)
        store.save_graph_incremental(graph, store.get_file_hashes())
        print(json.dumps({"operation": "spring_di_resolve", "added": added}))


def cmd_eval(args: argparse.Namespace) -> None:
    from ...evaluation import run_eval

    benchmarks = args.benchmarks.split(",") if args.benchmarks else []
    try:
        results = run_eval(
            repos=args.repos or [],
            benchmarks=benchmarks,
            output_dir=Path(args.output_dir),
            embed=args.embed,
            configs_dir=Path(args.configs_dir),
            repo_path=Path(args.repo_path) if args.repo_path else None,
        )
    except (OSError, ValueError) as exc:
        raise SystemExit(f"eval: {exc}") from exc
    print(json.dumps({"operation": "eval", "results": results}, indent=2))


def cmd_mcp_server(args: argparse.Namespace) -> None:
    """Start MCP server."""
    # Interactive inference encodes one short query at a time. Large OpenMP
    # pools spend more time synchronizing than computing on these batches.
    # Set the default before lazy torch import, only in the server process.
    limit_math_threads(4)
    from ..transport.mcp import GraphicianMCP
    mcp = GraphicianMCP(db_path=str(args.db))
    mcp.run()


def cmd_report(args: argparse.Namespace) -> None:
    """Write a Markdown report to a file."""
    from .response import generate_report_markdown

    md = generate_report_markdown(str(args.db), top=args.top)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(md, encoding="utf-8")
    print(f"Report written to {output_path}")


def cmd_watch(args: argparse.Namespace) -> None:
    """Watch project and incrementally update graph."""
    from .watch import cmd_watch as _watch
    _watch(args.db, args.path)


def cmd_serve(args: argparse.Namespace) -> None:
    """Start graph explorer HTTP server."""
    from .serve import cmd_serve as _serve
    _serve(args.db, args.bind or f"{args.host}:{args.port}", args.algorithm)


def cmd_wiki(args: argparse.Namespace) -> None:
    """Generate markdown wiki from communities."""
    from .wiki import cmd_wiki as _wiki
    _wiki(args.db, args.output, args.force)


def cmd_daemon(args: argparse.Namespace) -> None:
    """Multi-repo daemon."""
    from .daemon import cmd_daemon as _daemon
    _daemon(args.subcommand, args.db, args.path, args.alias, args.interval)


def cmd_install(args: argparse.Namespace) -> None:
    """Register a checked MCP server with the selected clients."""
    from ..mcp_install import run_install
    try:
        result = run_install(args)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"graphician install: {exc}") from exc
    print(json.dumps(result, indent=2))


def _stamp_valid_from(graph: Graph, revision: str) -> None:
    """Stamp newly introduced graph rows with their indexed revision."""
    for _, node in graph.nodes():
        if node.valid_from is None:
            node.valid_from = revision
    for _, _, _, edge in graph.edges():
        if edge.valid_from is None:
            edge.valid_from = revision
