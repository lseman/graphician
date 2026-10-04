"""MCP tool definitions for Graphician.

Defines all MCP tools as first-class objects with name, description, and
inputSchema — replacing the monolithic single-tool approach used previously.

This module provides:
- TOOL_DEFS: ordered list of all tool definition dicts (tools/list format)
- TOOL_MAP: name -> tool_definition lookup
- TOOL_HANDLER_MAP: name -> callable handler function
- dispatch_tool: unified dispatcher that routes tool calls to handlers

The tool set is organized into categories:
  Query tools: search_graph, query_graph, get_code_snippet, etc.
  Analysis tools: impact, traverse, callers_of, callees_of, etc.
  Architecture tools: architecture_overview, communities, god_nodes, etc.
  Maintenance tools: status, diagnostics, detect_changes, etc.

This design matches codebase-memory-mcp's approach of 17+ distinct MCP tools
with individual schemas, enabling better agent tool selection and IDE integration.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable

from ...analysis.changes import compute_risk, compute_test_coverage, detect_changes
from ...analysis.communities import (
    detect_communities,
    find_bridge_nodes,
    find_hub_nodes,
)
from ...analysis.context_pack import build_context_pack
from ...analysis.dedup import deduplicate_nodes
from ...analysis.diff import graph_diff
from ...analysis.impact import compute_impact
from ...analysis.patterns import detect_patterns
from ...analysis.search import hybrid_search
from ...analysis.semsearch import EmbeddingIndex
from ...analysis import (
    compute_surprise_scoring,
    export_graphml,
    find_articulation_points,
    find_counterfactual,
    find_cycles,
    find_dead_code,
    find_god_nodes,
    find_large_functions,
    find_motifs,
    rename_preview,
)
from ...core.edge import EdgeKind
from ...core.graph import Graph
from ...core.id import NodeId
from ...core.node import NodeKind
from ...persistence.store import GraphStore
from ..cli.response import tool_response_cached
from ..cli.response.paths import handle_paths

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tool definition schemas
# ---------------------------------------------------------------------------

def _tool(name: str, description: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Create a tool definition dict."""
    return {
        "name": name,
        "description": description,
        "inputSchema": schema,
    }


