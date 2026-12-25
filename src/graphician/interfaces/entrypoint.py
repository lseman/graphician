"""Dispatch simple search without initializing extraction and review commands."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from .threads import limit_command_threads


def _command(arguments: list[str]) -> str | None:
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument in {"--db", "-d"}:
            index += 2
        elif argument.startswith(("--db=", "-d")) or argument in {"-v", "--verbose"}:
            index += 1
        else:
            return argument
    return None


def main() -> None:
    command = _command(sys.argv[1:])
    limit_command_threads(command)
    if command == "install":
        from .mcp_install import main as install_main
        install_main(sys.argv[1:])
        return
    if command != "search":
        from .cli import main as command_main
        command_main()
        return

    parser = argparse.ArgumentParser(prog="graphician")
    parser.add_argument("-d", "--db", default="graphician.db", help="Path to SQLite database")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    commands = parser.add_subparsers(dest="command")
    search = commands.add_parser("search", help="Hybrid search")
    search.add_argument("query", help="Search query")
    search.add_argument("--intent", help="Search intent")
    search.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING)

    from ..analysis.search import hybrid_search
    from ..persistence.store import GraphStore

    with GraphStore(args.db) as store:
        graph = store.load_query_graph(args.query)
        result = hybrid_search(graph, args.query, intent=args.intent, limit=args.limit, store=store)
    print(json.dumps(result, indent=2))
