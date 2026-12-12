# Community 602

## Overview

- **Size**: 10 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| graphician.interfaces.transport.cache | module | . | 1-1 |
| test_cache_stats_empty | method | tests/test_response_contracts.py | 121-125 |
| _DbFingerprint | class | src/graphician/interfaces/transport/cache.py | 22-69 |
| __init__ | method | src/graphician/interfaces/transport/cache.py | 27-37 |
| test_fingerprint_equality | method | tests/test_response_contracts.py | 132-140 |
| TestCache | class | tests/test_response_contracts.py | 118-140 |
| clear_cache | function | src/graphician/interfaces/transport/cache.py | 119-121 |
| cache_stats | function | src/graphician/interfaces/transport/cache.py | 124-137 |
| test_cache_clear | method | tests/test_response_contracts.py | 127-130 |

## Execution Flows

- **flow::file::tests/test_response_contracts.py::TestCache::test_cache_stats_empty** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `call::clear` (1 edge(s))
- `call::append` (1 edge(s))
- `call::items` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `stub::import::time::monotonic` (1 edge(s))
