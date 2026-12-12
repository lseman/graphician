# Community 681

## Overview

- **Size**: 3 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| PatternMatch | class | src/graphician/extraction/patterns/framework_patterns.py | 644-654 |
| TestPatternMatch | class | tests/test_framework_patterns.py | 204-218 |
| test_frozen | method | tests/test_framework_patterns.py | 205-218 |

## Execution Flows

- **flow::file::tests/test_framework_patterns.py::TestPatternMatch::test_frozen** (criticality: 0.35, depth: 1)

## Dependencies

### Outgoing

- `stub::import::pytest::raises` (1 edge(s))

### Incoming

- `file::src/graphician/extraction/patterns/framework_patterns.py::_match_single_pattern` (1 edge(s))
- `file::tests/test_on_demand_analysis.py::test_framework_patterns_are_matched_on_query_and_not_stored::match_hooks` (1 edge(s))
