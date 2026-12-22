"""Matched workflow gates reject fast errors and fabricated source evidence."""
import json

from benchmarks.matched_mcp import check_codegraph, check_graphician


def packet(value):
    text = value if isinstance(value, str) else json.dumps(value)
    return {'result': {'content': [{'type': 'text', 'text': text}]}}


def test_common_task_checks_require_verbatim_source_and_known_caller(tmp_path):
    text = 'def known():\n    return 1\n\ndef entry(): return known()\n'
    (tmp_path/'app.py').write_text(text)
    case = {'symbol': 'known', 'file': 'app.py', 'line': 1, 'source': 'def known():\n    return 1',
            'caller': 'entry', 'caller_file': 'app.py'}
    graphician = [packet({'hits': [{'name': 'known', 'source_uri': 'app.py'}]}),
                  packet({'context_pack': [{'name': 'known', 'source_uri': 'app.py', 'line_start': 1,
                                            'line_end': 2, 'content': case['source']}]}),
                  packet({'impacted': [{'qualified_name': 'file::app.py::entry', 'source_uri': 'app.py'}]})]
    codegraph = [packet('**known** (function)\napp.py:1'),
                 packet('```python\n1\tdef known():\n2\t    return 1\n```'),
                 packet('**app.py:**\nknown:1, entry:4\n')]
    assert all(check_graphician(case, graphician, tmp_path).values())
    assert all(check_codegraph(case, codegraph, tmp_path).values())
    graphician[1] = packet({'context_pack': [{'name': 'known', 'source_uri': 'app.py', 'line_start': 1,
                                            'line_end': 2, 'content': case['source']+' # fabricated'}]})
    codegraph[1] = packet('```python\n1\tdef known():\n2\t    return 1 # fabricated\n```')
    assert check_graphician(case, graphician, tmp_path)['source_fidelity'] is False
    assert check_codegraph(case, codegraph, tmp_path)['source_fidelity'] is False
    for checker in (check_graphician, check_codegraph):
        assert not all(checker(case, [{'error': 'unavailable'}]*3, tmp_path).values())
