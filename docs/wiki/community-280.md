# Community 280

## Overview

- **Size**: 7 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| MinHash | class | src/graphician/analysis/dedup/minhash.py | 6-69 |
| _hash_with_salt | method | src/graphician/analysis/dedup/minhash.py | 38-44 |
| update | method | src/graphician/analysis/dedup/minhash.py | 46-54 |
| _init_permutations | method | src/graphician/analysis/dedup/minhash.py | 28-35 |
| __init__ | method | src/graphician/analysis/dedup/minhash.py | 13-19 |
| _splitmix64 | method | src/graphician/analysis/dedup/minhash.py | 21-26 |

## Execution Flows

- **flow::file::src/graphician/analysis/dedup/minhash.py::MinHash::__init__** (criticality: 0.38, depth: 2)

## Dependencies

### Outgoing

- `call::encode` (1 edge(s))
- `call::append` (1 edge(s))
