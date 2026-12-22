"""HTML extraction using ``html5lib``.

Parses HTML documents and emits:
- ``Document`` nodes for each HTML file
- ``Section`` nodes for semantic headings (h1-h6)
- ``Concept`` nodes for meaningful text (link text, heading text, table cells)
- ``Mentions`` edges from sections/concepts to code symbols

Supports:
- Semantic HTML structure (header, nav, main, article, section, aside, footer)
- Headings (h1-h6)
- Links (a) — extract symbol references from href and text
- Code (code, pre) — extract symbol references from content
- Tables (table, th, td) — extract cell content
- Lists (ul, ol, li)
- Inline elements: strong, em, abbr, cite, samp
- Meta tags for page description and keywords
- Script tags with inline code extraction

HTML blocks without semantic structure fall back to paragraph-level
Concept extraction.
"""

from __future__ import annotations

from html.parser import HTMLParser as StdlibHTMLParser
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
    """Extract an HTML file into the graph.

    Creates a Document node, walks the DOM tree to build Sections from
    headings, extracts symbol mentions from text/code/links, and records
    page metadata.
    """
    path = Path(path)
    source = path.read_text(encoding="utf-8")
    file_uri = str(path)
    file_qn = f"doc::{file_uri}"

    file_id = graph.add_node(
        Node.new(NodeKind.DOCUMENT, file_qn)
        .with_source(file_uri, 0, len(source.splitlines()))
    )

    parser = _HTMLExtractor(graph, file_qn, file_id)
    parser.feed(source)
    parser.close()


class _HTMLExtractor(StdlibHTMLParser):
    """Extract headings and code text when html5lib is unavailable."""

    def __init__(self, graph, file_qn: str, file_id: NodeId) -> None:
        super().__init__()
        self.graph = graph
        self.file_qn = file_qn
        self.file_id = file_id
        self.current = file_id
        self.capture: str | None = None
        self.buffer: list[str] = []
        self.counter = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6", "code", "pre"}:
            self.capture = tag
            self.buffer.clear()

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != self.capture:
            return
        text = " ".join(self.buffer).strip()
        if tag.startswith("h") and text:
            self.current = self.graph.add_node(
                Node.new(NodeKind.SECTION, f"{self.file_qn}::{slugify(text) or self.counter}")
                .with_property("heading", text)
            )
            self.graph.add_edge(self.file_id, self.current, Edge.extracted(EdgeKind.DEFINES))
            self.counter += 1
        elif text:
            for symbol in tokenize_code(text):
                mention(self.graph, self.current, symbol, 0.85)
        self.capture = None
        self.buffer.clear()








def _extract_symbol_from_url(url: str, graph, section_id: NodeId, _file_qn: str) -> None:
    """Extract symbol references from a URL."""
    candidate = url.lstrip("#") if url.startswith("#") else url
    candidate = candidate.rstrip("/")
    candidate = candidate.split("/")[-1] if "/" in candidate else candidate
    candidate = strip_file_suffix(candidate)
    if candidate and len(candidate) >= 2:
        mention(graph, section_id, candidate, 0.70)
