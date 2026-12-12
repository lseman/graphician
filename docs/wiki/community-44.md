# Community 44

## Overview

- **Size**: 30 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: py

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| deduplicate_nodes | function | src/graphician/analysis/dedup/union_find.py | 44-149 |
| test_low_entropy | method | tests/test_adjacency_and_dedup.py | 178-179 |
| find | method | src/graphician/analysis/dedup/union_find.py | 23-30 |
| LshIndex | class | src/graphician/analysis/dedup/lsh.py | 12-49 |
| test_same_name_pairs | method | tests/test_dedup_and_patterns.py | 61-76 |
| test_empty_index | method | tests/test_dedup_and_patterns.py | 40-43 |
| shingle | function | src/graphician/analysis/dedup/minhash.py | 72-76 |
| lsh_candidate_pairs | function | src/graphician/analysis/dedup/lsh.py | 52-109 |
| _op_dedup | method | src/graphician/interfaces/transport/mcp.py | 760-770 |
| DedupOptions | class | src/graphician/analysis/dedup/types.py | 11-30 |
| test_single_band_overlap | method | tests/test_dedup_and_patterns.py | 45-55 |
| test_dedup_primitives_and_pipeline_group_near_duplicate_labels | function | tests/test_analysis_contracts.py | 71-109 |
| shannon_entropy | function | src/graphician/analysis/dedup/normalize.py | 28-40 |
| test_native_dedup_candidates_match_python_minhash | function | tests/test_native_engine.py | 217-243 |
| UnionFind | class | src/graphician/analysis/dedup/union_find.py | 16-41 |
| from_iter | method | src/graphician/analysis/dedup/minhash.py | 57-62 |
| TestLshIndex | class | tests/test_dedup_and_patterns.py | 22-55 |
| TestLshCandidatePairs | class | tests/test_dedup_and_patterns.py | 58-93 |
| test_add_and_get_candidates | method | tests/test_dedup_and_patterns.py | 25-38 |
| TestPassesEntropyGate | class | tests/test_adjacency_and_dedup.py | 172-182 |
| test_different_names_no_pairs | method | tests/test_dedup_and_patterns.py | 78-93 |
| add | method | src/graphician/analysis/dedup/lsh.py | 25-34 |
| union | method | src/graphician/analysis/dedup/union_find.py | 32-41 |
| test_default_threshold | method | tests/test_adjacency_and_dedup.py | 181-182 |
| jaro_winkler | function | src/graphician/analysis/dedup/similarity.py | 6-56 |
| get_candidates | method | src/graphician/analysis/dedup/lsh.py | 36-49 |
| passes_entropy_gate | function | src/graphician/analysis/dedup/normalize.py | 43-52 |
| test_high_entropy | method | tests/test_adjacency_and_dedup.py | 175-176 |

## Execution Flows

- **flow::file::tests/test_analysis_contracts.py::test_dedup_primitives_and_pipeline_group_near_duplicate_labels** (criticality: 0.65, depth: 6)
- **flow::file::tests/test_dedup_and_patterns.py::TestLshCandidatePairs::test_different_names_no_pairs** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_dedup_and_patterns.py::TestLshCandidatePairs::test_same_name_pairs** (criticality: 0.65, depth: 3)
- **flow::file::tests/test_dedup_and_patterns.py::TestLshIndex::test_add_and_get_candidates** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_dedup_and_patterns.py::TestLshIndex::test_empty_index** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_dedup_and_patterns.py::TestLshIndex::test_single_band_overlap** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_native_engine.py::test_native_dedup_candidates_match_python_minhash** (criticality: 0.65, depth: 2)
- **flow::file::tests/test_adjacency_and_dedup.py::TestPassesEntropyGate::test_default_threshold** (criticality: 0.55, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestPassesEntropyGate::test_high_entropy** (criticality: 0.55, depth: 3)
- **flow::file::tests/test_adjacency_and_dedup.py::TestPassesEntropyGate::test_low_entropy** (criticality: 0.55, depth: 3)

## Dependencies

### Outgoing

- `stub::python::list` (9 edge(s))
- `call::append` (7 edge(s))
- `call::get` (7 edge(s))
- `file::src/graphician/core/id.py::NodeId` (3 edge(s))
- `file::src/graphician/core/node.py::Node::new` (3 edge(s))
- `call::jaccard` (3 edge(s))
- `call::values` (2 edge(s))
- `call::add` (2 edge(s))
- `call::items` (2 edge(s))
- `file::src/graphician/analysis/dedup/normalize.py::normalize_label` (2 edge(s))
- `stub::rust::diesel` (2 edge(s))
- `file::src/graphician/core/graph.py::Graph::find_by_qname` (1 edge(s))
- `file::src/graphician/analysis/communities/louvain.py::detect_communities` (1 edge(s))
- `file::src/graphician/core/graph.py::Graph::nodes` (1 edge(s))
- `stub::import::collections::defaultdict` (1 edge(s))

### Incoming

- `file::src/graphician/interfaces/cli/response/__init__.py::_dedup` (1 edge(s))
- `file::src/graphician/interfaces/transport/mcp.py::GraphicianMCP::_execute_operation` (1 edge(s))
