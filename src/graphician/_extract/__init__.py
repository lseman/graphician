"""Required Rust extension bundled with the Graphician package."""
from __future__ import annotations

from importlib import import_module
from pathlib import Path

try:
    _mod = import_module(".graphician_native", __name__)
except ImportError as exc:
    raise ImportError("Graphician requires its bundled Rust extension; install a supported wheel or build with maturin") from exc

assert _mod.__file__ is not None
_lib_path = Path(_mod.__file__)

extract_python_file = _mod.extract_python_file
extract_python_files = _mod.extract_python_files
version = _mod.version
extract_rust_file = _mod.extract_rust_file
extract_typescript_file = _mod.extract_typescript_file
extract_javascript_file = _mod.extract_javascript_file
extract_java_file = _mod.extract_java_file
extract_cpp_file = _mod.extract_cpp_file
extract_go_file = _mod.extract_go_file
CommunityOptions = _mod.CommunityOptions
community_detection_louvain = _mod.community_detection_louvain
community_detection_leiden = _mod.community_detection_leiden
community_detection_infomap = _mod.community_detection_infomap
community_detection_louvain_from_native = _mod.community_detection_louvain_from_native
community_detection_leiden_from_native = _mod.community_detection_leiden_from_native
community_detection_infomap_from_native = _mod.community_detection_infomap_from_native
dedup_candidate_pairs = _mod.dedup_candidate_pairs
fuzzy_score_matrix = _mod.fuzzy_score_matrix
build_trigram_index = _mod.build_trigram_index
trigram_candidates = _mod.trigram_candidates
plan_edge_cleanup = _mod.plan_edge_cleanup
plan_type_resolution = _mod.plan_type_resolution
plan_call_resolution = _mod.plan_call_resolution
NativeGraph = _mod.NativeGraph
NameIndex = _mod.NameIndex
normalize_ascii_identifier = _mod.normalize_ascii_identifier
SemanticTopK = _mod.SemanticTopK
ContextTraversal = _mod.ContextTraversal
ImportScopes = _mod.ImportScopes
receiver_bindings = _mod.receiver_bindings

__all__ = ['CommunityOptions', 'ContextTraversal', 'ImportScopes', 'NameIndex', 'NativeGraph', 'SemanticTopK', 'build_trigram_index', 'community_detection_infomap', 'community_detection_infomap_from_native', 'community_detection_leiden', 'community_detection_leiden_from_native', 'community_detection_louvain', 'community_detection_louvain_from_native', 'dedup_candidate_pairs', 'extract_cpp_file', 'extract_go_file', 'extract_java_file', 'extract_javascript_file', 'extract_python_file', 'extract_python_files', 'extract_rust_file', 'extract_typescript_file', 'fuzzy_score_matrix', 'normalize_ascii_identifier', 'plan_call_resolution', 'plan_edge_cleanup', 'plan_type_resolution', 'receiver_bindings', 'trigram_candidates', 'version']
