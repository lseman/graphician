"""Evaluation must reject plausible fabricated excerpts and error responses."""
import json

from benchmarks.review_workflows import context_checks


def test_checks_reject_fabricated_source_and_bad_budget(tmp_path):
    (tmp_path / 'app.py').write_text('def work():\n    return 1\n')
    case = {'source_contains': ['return 1']}
    record = {'qualified_name': 'work', 'source_uri': 'app.py', 'line_start': 1,
              'line_end': 2, 'content': 'def work():\n    return 1\n', 'token_count': 0}
    for _ in range(5):
        record['token_count'] = (len(json.dumps(record).encode()) + 3) // 4
    result = {'context_pack': [record], 'total_tokens': record['token_count']}
    assert all(context_checks(case, tmp_path, 'work', result).values())
    record['content'] += '# fabricated'
    assert not context_checks(case, tmp_path, 'work', result)['source_fidelity']
    assert not context_checks(case, tmp_path, 'work', result)['budget']
    assert not all(context_checks(case, tmp_path, 'work', {'error': 'unavailable'}).values())
