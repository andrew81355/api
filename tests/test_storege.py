import sqlite3
import pytest
import storage
from rules_analysis import evaluate


@pytest.fixture # create temp database for test
def endpoint(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    storage.setup()
    api = dict(name="Shop", url="https://unit.test/a", method="GET",
               timeout=2, max_ms=100, expect_json=True, expected=200, body="")
    storage.save(api)
    return storage.active_apis()[0]


def test_snapshot(endpoint):
    result = evaluate(endpoint, None, b"", 50, "Timeout")  #check no response
    storage.record([storage.snapshot(endpoint, result)])
    storage.save(dict(endpoint, name="New", url="https://unit.test/b"), endpoint["id"])  #change name an url
    assert storage.active_apis()[0]["name"] == "New"
    assert storage.recent()[0]["name"] == "Shop"
    storage.archive(endpoint["id"])
    assert storage.active_apis() == []  # check archived
    with storage.connect() as db:
        row = db.execute("SELECT url,code FROM checks").fetchone()
        assert tuple(row) == (endpoint["url"], None)


def test_batch_rollback(endpoint):  # error in the end of batch must rollback all prev records
    row = storage.snapshot(endpoint, evaluate(endpoint, 200, b"{}", 10))
    with pytest.raises(sqlite3.IntegrityError):
        storage.record([row, dict(row, api_id=-1)])
    assert storage.recent() == []