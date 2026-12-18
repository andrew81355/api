import io
import pandas as pd
import demo
import reports
import storage
from rules_analysis import evaluate 

def test_history(tmp_path, monkeypatch): 
    monkeypatch.setenv("MONITOR_DB", str(tmp_path / "report.db"))
    storage.setup()
    demo.load()
    demo.load()
    assert len(storage.active_apis()) == 9
    api = storage.active_apis()[0]
    row = storage.snapshot(api, evaluate(api, 200, b"{}", 12))
    storage.record([row]) 
    demo.generate()
    demo.generate()
    sample = {"source": "Demo Data"}
    assert reports.count(sample) == 10000
    first = reports.read(sample)
    last = reports.read(sample, 500)
    assert len(first) == len(last) == 20
    assert not reports.read(sample, 501)
    assert reports.read(sample, oldest=True)[0] == last[-1]
    filters = dict(sample, search="/success", status="5xx", issue="Server Error", over=2000,
                   start=last[0]["stamp"], end=first[-1]["stamp"])
    total = reports.count(filters)
    assert total > 20
    data = pd.read_csv(io.BytesIO(reports.export(filters))) 
    assert len(data) == total and set(data["Source"]) == {"Demo Data"}
    assert data["URL"].str.endswith("/success").all()
    assert data["HTTP Status"].between(500, 599).all() 
    assert data["Failure Type"].str.contains("Server Error").all()
    assert data["Response Time (ms)"].min() >= 2000
    assert all(point["latency"] > 2000 for point in reports.points(filters, total))
    assert reports.count(dict(filters, status=404)) == 0
    assert reports.count(dict(sample, status="No HTTP Response")) > 0
    assert len(storage.recent()) == 1
    demo.clear() 
    assert reports.count({}) == 1 and reports.read({})[0]["ms"] == 12