from graphician.core import Graph
from graphician.interfaces.cli.response.formatting import _apply_guardrails


def test_negative_offset_starts_at_first_hit_with_consistent_metadata():
    result = _apply_guardrails(
        {"hits": ["a", "b", "c"]}, Graph(), {"offset": -1, "response_limit": 2}, "standard"
    )
    assert result["hits"] == ["a", "b"]
    guardrails = result["guardrails"]
    page = guardrails["pagination"]["hits"]
    assert guardrails["offset"] == page["offset"] == 0
    assert page["returned"] == len(result["hits"])
    assert page["has_more"]
