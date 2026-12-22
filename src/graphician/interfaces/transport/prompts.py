"""Static MCP workflow prompts, independent of graph execution and JSON-RPC."""

from __future__ import annotations

from typing import Any

_TOKEN_EFFICIENCY_RULES = (
    "## Rules for Token-Efficient Graph Usage\n"
    '1. ALWAYS call `minimal_context(target="<task description>")` first.\n'
    '2. Use `detail_level="minimal"` on all tool calls unless the minimal output\n'
    "   is insufficient.\n"
    '3. Only escalate to `detail_level="standard"` or `"full"` for the specific\n'
    "   entities that need deeper inspection.\n"
    "4. Never request more than 3 tool calls per turn unless absolutely necessary.\n"
    "5. Prefer targeted queries (search with a specific symbol) over broad scans\n"
    "   (list_communities with full members).\n"
    "6. When reviewing changes: detect_changes → only expand on high-risk items.\n"
    "\n"
    "## Available Tools\n"
    "- Search: search_graph\n"
    "- Trace: callers_of, callees_of, paths_between, traverse_graph\n"
    "- Analyze: impact_analysis, counterfactual, motifs, patterns, dedup\n"
    "- Architecture: architecture_overview, communities, god_nodes, bridge_nodes, hub_nodes\n"
    "- Health: status, diagnostics, gaps, knowledge_gaps, dead_code, test_coverage\n"
    "- Context: context_pack, find_related, suggested_questions\n"
)


PROMPT_DEFINITIONS = [
    {
        "name": "review_changes",
        "description": "Pre-commit code review workflow. Analyzes changes against a base ref and recommends improvements.",
        "arguments": [
            {
                "name": "base",
                "description": "Git ref to diff against (e.g. HEAD~1, main, abc1234).",
                "required": False,
            }
        ],
    },
    {
        "name": "architecture_map",
        "description": "Generate architecture documentation from community structure and execution flows.",
    },
    {
        "name": "debug_issue",
        "description": "Guided debugging workflow. Systematically traces issues through the call graph.",
        "arguments": [
            {
                "name": "description",
                "description": "Brief description of the issue (e.g. 'NullPointer in UserService.login').",
                "required": False,
            }
        ],
    },
    {
        "name": "onboard_developer",
        "description": "New developer orientation. Provides technology overview, architecture, and critical flows.",
    },
    {
        "name": "pre_merge_check",
        "description": "PR readiness check. Validates risk, test coverage, dead code, and flow impact before merge.",
        "arguments": [
            {
                "name": "base",
                "description": "Git ref to diff against (e.g. HEAD~1, main, develop).",
                "required": False,
            }
        ],
    },
]


def _prompt_review_changes(args: dict[str, Any]) -> list[dict[str, Any]]:
    base = args.get("base", "HEAD~1")
    return [
        {
            "role": "user",
            "content": {
                "type": "text",
                "text": (
                    f"{_TOKEN_EFFICIENCY_RULES}\n"
                    f"## Review Workflow\n\n"
                    f"You are reviewing code changes against `{base}`. Follow these steps:\n\n"
                    f'1. Call `minimal_context(target="review changes against {base}")` to get a risk overview.\n'
                    f"2. If risk is 'low':\n"
                    f"   - Call `detect_changes(base='{base}', detail_level=\"minimal\")` → report summary + any test gaps.\n"
                    f"   - Skip to step 5.\n"
                    f"3. If risk is 'medium' or 'high':\n"
                    f"   a. Call `detect_changes(base='{base}', detail_level=\"standard\")` for full change list.\n"
                    f"   b. For each high-risk function (risk score > 0.5), call:\n"
                    f'      `callers_of(target="<func_qname>")`\n'
                    f"   c. Call `affected_flows(base='{base}')` only if >3 changed functions.\n"
                    f"4. Identify test gaps: untested functions with high caller counts.\n"
                    f"5. Summarize:\n"
                    f"   - Risk level (LOW/MEDIUM/HIGH/CRITICAL)\n"
                    f"   - What changed (files + functions)\n"
                    f"   - Test gaps found\n"
                    f"   - Specific improvements needed\n\n"
                    f"IMPORTANT: Do NOT call `review_context` unless you need source code snippets\n"
                    f"for a specific function. Prefer graph queries over raw context.\n\n"
                    f'Do NOT escalate to `detail_level="full"` unless explicitly asked for line-level diffs.'
                ),
            },
        }
    ]


