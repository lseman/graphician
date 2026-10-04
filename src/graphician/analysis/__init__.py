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
from .flows import FlowOptions, compute_flows
from .motifs import (
    Motif,
    MotifBuilder,
    MotifEdge,
    MotifMatch,
    MotifNode,
    NamePattern,
    diamond_inheritance_motif,
    doc_function_triangle,
    find_motifs,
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
from .export import export_graphml  # noqa: F401 -- re-exported for `graphician.analysis`

# Graph algorithms (low-level)
from .graph_algorithms import (
    Component,
    CoreNumber,
    approx_betweenness,
    core_numbers,
    cyclic_components,
)

# Scoring (bridge + surprise)
from .scoring import (
    BridgeScore,
    bridge_scores,
    compute_surprise_scoring,
)

# Analysis tools (high-level queries)
from .analysis_tools import (
    HubNode,
    find_articulation_points,
    find_counterfactual,
    find_cycles,
    find_god_nodes,
    find_large_functions,
    find_motifs,
)

# Utilities and wrappers
from .utilities import (
    call_resolution_stats,
    find_dead_code,
    graph_summary,
    rename_preview,
)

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
