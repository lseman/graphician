# Community 211

## Overview

- **Size**: 13 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| update | method | src/graphician/core/edge.py | 85-90 |
| _wrap_properties | method | src/graphician/core/edge.py | 146-151 |
| _ScoreProperties | class | src/graphician/core/edge.py | 58-123 |
| clear | method | src/graphician/core/edge.py | 92-95 |
| setdefault | method | src/graphician/core/edge.py | 109-113 |
| __setstate__ | method | src/graphician/core/edge.py | 197-199 |
| __ior__ | method | src/graphician/core/edge.py | 118-120 |
| pop | method | src/graphician/core/edge.py | 97-101 |
| _before | method | src/graphician/core/edge.py | 66-68 |
| __delitem__ | method | src/graphician/core/edge.py | 80-83 |
| _changed | method | src/graphician/core/edge.py | 70-73 |
| popitem | method | src/graphician/core/edge.py | 103-107 |
| __setitem__ | method | src/graphician/core/edge.py | 75-78 |

## Execution Flows

- **flow::file::src/graphician/core/edge.py::_ScoreProperties::__ior__** (criticality: 0.75, depth: 2)
- **flow::file::src/graphician/core/edge.py::Edge::__setstate__** (criticality: 0.65, depth: 2)
- **flow::file::src/graphician/core/edge.py::_ScoreProperties::__delitem__** (criticality: 0.55, depth: 1)
- **flow::file::src/graphician/core/edge.py::_ScoreProperties::__setitem__** (criticality: 0.55, depth: 1)
- **flow::file::src/graphician/core/edge.py::_ScoreProperties::clear** (criticality: 0.55, depth: 1)
- **flow::file::src/graphician/core/edge.py::_ScoreProperties::pop** (criticality: 0.55, depth: 1)
- **flow::file::src/graphician/core/edge.py::_ScoreProperties::popitem** (criticality: 0.55, depth: 1)
- **flow::file::src/graphician/core/edge.py::_ScoreProperties::setdefault** (criticality: 0.55, depth: 1)

## Dependencies

### Outgoing

- `call::_owner_ref` (3 edge(s))
- `stub::rust::diesel` (2 edge(s))
- `call::score` (2 edge(s))
- `call::get` (1 edge(s))
- `call::clear` (1 edge(s))
- `call::setdefault` (1 edge(s))
- `call::pop` (1 edge(s))
- `call::__delitem__` (1 edge(s))
- `call::_invalidate_native_snapshots` (1 edge(s))
- `call::popitem` (1 edge(s))
- `call::__setitem__` (1 edge(s))

### Incoming

- `file::src/graphician/core/edge.py::Edge::__setattr__` (1 edge(s))
