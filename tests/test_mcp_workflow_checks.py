"""The benchmark must reject fast errors and fabricated source excerpts."""
from benchmarks.mcp_workflows import workflow_checks


def test_workflow_checks_reject_errors(tmp_path):
    rows = [{'tool': tool, 'iteration': 0, 'result': {'error': 'unsupported'}}
            for tool in ('search_graph', 'context_pack', 'impact')]
    result = workflow_checks({'symbol': 'target', 'file': 'app.py', 'calls': []}, tmp_path, rows)
    assert result['search_top1'] is False
    assert result['context_includes_target'] is False
    assert result['source_fidelity'] is False
    assert result['context_budget'] is False
    assert result['impact_no_error'] is False


def test_source_checks_accept_column_boundaries_but_reject_modified_text(tmp_path):
    (tmp_path / 'app.js').write_text('  target() {\n    return 1;\n  },\n')
    record = {'name': 'target', 'source_uri': 'app.js', 'line_start': 1, 'line_end': 3,
              'content': 'target() {\n    return 1;\n  }'}
    rows = [{'tool': 'search_graph', 'iteration': 0, 'result': {}},
            {'tool': 'context_pack', 'iteration': 0, 'result': {'context_pack': [record]}},
            {'tool': 'impact', 'iteration': 0, 'result': {}}]
    case = {'symbol': 'target', 'file': 'app.js', 'calls': []}
    assert workflow_checks(case, tmp_path, rows)['source_fidelity'] is True
    record['content'] = record['content'].replace('return 1', 'return 2')
    assert workflow_checks(case, tmp_path, rows)['source_fidelity'] is False
