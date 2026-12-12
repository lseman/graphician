# Community 265

## Overview

- **Size**: 13 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| test_compiler_evidence_preserves_proofs_and_invalidates_confidence_cache | function | tests/test_architecture_compiler_regressions.py | 84-111 |
| test_evidence_additions_and_parallel_edges_do_not_repeat_graph_scans | function | tests/test_architecture_compiler_regressions.py | 114-136 |
| CompilerEdgeEvidence | class | src/graphician/extraction/compiler.py | 18-22 |
| test_compiler_upgrades_to_extracted_calls_survive_an_update | function | tests/test_fragment_refresh.py | 159-180 |
| load_compiler_evidence | function | src/graphician/extraction/compiler.py | 39-76 |
| test_compiler_evidence_rejects_malformed_identifiers_and_versions | function | tests/test_architecture_compiler_regressions.py | 145-149 |
| enrich_with_rust_analyzer | function | src/graphician/extraction/rust_analyzer.py | 47-99 |
| _apply_evidence | function | src/graphician/interfaces/cli/refresh.py | 226-238 |
| apply_compiler_evidence | function | src/graphician/extraction/compiler.py | 79-111 |
| CompilerEnrichmentReport | class | src/graphician/extraction/compiler.py | 33-36 |
| CompilerEvidenceFile | class | src/graphician/extraction/compiler.py | 26-29 |

## Execution Flows

- **flow::file::tests/test_architecture_compiler_regressions.py::test_compiler_evidence_preserves_proofs_and_invalidates_confidence_cache** (criticality: 0.65, depth: 4)
- **flow::file::tests/test_architecture_compiler_regressions.py::test_compiler_evidence_rejects_malformed_identifiers_and_versions** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_architecture_compiler_regressions.py::test_evidence_additions_and_parallel_edges_do_not_repeat_graph_scans** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_fragment_refresh.py::test_compiler_upgrades_to_extracted_calls_survive_an_update** (criticality: 0.65, depth: 6)

## Dependencies

### Outgoing

- `call::get` (4 edge(s))
- `file::src/graphician/core/graph.py::Graph::out_neighbors` (3 edge(s))
- `call::strip` (3 edge(s))
- `call::append` (3 edge(s))
- `file::tests/test_architecture_compiler_regressions.py::fixture_graph` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::add_edge` (2 edge(s))
- `stub::python::list` (2 edge(s))
- `call::write_text` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (2 edge(s))
- `stub::python::ValueError` (2 edge(s))
- `file::graphician-native/src/analysis/core.rs::LcgRng::next` (1 edge(s))
- `file::src/graphician/analysis/native.py::native_graph` (1 edge(s))
- `file::src/graphician/analysis/architecture.py::architecture_graph` (1 edge(s))
- `call::setattr` (1 edge(s))
- `file::src/graphician/core/edge.py::Edge::ambiguous` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/__init__.py::cmd_rust_analyzer_enrich` (1 edge(s))
- `file::src/graphician/interfaces/cli/refresh.py::full_graph` (1 edge(s))
