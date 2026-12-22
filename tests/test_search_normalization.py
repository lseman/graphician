"""Identifier boundaries stay stable for ASCII and Unicode source text."""

import pytest

from graphician.analysis.search.vocabulary import _normalize_identifier


@pytest.mark.parametrize('text,expected', [
    ('HTTPRequestParser', 'http request parser'),
    ('parseHTTPResponse', 'parse http response'),
    ('a1b23C', 'a 1 b 23 c'),
    ('XML2HTTPParser', 'xml 2 http parser'),
    ('ABc', 'a bc'),
    ('foo_bar--baz.py\n  return Value42', 'foo bar baz py return value 42'),
    ('', ''),
    ('_\t\n!?', ''),
    ('CaféWorker42', 'café worker 42'),
    ('ÅHTTPParser', 'åhttp parser'),
    ('日本語42', '日本語 42'),
])
def test_identifier_normalization_preserves_boundaries(text, expected):
    assert _normalize_identifier(text) == expected
