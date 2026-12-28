from unittest.mock import Mock

import pytest

from graphician.interfaces.transport import jsonl_worker


def test_invalid_refresh_roots_never_start_indexing(monkeypatch):
    launch = Mock(return_value=True)
    monkeypatch.setattr(jsonl_worker, "_spawn_refresh", launch)
    request = {"id": "1", "method": "refresh", "db": "unused"}
    for root in (False, 0, "", [], {}):
        with pytest.raises(ValueError, match=r"refresh\.root"):
            jsonl_worker._response(dict(request, root=root))
    launch.assert_not_called()
    jsonl_worker._response(request)
    launch.assert_called_once_with("unused", ".")
