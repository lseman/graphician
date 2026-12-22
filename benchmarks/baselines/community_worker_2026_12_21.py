"""Private primitive-snapshot worker for bounded community requests."""
from __future__ import annotations

import json
import sys

from ...core.edge import Confidence, Edge, EdgeKind
from ...core.graph import Graph
from ...core.node import Node, NodeKind
from .core import CommunityOptions
from .leiden import leiden_with_options


def main() -> None:
    payload = json.load(sys.stdin)
    graph = Graph(search_names=False)
    ids = {nid: graph.add_node(Node.new(NodeKind.FUNCTION, str(nid))) for nid in payload['nodes']}
    for src, dst, kind, confidence, score in payload['edges']:
        graph.add_edge(ids[src], ids[dst], Edge(EdgeKind(kind), Confidence(confidence), {"score": score}))
    labels = leiden_with_options(graph, CommunityOptions(**payload['options']))
    json.dump([(original, labels[local]) for original, local in ids.items()], sys.stdout)


if __name__ == '__main__':
    main()
