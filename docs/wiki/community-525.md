# Community 525

## Overview

- **Size**: 2 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| extract_file | function | src/graphician/extraction/manifests/cargo_toml.py | 31-105 |
| test_cargo_manifest_extracts_features_workspace_targets_and_dependencies | function | tests/test_extractor_contracts.py | 163-199 |

## Execution Flows

- **flow::file::tests/test_extractor_contracts.py::test_cargo_manifest_extracts_features_workspace_targets_and_dependencies** (criticality: 0.65, depth: 4)

## Dependencies

### Outgoing

- `call::items` (7 edge(s))
- `call::get` (1 edge(s))
- `call::error` (1 edge(s))
- `call::warning` (1 edge(s))
- `call::exists` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::edge_count` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::_extract_target` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::_extract_workspace` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::_extract_feature` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::_extract_dependency` (1 edge(s))
- `file::src/graphician/extraction/manifests/cargo_toml.py::_extract_package` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph` (1 edge(s))
- `stub::import::tomllib::load` (1 edge(s))
- `stub::import::pathlib::Path` (1 edge(s))