TOOL_DEFS = [
    # ── Core Query Tools (like codebase-memory-mcp) ────────────────────

    _tool(
        "search_graph",
        "Search the code graph by name patterns, semantic query, or regex. "
        "Returns symbols with qualified names, kinds, file paths, and line numbers. "
        "Use for finding functions, classes, routes, variables by pattern.",
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query (name pattern, semantic, or regex)"},
                "name_pattern": {"type": "string", "description": "Regex pattern to match symbol names"},
                "file_pattern": {"type": "string", "description": "Glob pattern to filter by file path"},
                "label": {"type": "string", "description": "Exact node label filter (e.g., 'function', 'class')"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 20, "description": "Max results"},
            },
            "required": ["query"],
        },
    ),

    _tool(
        "query_graph",
        "Run a Cypher-like query against the code graph for multi-hop analysis, "
        "aggregation, or complex patterns. Use for finding specific graph structures.",
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Cypher query string"},
                "limit": {"type": "integer", "default": 50, "description": "Max rows"},
            },
            "required": ["query"],
        },
    ),

    _tool(
        "get_code_snippet",
        "Read source code for a specific symbol. Returns auto-bounded source with "
        "outlines for large containers. Use qualified_name like 'src/auth.ts::User'.",
        {
            "type": "object",
            "properties": {
                "qualified_name": {"type": "string", "description": "Symbol qualified name"},
                "source_mode": {
                    "type": "string",
                    "enum": ["auto", "full", "outline"],
                    "default": "auto",
                    "description": "auto=outlines large containers, full=500 lines max, outline=members only"
                },
            },
            "required": ["qualified_name"],
        },
    ),

    _tool(
        "get_file_outline",
        "Get declaration outline of a repository-relative file in source order. "
        "Returns functions, classes, and methods with their line ranges.",
        {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Repository-relative file path"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
                "offset": {"type": "integer", "default": 0},
            },
            "required": ["file_path"],
        },
    ),

    _tool(
        "get_graph_schema",
        "Get node-label and edge-type counts. diagnostics=full lists queryable properties.",
        {
            "type": "object",
            "properties": {
                "diagnostics": {"type": "string", "enum": ["none", "full"], "default": "none"},
                "limit": {"type": "integer", "default": 50},
            },
        },
    ),

    _tool(
        "get_architecture",
        "Compact counts, languages, packages, entry points, routes, hotspots, "
        "boundaries, layers, clusters, cycles, or file_tree.",
        {
            "type": "object",
            "properties": {
                "aspects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Which aspects to return (all, overview, structure, dependencies, routes, etc.)"
                },
                "path": {"type": "string", "description": "Directory scope (e.g., 'apps/hoa')"},
            },
        },
    ),

    # ── Tracing & Path Tools ──────────────────────────────────────────

    _tool(
        "trace_path",
        "Trace callers/callees, data flow, or cross-service paths. Shows execution "
        "chains and argument-aware data flows between symbols.",
        {
            "type": "object",
            "properties": {
                "function_name": {"type": "string", "description": "Symbol to trace"},
                "direction": {
                    "type": "string",
                    "enum": ["inbound", "outbound", "both"],
                    "default": "both"
                },
                "depth": {"type": "integer", "minimum": 1, "maximum": 15, "default": 3},
                "mode": {
                    "type": "string",
                    "enum": ["calls", "data_flow", "cross_service"],
                    "default": "calls"
                },
            },
            "required": ["function_name"],
        },
    ),

    _tool(
        "callers_of",
        "Find all callers of a symbol — who calls this function/method. "
        "Returns qualified names and edge kinds.",
        {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Symbol to find callers for"},
                "max_callers": {"type": "integer", "default": 50},
            },
            "required": ["target"],
        },
    ),

    _tool(
        "callees_of",
        "Find all callees of a symbol — what does this function/method call. "
        "Returns qualified names and edge kinds.",
        {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Symbol to find callees for"},
                "max_callees": {"type": "integer", "default": 50},
            },
            "required": ["target"],
        },
    ),

    _tool(
        "paths_between",
        "Find execution paths between two symbols in the codebase. "
        "Shows how A connects to B through the call graph.",
        {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "Source symbol qualified name"},
                "target": {"type": "string", "description": "Target symbol qualified name"},
                "max_hops": {"type": "integer", "minimum": 1, "maximum": 20, "default": 6},
            },
            "required": ["source", "target"],
        },
    ),

    # ── Analysis Tools ────────────────────────────────────────────────

    _tool(
        "impact_analysis",
        "Analyze the blast radius of changing a symbol. Shows all symbols that "
        "would be affected if the target changes.",
        {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Symbol to analyze impact for"},
                "max_hops": {"type": "integer", "default": 3},
                "limit": {"type": "integer", "default": 25},
            },
            "required": ["target"],
        },
    ),

    _tool(
        "traverse_graph",
        "Walk the call graph around a matched symbol. Explore callers, callees, "
        "data flows, and references within a token budget.",
        {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Starting node to traverse from"},
                "max_hops": {"type": "integer", "minimum": 0, "default": 3},
                "token_budget": {"type": "integer", "default": 1600},
            },
            "required": ["target"],
        },
    ),

    _tool(
        "detect_changes",
        "Map a Git diff to files and impact. Shows which symbols are affected by changes.",
        {
            "type": "object",
            "properties": {
                "diff": {"type": "string", "description": "Git diff content or file paths"},
                "base": {"type": "string", "description": "Base ref (e.g., 'main', 'HEAD~1')"},
            },
        },
    ),

    _tool(
        "risk_assessment",
        "Compute risk scores for symbols based on change impact, caller count, "
        "and test coverage. Identifies high-risk code areas.",
        {
            "type": "object",
            "properties": {
                "base": {"type": "string", "description": "Base ref to compare against"},
            },
        },
    ),

    # ── Architecture Tools ────────────────────────────────────────────

    _tool(
        "architecture_overview",
        "Get high-level architecture: communities, coupling, bottlenecks, "
        "and architectural warnings.",
        {
            "type": "object",
            "properties": {
                "aspects": {"type": "array", "items": {"type": "string"}},
            },
        },
    ),

    _tool(
        "communities",
        "Detect communities (clusters) in the code graph. Shows natural groupings "
        "of related code.",
        {
            "type": "object",
            "properties": {
                "algorithm": {
                    "type": "string",
                    "enum": ["louvain", "leiden"],
                    "default": "louvain"
                },
            },
        },
    ),

    _tool(
        "god_nodes",
        "Find top PageRank nodes — the most influential symbols in the codebase. "
        "These are often central abstractions or potential bottleneck modules.",
        {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 20},
            },
        },
    ),

    _tool(
        "bridge_nodes",
        "Find bridge/chokepoint nodes — symbols that connect different communities. "
        "Changes to these have cross-community impact.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "hub_nodes",
        "Find hub nodes — symbols with the highest degree centrality. "
        "Often entry points, registries, or commonly-used utilities.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "dependency_cycles",
        "Find dependency cycles in the code graph. Cycles indicate potential "
        "architectural issues that can cause maintenance problems.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "articulation_points",
        "Find articulation points — nodes whose removal would disconnect the graph. "
        "These are critical single points of failure in code structure.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "dead_code",
        "Find unreachable code — functions and methods with no callers. "
        "Helps identify code that can be safely removed.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "large_functions",
        "Find functions exceeding a line threshold. Large functions are harder "
        "to understand, test, and maintain.",
        {
            "type": "object",
            "properties": {
                "min_lines": {"type": "integer", "default": 30},
            },
        },
    ),

    # ── Maintenance & Health Tools ────────────────────────────────────

    _tool(
        "status",
        "Get graph statistics: node count, edge count, kind/edge distributions, "
        "last updated timestamp, and freshness status.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "diagnostics",
        "Run health diagnostics on the graph. Checks for orphaned nodes, missing "
        "edges, and structural weaknesses.",
        {
            "type": "object",
            "properties": {
                "detail": {"type": "string", "enum": ["basic", "full"], "default": "basic"},
            },
        },
    ),

    _tool(
        "gaps",
        "Find structural weaknesses and review blind spots: isolated nodes with no "
        "edges, functions without tests, undocumented code.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "knowledge_gaps",
        "Find undocumented or isolated code areas — classes and functions missing "
        "documentation comments.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    # ── Specialized Analysis Tools ────────────────────────────────────

    _tool(
        "surprise_scoring",
        "Compute surprise scores for nodes — metrics that flag unusual structural "
        "patterns that warrant review.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "counterfactual",
        "What breaks if a symbol is removed? Simulates removal and reports affected "
        "nodes and edges.",
        {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Symbol to simulate removal of"},
            },
            "required": ["target"],
        },
    ),

    _tool(
        "motifs",
        "Find subgraph motif patterns (diamond, feed-forward loop, etc.) that "
        "indicate common architectural patterns.",
        {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "enum": ["diamond", "ffl", "bi-fan"], "default": "diamond"},
            },
        },
    ),

    _tool(
        "patterns",
        "Detect architectural patterns in the codebase (MVC, Repository, Observer, etc.) "
        "with confidence scores.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "dedup",
        "Deduplicate nodes using MinHash/LSH pipeline. Finds and merges near-duplicate "
        "symbols that represent the same code element.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "rename_preview",
        "Preview a rename of a symbol without modifying the graph. Shows all affected "
        "nodes and edges that would change.",
        {
            "type": "object",
            "properties": {
                "qname": {"type": "string", "description": "Current qualified name"},
                "new_name": {"type": "string", "description": "Proposed new name"},
            },
            "required": ["qname", "new_name"],
        },
    ),

    _tool(
        "core_decomposition",
        "Compute k-core decomposition of the graph. Core nodes form densely-connected "
        "cores that are architecturally central.",
        {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 25},
            },
        },
    ),

    _tool(
        "flows",
        "List execution flows — top-level functions that cascade through many callees. "
        "Flows represent complete request lifecycles.",
        {
            "type": "object",
            "properties": {
                "top": {"type": "integer", "default": 20},
            },
        },
    ),

    _tool(
        "affected_flows",
        "Find flows affected by changes to specific symbols. Shows which execution "
        "paths would be impacted.",
        {
            "type": "object",
            "properties": {
                "targets": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}]},
            },
        },
    ),

    _tool(
        "test_coverage",
        "Analyze test coverage by comparing tested vs untested functions/methods. "
        "Returns coverage percentage and gaps.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    _tool(
        "export_graphml",
        "Export the full graph as GraphML XML for external visualization or analysis.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    # ── Context & Workflow Tools ──────────────────────────────────────

    _tool(
        "minimal_context",
        "Resolve a target (symbol, file, or concept) and return bounded graph neighborhood. "
        "The preferred first call for any codebase exploration task.",
        {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Symbol, file, or concept to resolve"},
                "mode": {"type": "string", "enum": ["review", "debug", "implement"], "default": "review"},
                "detail_level": {"type": "string", "enum": ["minimal", "standard", "full"], "default": "minimal"},
                "max_hops": {"type": "integer", "minimum": 1, "maximum": 5, "default": 2},
            },
            "required": ["target"],
        },
    ),

    _tool(
        "context_pack",
        "Build a token-budgeted context pack for a specific task. Selects the most "
        "relevant symbols within a token limit.",
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Task description"},
                "intent": {"type": "string", "enum": ["implementation", "review", "debug"], "default": "implementation"},
                "token_budget": {"type": "integer", "default": 2400},
                "max_items": {"type": "integer", "default": 20},
            },
            "required": ["query"],
        },
    ),

    _tool(
        "find_related",
        "Find structurally similar nodes by name normalization and edge pattern matching. "
        "Useful for finding duplicates or related abstractions.",
        {
            "type": "object",
            "properties": {
                "qname": {"type": "string", "description": "Symbol to find related symbols for"},
            },
            "required": ["qname"],
        },
    ),

    _tool(
        "suggested_questions",
        "Generate prioritized review questions based on structural analysis. "
        "Flags potentially problematic code areas.",
        {
            "type": "object",
            "properties": {},
        },
    ),

    # ── Backward Compatibility ────────────────────────────────────────

    _tool(
        "graphician",
        "Legacy unified tool. Prefer using specific tools (search_graph, trace_path, etc.) "
        "for better agent tool selection. Accepts 'operation' + 'params' for backward compatibility.",
        {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "description": "Legacy operation name (e.g., minimal_context, search, impact)",
                },
                "params": {
                    "type": "object",
                    "description": "Operation-specific parameters",
                },
            },
            "required": ["operation"],
        },
    ),
]


# Build lookup maps
TOOL_MAP: dict[str, dict[str, Any]] = {t["name"]: t for t in TOOL_DEFS}


def get_tool_names() -> list[str]:
    """Return sorted list of all tool names."""
    return [t["name"] for t in TOOL_DEFS]


def get_tool_schema(name: str) -> dict[str, Any] | None:
    """Get inputSchema for a tool by name."""
    tool = TOOL_MAP.get(name)
    return tool.get("inputSchema") if tool else None


def get_tool_description(name: str) -> str | None:
    """Get description for a tool by name."""
    tool = TOOL_MAP.get(name)
    return tool.get("description") if tool else None
