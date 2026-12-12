# Community 262

## Overview

- **Size**: 11 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| predict_affected_files | function | src/graphician/analysis/quality_baseline.py | 145-170 |
| _path_matches | function | src/graphician/analysis/quality_baseline.py | 195-198 |
| precision | method | src/graphician/analysis/quality_baseline.py | 26-28 |
| changed_files | function | src/graphician/analysis/quality_baseline.py | 125-142 |
| __add__ | method | src/graphician/analysis/quality_baseline.py | 40-45 |
| evaluate_cochange | function | src/graphician/analysis/quality_baseline.py | 173-188 |
| impact_accuracy | function | src/graphician/analysis/quality_baseline.py | 114-122 |
| _normalize_path | function | src/graphician/analysis/quality_baseline.py | 191-192 |
| test_impact_accuracy_reports_precision_recall_and_f1 | function | tests/test_quality_baseline.py | 15-23 |
| ImpactAccuracy | class | src/graphician/analysis/quality_baseline.py | 20-45 |

## Execution Flows

- **flow::file::src/graphician/analysis/quality_baseline.py::changed_files** (criticality: 0.55, depth: 1)
- **flow::file::tests/test_quality_baseline.py::test_impact_accuracy_reports_precision_recall_and_f1** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `file::src/graphician/core/graph.py::Graph::nodes` (2 edge(s))
- `call::items` (1 edge(s))
- `call::get` (1 edge(s))
- `file::src/graphician/analysis/impact/engine.py::find_impact` (1 edge(s))
- `file::src/graphician/analysis/impact/types.py::ImpactQuery` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::node_count` (1 edge(s))
- `call::endswith` (1 edge(s))
- `call::strip` (1 edge(s))
- `call::splitlines` (1 edge(s))
- `stub::import::subprocess::run` (1 edge(s))
- `stub::python::list` (1 edge(s))
- `call::removeprefix` (1 edge(s))
- `call::replace` (1 edge(s))

### Incoming

- `file::tests/test_quality_baseline.py::test_cochange_benchmark_uses_real_graph_impact_predictions` (1 edge(s))
