# Graphician native engine

The PyO3 extension parses source files, plans graph mutations, and runs graph
analysis. Python owns the mutable graph. Traversals use an immutable Rust
snapshot and release the GIL during the search.

## Local development

Use Python 3.12 or newer and Rust 1.85 or newer (edition 2024). From the
repository root, run the following commands on Linux.

```sh
uv sync --extra dev
make build
uv run pytest
cd graphician-native
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --no-default-features
```

The default Cargo feature builds a Python extension. Disable it for Rust tests
so the test executable links to Python. Rebuild after native API changes.
Importing Graphician requires the extension. The old `available()` probe has
been removed.

## Path queries

Application code can call `find_paths(graph, query)` and
`find_top_paths(graph, query, limit=5)` from `graphician.analysis.paths`.
Both use the graph's cached snapshot. For direct native calls, pass one
five-field tuple per edge. The score follows the confidence class in each
tuple, replacing the separate score list.

```python
from graphician._extract import NativeGraph
from graphician.analysis.paths import PathQuery
from graphician.core import EdgeKind, NodeId

snapshot = NativeGraph([1, 2], [(1, 2, "calls", "inferred", 0.9)])
query = PathQuery(
    NodeId(1), NodeId(2), edge_kinds=(EdgeKind.CALLS,), min_confidence=0.5
)
assert snapshot.paths(query) == [[1, 2]]
ranked = snapshot.top_paths(query, limit=5, expansion_budget=1000)
```

Extracted edges require a score of 1, ambiguous edges require 0, and inferred
edges accept finite scores from 0 through 1. Both searches take a single query.
Omit `edge_kinds` to allow all kinds or pass `()` to allow none. The ranked
search takes `limit` and `expansion_budget` as keyword arguments only.
