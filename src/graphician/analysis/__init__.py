"""Analysis exports, imported on first use to keep simple queries lightweight."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .analysis_tools import (
        HubNode,
        find_articulation_points,
        find_counterfactual,
        find_cycles,
        find_god_nodes,
        find_large_functions,
        find_motifs,
    )
    from .centrality import (
        is_rank_noise,
        pagerank,
        personalized_pagerank,
    )
    from .changes import (
        compute_risk,
        compute_test_coverage,
        detect_changes,
    )
    from .communities import (
        compute_centrality,
        detect_communities,
        find_bridge_nodes,
        find_hub_nodes,
        knowledge_gaps,
        split_oversized,
    )
    from .communities.quality import CommunityQuality, community_cohesion, community_quality
    from .context_pack import build_context_pack
    from .control_flow import (
        analyze_all_functions,
        analyze_function_flow,
        build_cfg,
        compute_def_use_chains,
    )
    from .coverage import graph_coverage
    from .dedup import DedupOptions, DedupResult, deduplicate_nodes
    from .export import export_graphml
    from .flows import FlowOptions, compute_flows
    from .graph_algorithms import (
        Component,
        CoreNumber,
        approx_betweenness,
        core_numbers,
        cyclic_components,
    )
    from .impact import ImpactHit, ImpactQuery, compute_impact, find_impact
    from .motifs import (
        Motif,
        MotifBuilder,
        MotifEdge,
        MotifMatch,
        MotifNode,
        NamePattern,
        diamond_inheritance_motif,
        doc_function_triangle,
        security_audit_motif,
    )
    from .paths import (
        PathQuery,
        WeightedPath,
        callees_of,
        callers_of,
        find_paths,
        find_top_paths,
        max_depth_from,
    )
    from .patterns import FrameworkPattern, PatternMatch, detect_patterns
    from .refactoring import (
        RenameEdit,
        RenamePreview,
        RenameStats,
    )
    from .refactoring import (
        find_dead_code as _refactor_find_dead_code,
    )
    from .refactoring import (
        rename_preview as _refactor_rename_preview,
    )
    from .scoring import (
        BridgeScore,
        bridge_scores,
        compute_surprise_scoring,
    )
    from .search import (
        SearchHit,
        SearchIntent,
        fts_ranked_search,
        hybrid_search,
        ranked_search,
        search_by_name,
        task_aware_search,
    )
    from .semsearch import semantic_search
    from .utilities import (
        call_resolution_stats,
        find_dead_code,
        graph_summary,
        rename_preview,
    )

_EXPORTS = {
    'BridgeScore': ('scoring', 'BridgeScore'),
    'CommunityQuality': ('communities.quality', 'CommunityQuality'),
    'Component': ('graph_algorithms', 'Component'),
    'CoreNumber': ('graph_algorithms', 'CoreNumber'),
    'DedupOptions': ('dedup', 'DedupOptions'),
    'DedupResult': ('dedup', 'DedupResult'),
    'FlowOptions': ('flows', 'FlowOptions'),
    'FrameworkPattern': ('patterns', 'FrameworkPattern'),
    'HubNode': ('analysis_tools', 'HubNode'),
    'ImpactHit': ('impact', 'ImpactHit'),
    'ImpactQuery': ('impact', 'ImpactQuery'),
    'Motif': ('motifs', 'Motif'),
    'MotifBuilder': ('motifs', 'MotifBuilder'),
    'MotifEdge': ('motifs', 'MotifEdge'),
    'MotifMatch': ('motifs', 'MotifMatch'),
    'MotifNode': ('motifs', 'MotifNode'),
    'NamePattern': ('motifs', 'NamePattern'),
    'PathQuery': ('paths', 'PathQuery'),
    'PatternMatch': ('patterns', 'PatternMatch'),
    'RenameEdit': ('refactoring', 'RenameEdit'),
    'RenamePreview': ('refactoring', 'RenamePreview'),
    'RenameStats': ('refactoring', 'RenameStats'),
    'SearchHit': ('search', 'SearchHit'),
    'SearchIntent': ('search', 'SearchIntent'),
    'WeightedPath': ('paths', 'WeightedPath'),
    '_refactor_find_dead_code': ('refactoring', 'find_dead_code'),
    '_refactor_rename_preview': ('refactoring', 'rename_preview'),
    'analyze_all_functions': ('control_flow', 'analyze_all_functions'),
    'analyze_function_flow': ('control_flow', 'analyze_function_flow'),
    'approx_betweenness': ('graph_algorithms', 'approx_betweenness'),
    'bridge_scores': ('scoring', 'bridge_scores'),
    'build_cfg': ('control_flow', 'build_cfg'),
    'build_context_pack': ('context_pack', 'build_context_pack'),
    'call_resolution_stats': ('utilities', 'call_resolution_stats'),
    'callees_of': ('paths', 'callees_of'),
    'callers_of': ('paths', 'callers_of'),
    'community_cohesion': ('communities.quality', 'community_cohesion'),
    'community_quality': ('communities.quality', 'community_quality'),
    'compute_centrality': ('communities', 'compute_centrality'),
    'compute_def_use_chains': ('control_flow', 'compute_def_use_chains'),
    'compute_flows': ('flows', 'compute_flows'),
    'compute_impact': ('impact', 'compute_impact'),
    'compute_risk': ('changes', 'compute_risk'),
    'compute_surprise_scoring': ('scoring', 'compute_surprise_scoring'),
    'compute_test_coverage': ('changes', 'compute_test_coverage'),
    'core_numbers': ('graph_algorithms', 'core_numbers'),
    'cyclic_components': ('graph_algorithms', 'cyclic_components'),
    'deduplicate_nodes': ('dedup', 'deduplicate_nodes'),
    'detect_changes': ('changes', 'detect_changes'),
    'detect_communities': ('communities', 'detect_communities'),
    'detect_patterns': ('patterns', 'detect_patterns'),
    'diamond_inheritance_motif': ('motifs', 'diamond_inheritance_motif'),
    'doc_function_triangle': ('motifs', 'doc_function_triangle'),
    'export_graphml': ('export', 'export_graphml'),
    'find_articulation_points': ('analysis_tools', 'find_articulation_points'),
    'find_bridge_nodes': ('communities', 'find_bridge_nodes'),
    'find_counterfactual': ('analysis_tools', 'find_counterfactual'),
    'find_cycles': ('analysis_tools', 'find_cycles'),
    'find_dead_code': ('utilities', 'find_dead_code'),
    'find_god_nodes': ('analysis_tools', 'find_god_nodes'),
    'find_hub_nodes': ('communities', 'find_hub_nodes'),
    'find_impact': ('impact', 'find_impact'),
    'find_large_functions': ('analysis_tools', 'find_large_functions'),
    'find_motifs': ('analysis_tools', 'find_motifs'),
    'find_paths': ('paths', 'find_paths'),
    'find_top_paths': ('paths', 'find_top_paths'),
    'fts_ranked_search': ('search', 'fts_ranked_search'),
    'graph_coverage': ('coverage', 'graph_coverage'),
    'graph_summary': ('utilities', 'graph_summary'),
    'hybrid_search': ('search', 'hybrid_search'),
    'is_rank_noise': ('centrality', 'is_rank_noise'),
    'knowledge_gaps': ('communities', 'knowledge_gaps'),
    'max_depth_from': ('paths', 'max_depth_from'),
    'pagerank': ('centrality', 'pagerank'),
    'personalized_pagerank': ('centrality', 'personalized_pagerank'),
    'ranked_search': ('search', 'ranked_search'),
    'rename_preview': ('utilities', 'rename_preview'),
    'search_by_name': ('search', 'search_by_name'),
    'security_audit_motif': ('motifs', 'security_audit_motif'),
    'semantic_search': ('semsearch', 'semantic_search'),
    'split_oversized': ('communities', 'split_oversized'),
    'task_aware_search': ('search', 'task_aware_search'),
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module, attribute = target
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | _EXPORTS.keys())


__all__ = [
    "BridgeScore",
    "CommunityQuality",
    "Component",
    "CoreNumber",
    "DedupOptions",
    "DedupResult",
    "FlowOptions",
    "FrameworkPattern",
    "HubNode",
    "ImpactHit",
    "ImpactQuery",
    # Motifs
    "Motif",
    "MotifBuilder",
    "MotifEdge",
    "MotifMatch",
    "MotifNode",
    "NamePattern",
    "PathQuery",
    "PatternMatch",
    # Refactoring
    "RenameEdit",
    "RenamePreview",
    "RenameStats",
    "SearchHit",
    "SearchIntent",
    "WeightedPath",
    "_refactor_find_dead_code",
    "_refactor_rename_preview",
    "analyze_all_functions",
    "analyze_function_flow",
    "approx_betweenness",
    "bridge_scores",
    "build_cfg",
    # Context / Semantics
    "build_context_pack",
    "call_resolution_stats",
    "callees_of",
    "callers_of",
    # Quality
    "community_cohesion",
    "community_quality",
    "compute_centrality",
    "compute_def_use_chains",
    # Flows
    "compute_flows",
    # Impact
    "compute_impact",
    "compute_risk",
    "compute_surprise_scoring",
    "compute_test_coverage",
    "core_numbers",
    "cyclic_components",
    # Dedup
    "deduplicate_nodes",
    # Changes
    "detect_changes",
    # Communities / Centrality
    "detect_communities",
    # Patterns
    "detect_patterns",
    "diamond_inheritance_motif",
    "doc_function_triangle",
    "export_graphml",
    "find_articulation_points",
    "find_bridge_nodes",
    "find_counterfactual",
    # Structure
    "find_cycles",
    "find_dead_code",
    "find_god_nodes",
    "find_hub_nodes",
    "find_impact",
    "find_large_functions",
    "find_motifs",
    # Paths
    "find_paths",
    "find_top_paths",
    "fts_ranked_search",
    "graph_coverage",
    "graph_summary",
    # Search
    "hybrid_search",
    "is_rank_noise",
    "knowledge_gaps",
    "max_depth_from",
    "pagerank",
    "personalized_pagerank",
    "ranked_search",
    "rename_preview",
    "search_by_name",
    "security_audit_motif",
    "semantic_search",
    "split_oversized",
    "task_aware_search",
]
