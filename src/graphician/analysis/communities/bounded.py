"""Community detection isolated from long-running native calls and cached by generation."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import asdict, astuple
from time import monotonic
from typing import Any

from ...core.graph import Graph
from ...core.id import NodeId
from .core import CommunityOptions


def bounded_communities(
    graph: Graph, *, timeout_ms: int = 5000, options: CommunityOptions | None = None,
) -> tuple[dict[NodeId, int] | None, dict[str, Any]]:
    """Return complete labels or an explicit failure; no worker survives a timeout.

    Subprocess isolation is intentional: native calls holding the GIL cannot be
    interrupted safely by Python threads or signal-based cooperative timeouts.
    The budget covers snapshot construction, serialization, and worker execution.
    """
    if isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int) or not 1 <= timeout_ms <= 60000:
        raise ValueError("timeout_ms must be an integer in 1..60000")
    started = monotonic()
    deadline = started + timeout_ms / 1000
    options = options or CommunityOptions()
    key = (graph._native_revision, astuple(options))
    cache = getattr(graph, '_community_results', {})
    if key in cache:
        return dict(cache[key]), {"analysis_state": "complete", "cache_hit": True}
    if not graph.node_count():
        return {}, {"analysis_state": "complete", "cache_hit": False}

    def expired():
        return None, {"analysis_state": "timeout", "complete": False,
                      "error": f"Community detection exceeded {timeout_ms} ms",
                      "timeout_ms": timeout_ms, "cache_hit": False}

    nodes = []
    edges = []
    for nid, _ in graph.nodes():
        nodes.append(nid.value)
        if len(nodes) % 256 == 0 and monotonic() >= deadline:
            return expired()
    for eid, src, dst, edge in graph.edges():
        edge._watch_native_snapshot(graph, eid.value)
        edges.append((src.value, dst.value, edge.kind.value, edge.confidence.value, edge.score()))
        if len(edges) % 256 == 0 and monotonic() >= deadline:
            return expired()
    payload = json.dumps({"nodes": nodes, "edges": edges, "options": asdict(options)})
    remaining = deadline - monotonic()
    if remaining <= 0:
        return expired()
    try:
        completed = subprocess.run(
            [sys.executable, '-m', 'graphician.analysis.communities.worker'],
            input=payload, text=True, capture_output=True, timeout=remaining, check=False,
            env={**os.environ, 'PYTHONPATH': os.pathsep.join(sys.path)},
        )
    except subprocess.TimeoutExpired:
        return expired()
    except OSError as exc:
        return None, {"analysis_state": "unavailable", "error": str(exc), "complete": False}
    if completed.returncode:
        return None, {"analysis_state": "unavailable", "complete": False,
                      "error": "Community worker failed: " + completed.stderr[-1000:]}
    try:
        labels = {NodeId(int(nid)): int(label) for nid, label in json.loads(completed.stdout)}
        if set(labels) != {NodeId(nid) for nid in nodes}:
            raise ValueError("Incomplete community partition")
    except (ValueError, TypeError) as exc:
        return None, {"analysis_state": "unavailable", "complete": False, "error": str(exc)}
    if monotonic() >= deadline:
        return expired()
    # Mutations during a request must not publish labels as a newer generation.
    if graph._native_revision == key[0]:
        if len(cache) >= 4:
            cache.clear()
        cache[key] = dict(labels)
        graph._community_results = cache
    return labels, {"analysis_state": "complete", "cache_hit": False,
                    "elapsed_ms": round((monotonic() - started) * 1000, 3)}
