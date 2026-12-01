---
name: codebase-navigation
description: "Use the graphician code graph for structural code queries: exploring architecture, finding callers and callees, tracing call chains and dependencies, impact analysis, dead code, high fan-out and refactor candidates, and graph query syntax."
---

# Codebase Navigation

Use the graphician code graph for structural code queries. Triggers on: explore the codebase, understand the architecture, what functions exist, show me the structure, who calls this function, what does X call, trace the call chain, find callers of, show dependencies, impact analysis, dead code, unused functions, high fan-out, refactor candidates, code quality audit, graph query syntax, Cypher query examples, edge types, how to use search_graph.

## When to Use
- User asks to explore or understand a codebase structure
- User wants to find who calls a specific function
- User needs impact analysis before making changes
- User wants to find dead code or unused functions
- User is doing a code quality audit or looking for refactor candidates

## Procedure
1. Start with `graphician_minimal_context(target)` to resolve a symbol/file in context
2. For structural queries, use `search_graph(name_pattern=".*")` or `query_graph()` with Cypher
3. For impact analysis, use `graphician_impact(target)` to rank affected symbols
4. For walking dependencies, use `graphician_traverse(target)` to explore call chains
5. For paths between symbols, use `graphician_paths(source, target)`

## Pitfalls
- Always check `graphician_status()` first to verify the graph is up to date
- Use qualified names (e.g., `src/auth.ts::User`) for precise lookups
- Fall back to grep/glob only when Graphician returns no results
