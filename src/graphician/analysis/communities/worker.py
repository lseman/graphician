"""Private primitive-snapshot worker for bounded community requests."""
from __future__ import annotations

import json
import sys

from ..._extract import CommunityOptions as NativeCommunityOptions
from ..._extract import (
    NativeGraph,
    community_detection_leiden_from_native,
)


def main() -> None:
    payload = json.load(sys.stdin)
    edges = [(src, dst, kind, confidence) for src, dst, kind, confidence, _ in payload['edges']]
    scores = [score for *_, score in payload['edges']]
    snapshot = NativeGraph(payload['nodes'], edges, scores)
    labels = community_detection_leiden_from_native(snapshot, NativeCommunityOptions(**payload['options']))
    json.dump(list(labels.items()), sys.stdout)


if __name__ == '__main__':
    main()