def _prompt_architecture_map(args: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "role": "user",
            "content": {
                "type": "text",
                "text": (
                    f"{_TOKEN_EFFICIENCY_RULES}\n"
                    "## Architecture Mapping Workflow\n\n"
                    "Produce a concise architecture map for this codebase. Follow these steps:\n\n"
                    '1. Call `minimal_context(target="map architecture")` to set context.\n'
                    '2. Call `architecture_overview(detail_level="minimal")` for community coupling summary.\n'
                    "3. Call `flows` for critical flow names + criticality scores.\n"
                    "4. Call `communities` to list all communities with sizes.\n"
                    "5. Only call `community_split` for the 1-2 communities the user\n"
                    "   is most interested in.\n"
                    "6. Produce a concise text diagram showing:\n"
                    "   - Communities as boxes\n"
                    "   - Key flows as arrows between them\n"
                    "   - Hub nodes (high centrality) within each community\n\n"
                    "FORMAT: Use Mermaid syntax for the diagram, or plain text with indentation\n"
                    "if Mermaid is not supported.\n\n"
                    "IMPORTANT: Stop after step 6 unless the user asks for deeper analysis of a\n"
                    "specific community or flow."
                ),
            },
        }
    ]


def _prompt_debug_issue(args: dict[str, Any]) -> list[dict[str, Any]]:
    description = args.get("description", "<issue description>")
    return [
        {
            "role": "user",
            "content": {
                "type": "text",
                "text": (
                    f"{_TOKEN_EFFICIENCY_RULES}\n"
                    f"## Debug Workflow\n\n"
                    f"Debug the following issue: **{description}**\n\n"
                    f"Follow these steps systematically:\n\n"
                    f'1. Call `minimal_context(target="debug: {description}")` to get baseline context.\n'
                    f'2. Call `search_graph(query="<keywords from description>")` to find relevant symbols.\n'
                    f"3. For the top 1-2 results:\n"
                    f'   - Call `impact_analysis(target="<symbol_qname>")` to check blast radius\n'
                    f'   - Call `callers_of(target="<symbol_qname>")` to find callers\n'
                    f"4. If the issue involves execution flow:\n"
                    f"   - Call `flows` to find relevant flows\n"
                    f"   - Call `affected_flows` if the issue is in changed code\n"
                    f"5. Check for dead code: `dead_code` on affected files.\n"
                    f"6. Only call `review_context` if you need to trace the blast radius of a\n"
                    f"   specific change or see raw source snippets.\n\n"
                    f"DEBUGGING STRATEGY:\n"
                    f"- Start broad (search), narrow to specific symbols, trace flows\n"
                    f"- Use `minimal` detail until you confirm the affected scope\n"
                    f"- Track the call chain: caller → callee → deeper callers\n"
                    f"- Report: root cause, affected functions, suggested fix location\n\n"
                    f"IMPORTANT: Do NOT call `review_context` or `impact_analysis` on unrelated code.\n"
                    f"Stay focused on the call chain leading to the issue."
                ),
            },
        }
    ]


