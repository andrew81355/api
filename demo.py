import storage
from datetime import datetime, timezone 
import random 
import pandas as pd 
from rules_analysis import evaluate
BASE = "http://127.0.0.1:8765"
PATHS = ["success", "server-error", "not-found", "unauthorized", 
         "unavailable", "slow", "timeout", "invalid-json"]


def presets():
    routes = [("GET", path) for path in PATHS] 
    routes.append(("POST", "success"))
    items = [] 
    for index, (method, path) in enumerate(routes): 
        items.append({
            "id": index, "name": f"{method} /{path}", 
            "method": method, "url": f"{BASE}/{path}", 
            "expected": 200, "expect_json": True, 
            "timeout": 0.3 if path == "timeout" else 5, 
            "max_ms": 200 if path == "slow" else 2000, 
            "body": '{"lesson": 1}' if method == "POST" else "", 
        })
    return items


def load():
    with storage.connect() as db: 
        db.execute("BEGIN IMMEDIATE")
        for api in presets():
            row = db.execute("SELECT id FROM apis WHERE method=? AND url=? ORDER BY archived,id LIMIT 1",
                             (api["method"], api["url"])).fetchone()
            if row:
                db.execute("UPDATE apis SET archived=0 WHERE id=?", (row["id"],)) 
            else:
                storage.add_api(db, api)
def examples(): 
    now = datetime.now(timezone.utc)
    start = (now - pd.DateOffset(months=12)).to_pydatetime()
    step = (now - start) / 10000
    choices = presets() 
    rng = random.Random(17) 
    for index in range(10000): 
        api = rng.choice(choices)
        code = rng.choice([200, 200, 201, 302, 401, 404, 429, 500, 503, None])
        duration = rng.uniform(10, 6800) 
        error = None
        if code is None:
            error = rng.choice(["Timeout", "Connection Error"]) 
        content = b"{" if rng.random() < 0.1 else b"{}"
        result = evaluate(api, code, content, duration, error) 
        result.update(api_id=None, name=api["name"], url=api["url"], method=api["method"]) 
        result["stamp"] = (now - step * index).isoformat(timespec="microseconds")
        yield result


def generate():
    with storage.connect() as db: 
        db.execute("DELETE FROM checks WHERE source=?", ("Demo Data",))
        storage.write_checks(db, examples(), "Demo Data")


def clear():
    with storage.connect() as db:
        db.execute("DELETE FROM checks WHERE source=?", ("Demo Data",))