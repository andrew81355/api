import asyncio
import httpx
import pytest 
from checker import batch


def test_batch():  # test limit, sequence, resiliense against 2 tipes of errors
    active = peak = 0

    async def receive(request):  # imitate local server
        nonlocal active, peak
        active += 1
        peak = max(active, peak)
        try:
            if request.url.path == "/0":  # 1 request is slow
                await asyncio.sleep(1)
            await asyncio.sleep(0.01)
            if request.url.path == "/1":  # connection error for 2nd
                raise httpx.ConnectError("offline")
            return httpx.Response(200, json={})
        finally:
            active -= 1

    endpoints = []  # create more requests that can be done at same time
    for index in range(9):
        endpoints.append(dict(id=index, name=str(index), url=f"https://unit.test/{index}",
                              method="GET", expected=200, expect_json=True, timeout=0.2, max_ms=500))
    results = asyncio.run(batch(endpoints, transport=httpx.MockTransport(receive)))
    assert peak == 5 and active == 0  # check limit
    assert results[0]["issues"] == ["Timeout"]
    assert results[1]["issues"] == ["Connection Error"]
    assert sum(row["passed"] for row in results) == 7 # others passed
    endpoints[-1]["method"] = "POST"
    with pytest.raises(ValueError):
        asyncio.run(batch(endpoints, transport=httpx.MockTransport(receive)))