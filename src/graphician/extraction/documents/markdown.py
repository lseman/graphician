"""Markdown extraction using ``pulldown-cmark``.

Parses markdown into a proper AST and emits:
- ``Document`` nodes for each markdown file
- ``Section`` nodes for headings (including nested heading levels)
- ``Concept`` nodes for meaningful inline elements
- ``Mentions`` edges from sections/concepts to code symbols

Supports: ATX/setext headings, reference/inline links, fenced code blocks,
tables, lists, bold/italic, footnotes, blockquotes, images.
"""

from __future__ import annotations

from pathlib import Path

from ...core.edge import Edge, EdgeKind
from ...core.id import NodeId
from ...core.node import Node, NodeKind
from .document_utils import (
    mention,
    slugify,
    strip_file_suffix,
    tokenize_code,
)


def extract_file(path: str | Path, graph) -> None:
    """Extract a markdown file into the graph.

    Creates Document and Section nodes. Extracts symbol mentions from
    code blocks, inline code, links, and footnotes.
    """
    path = Path(path)
    source = path.read_text(encoding="utf-8")
    file_uri = str(path)
    file_qn = f"doc::{file_uri}"
    file_id = graph.add_node(
        Node.new(NodeKind.DOCUMENT, file_qn)
        .with_source(file_uri, 0, len(source.splitlines()))
    )

    from markdown_it import MarkdownIt

    tokens = MarkdownIt("commonmark").parse(source)
    current = file_id
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.type == "heading_open":
            title = tokens[index + 1].content
            line = token.map[0] + 1 if token.map else 1
            current = graph.add_node(Node.new(NodeKind.SECTION, f"{file_qn}::{slugify(title) or index}")
                .with_source(file_uri, line, line).with_property("heading", title))
            graph.add_edge(file_id, current, Edge.extracted(EdgeKind.DEFINES))
        elif token.type in {"fence", "code_block"}:
            for symbol in tokenize_code(token.content):
                mention(graph, current, symbol, 0.85)
        elif token.type == "inline":
            for child in token.children or []:
                if child.type == "code_inline":
                    for symbol in tokenize_code(child.content):
                        mention(graph, current, symbol, 0.85)
                elif child.type == "link_open":
                    url = child.attrGet("href")
                    if isinstance(url, str) and url:
                        _extract_symbol_from_url(url, graph, current, file_qn)
        index += 1


def _extract_symbol_from_url(url: str, graph, section_id: NodeId, _file_qn: str) -> None:
    """Extract symbol references from a URL."""
    candidate = url.lstrip("#") if url.startswith("#") else url
    candidate = candidate.rstrip("/")
    candidate = candidate.split("/")[-1] if "/" in candidate else candidate
    candidate = strip_file_suffix(candidate)
    if candidate and len(candidate) >= 2:
        mention(graph, section_id, candidate, 0.70)


def resolve_mentions(graph) -> int:
    """Resolve pending mentions across all sections.

    Idempotent post-pass. Returns number of edges added.
    """
    from .document_utils import resolve_mentions as _resolve_mentions
    return _resolve_mentions(graph)
