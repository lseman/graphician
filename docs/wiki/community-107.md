# Community 107

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| compress | function | - | - |
| _process_files | method | src/graphician/extraction/pipeline.py | 416-448 |
| zlib | module | . | 1-1 |
| encode_fragment | function | src/graphician/extraction/fragments.py | 21-24 |
| _extract_all | method | src/graphician/extraction/pipeline.py | 450-474 |
| partial | function | - | - |

## Execution Flows

No execution flows pass through this community.

## Dependencies

### Outgoing

- `call::merge` (1 edge(s))
- `call::put` (1 edge(s))
- `call::items` (1 edge(s))
- `call::node_count` (1 edge(s))
- `call::get` (1 edge(s))
- `call::has` (1 edge(s))
- `call::hexdigest` (1 edge(s))
- `call::as_posix` (1 edge(s))
- `call::relative_to` (1 edge(s))
- `file::graphician-native/src/analysis/core.rs::LcgRng::next` (1 edge(s))
- `stub::import::hashlib::sha256` (1 edge(s))
- `stub::rust::diesel` (1 edge(s))
- `stub::rust::fs` (1 edge(s))
- `call::encode` (1 edge(s))
- `file::src/graphician/persistence/utils.py::graph_to_payload` (1 edge(s))

### Incoming

- `file::src/graphician/persistence/store.py::GraphStore::create_snapshot` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::build` (1 edge(s))
- `file::src/graphician/extraction/pipeline.py::ExtractionPipeline::update` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::update_in_place` (1 edge(s))
