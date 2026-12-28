import io
import json
from unittest.mock import Mock

from graphician.interfaces.transport import jsonl_worker


def test_invalid_query_params_do_not_dispatch_or_interrupt_worker(monkeypatch):
    handler = Mock(return_value={})
    monkeypatch.setattr(jsonl_worker, "tool_response_cached", handler)
    query = {"method": "query", "db": "unused", "operation": "status"}
    requests = [
        dict(query, id=str(index), params=value)
        for index, value in enumerate([False, 0, "", [], {}, None])
    ]
    requests.extend([dict(query, id="default"), {"id": "last", "method": "ping"}])
    stream = io.StringIO("\n".join(map(json.dumps, requests)))
    output = io.StringIO()
    jsonl_worker.serve(stream, output, request_timeout=0)
    replies = [json.loads(line) for line in output.getvalue().splitlines()]
    assert [reply["id"] for reply in replies] == [request["id"] for request in requests]
    assert [reply["ok"] for reply in replies] == [False] * 4 + [True] * 4
    assert replies[-1]["pong"]
    assert handler.call_count == 3
