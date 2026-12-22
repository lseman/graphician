# ruff: noqa: F821
"""Pre-projection tool response, evaluated with the live response module globals.

Benchmark source fixture; intentionally not imported as an independent module.
"""

def _tool_response(db_path: str, operation: str, params: dict[str, Any], use_cache: bool) -> dict[str, Any]:
    """Internal: build response."""
    store = GraphStore(db_path)
    try:
        cached = None
        if use_cache:
            cached = _load_cached(db_path)
        if cached is not None:
            graph = cached
        else:
            fingerprint = _database_stamp(db_path) if use_cache else None
            graph = store.load_graph()
            if use_cache:
                _cache_put(db_path, graph, fingerprint)
        detail = DetailLevel.from_params(params)
        response = _dispatch(operation, graph, params, detail, db_path, store)
        response = _apply_guardrails(response, graph, params, detail)
        if store.get_metadata('repository_root') is not None:
            from ..git import extraction_freshness
            extraction = extraction_freshness(store)
            if extraction['requires_rebuild']:
                response['_index'] = {'extraction_state': extraction['state'], 'requires_rebuild': True}
        no_hints = params.get('no_hints', False) is True
        if not no_hints:
            hints = generate_hints(operation, response)
            if hints and (hints.get('next_steps') or hints.get('related') or hints.get('warnings')):
                response['_hints'] = hints
        return response
    finally:
        store.close()