def _prompt_onboard_developer(args: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "role": "user",
            "content": {
                "type": "text",
                "text": (
                    f"{_TOKEN_EFFICIENCY_RULES}\n"
                    "## Onboarding Workflow\n\n"
                    "Welcome a new developer to this codebase. Follow these steps:\n\n"
                    '1. Call `minimal_context(target="onboard developer")` for high-level context.\n'
                    "2. Call `status` for technology overview (languages, file counts, node types).\n"
                    '3. Call `architecture_overview(detail_level="minimal")` for the 30-second\n'
                    "   mental model of the codebase structure.\n"
                    "4. Call `communities` and present as a table:\n"
                    "   | Community | Size | Dominant Language |\n"
                    "   |-----------|------|-------------------|\n"
                    "   | auth      | 42   | TypeScript        |\n"
                    "   | core      | 28   | Rust              |\n"
                    "5. Call `flows` and highlight the top 3 critical flows:\n"
                    "   - Flow name, criticality score, member count\n"
                    "   - Brief description of what each flow does\n"
                    "6. Call `knowledge_gaps` to identify undocumented or isolated code areas.\n"
                    "7. Only drill into a specific community or flow if the developer asks.\n\n"
                    "OUTPUT FORMAT:\n"
                    "```\n"
                    "## Codebase Overview\n"
                    "- Languages: TypeScript (60%), Rust (30%), Python (10%)\n"
                    "- Files: 142 source files, 28 modules\n"
                    "- Communities: 5 major communities\n\n"
                    "## Architecture Summary\n"
                    "- auth-service: handles authentication, 42 nodes\n"
                    "- core-lib: shared utilities, 28 nodes\n"
                    "- ...\n\n"
                    "## Critical Flows\n"
                    "1. [login-flow] criticality: 0.85, depth: 4\n"
                    "   Entry: `AuthService.login()` → cascades to 12 functions\n"
                    "2. ...\n\n"
                    "## Known Gaps\n"
                    "- `module-x` has low cohesion (0.3) - consider splitting\n"
                    "- 3 orphan functions with no callers\n"
                    "```\n\n"
                    "IMPORTANT: This is a high-level orientation. Do NOT drill into implementation\n"
                    "details unless specifically asked. The developer can request deeper analysis\n"
                    "after this overview."
                ),
            },
        }
    ]


def _prompt_pre_merge_check(args: dict[str, Any]) -> list[dict[str, Any]]:
    base = args.get("base", "HEAD~1")
    return [
        {
            "role": "user",
            "content": {
                "type": "text",
                "text": (
                    f"{_TOKEN_EFFICIENCY_RULES}\n"
                    f"## Pre-Merge Check Workflow\n\n"
                    f"Perform a pre-merge check for changes against `{base}`. Follow these steps:\n\n"
                    f'1. Call `minimal_context(target="pre-merge check")` to set baseline.\n'
                    f'2. Call `detect_changes(detail_level="minimal")` for risk score and test gaps.\n'
                    f"3. If risk > 0.4:\n"
                    f"   - Call `affected_flows` to see which flows are impacted\n"
                    f"4. If test_gap_count > 0:\n"
                    f'   - Call `search_graph(query="<untested function names>")` to verify they\'re real\n'
                    f"   - Report: function name, risk score, caller count, recommendation\n"
                    f"5. Call `dead_code` to check for newly dead code.\n"
                    f"6. Call `large_functions(min_lines=30)` if any changed functions are large.\n"
                    f"7. Only call `impact_analysis` or `review_context` if risk > 0.7.\n\n"
                    f"OUTPUT FORMAT:\n"
                    f"```\n"
                    f"## Pre-Merge Check Results\n"
                    f"- Risk level: HIGH (0.65)\n"
                    f"- Changed functions: 5\n"
                    f"- Test gaps: 2 (UserService.login, PaymentProcessor.process)\n"
                    f"- Dead code found: 0\n"
                    f"- Large functions: 1 (AuthService.authenticate, 45 lines)\n\n"
                    f"## GO/NO-GO Recommendation\n"
                    f"GO (conditional)\n"
                    f"- Fix test gaps before merge\n"
                    f"- Review flow impact: [flow-list]\n"
                    f"- Follow-ups: [list]\n\n"
                    f"## Required Follow-ups\n"
                    f"1. Add tests for UserService.login (risk: 0.45)\n"
                    f"2. Add tests for PaymentProcessor.process (risk: 0.52)\n"
                    f"3. Review affected flows: [login-flow, payment-flow]\n"
                    f"```\n\n"
                    f"IMPORTANT: The recommendation must be GO/NO-GO with 1-sentence justification.\n"
                    f"Be conservative: if uncertain, recommend NO-GO with specific conditions."
                ),
            },
        }
    ]


PROMPT_HANDLERS = {
    "review_changes": _prompt_review_changes,
    "architecture_map": _prompt_architecture_map,
    "debug_issue": _prompt_debug_issue,
    "onboard_developer": _prompt_onboard_developer,
    "pre_merge_check": _prompt_pre_merge_check,
}
