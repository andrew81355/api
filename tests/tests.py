import httpx
import pytest
from check import fetch, interpret
from rules_analysis import evaluate

API = dict(url="https://unit.test", method="GET", timeout=1, expected=200, expect_json=True, max_ms=100)
def test_contract():  # check api contract
    custom = dict(API, expected=404, expect_json=False)
    assert evaluate(custom, 404, b"text", 100)["passed"]
    assert not evaluate(dict(API, expected=201), 200, b"{}", 1)["passed"]  #not - expected 201 got 200
def test_multiple_errors():  # test few errors at once
    result = evaluate(API, 503, b"{", 101)
    assert result["issues"] == ["Unexpected HTTP Status", "Server Error", "Malformed JSON", "Slow Response"]
    assert "availability" in result["advice"] and "performance" in result["advice"]  # both advice
def test_post():
    api = dict(API, method="POST", body='{"x":1}')

    def reply(request):
        assert request.method == "POST" and request.content == b'{"x":1}'
        assert request.headers["authorization"] == "Bearer sample"
        return httpx.Response(200, json={})

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        with pytest.raises(ValueError):
            fetch(client, api)
        result = interpret(api, *fetch(client, api, True, "sample"))
        assert result["passed"] and "sample" not in str(result)


@pytest.mark.parametrize("failure, label", [(httpx.ReadTimeout, "Timeout"), (httpx.ConnectError, "Connection Error")]) 
def test_network(failure, label): 
    def fail(request):
        raise failure("offline")

    with httpx.Client(transport=httpx.MockTransport(fail)) as client:
        result = interpret(API, *fetch(client, API))
        assert result["code"] is None and result["issues"] == [label]