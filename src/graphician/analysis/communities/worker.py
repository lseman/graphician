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
    snapshot = NativeGraph(payload["nodes"], list(map(tuple, payload["edges"])))
    labels = community_detection_leiden_from_native(snapshot, NativeCommunityOptions(**payload['options']))
    json.dump(list(labels.items()), sys.stdout)


if __name__ == '__main__':
    main()
