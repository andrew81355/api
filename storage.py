import json
from datetime import datetime, timezone
import os
import sqlite3
from contextlib import contextmanager


@contextmanager  # few requests  in 1 with block
def connect():
    path = os.getenv("DB_PATH", "database.db")
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")  # not to save checks for non exitsting api
    try:
        with db:
            yield db  # go to block with db connect
    finally:
        db.close()


def setup():
    with connect() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS apis ("
            "id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL, "
            "method TEXT CHECK(method IN ('GET','POST')), expected INTEGER NOT NULL, "
            "expect_json INTEGER, timeout REAL, max_ms REAL, body TEXT, "
            "created TEXT DEFAULT CURRENT_TIMESTAMP, archived INTEGER DEFAULT 0)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS checks ("
            "id INTEGER PRIMARY KEY, api_id INTEGER REFERENCES apis(id), "
            "name TEXT, url TEXT, method TEXT, stamp TEXT NOT NULL, "
            "code INTEGER, expected INTEGER, ms REAL, passed INTEGER, "
            "issues TEXT, advice TEXT, json_check TEXT, "
            "source TEXT NOT NULL CHECK(source IN ('Real Data','Demo Data')))"
        )
        # indexes for faster queries
        db.execute("CREATE INDEX IF NOT EXISTS timeline ON checks(stamp)")
        db.execute("CREATE INDEX IF NOT EXISTS by_code ON checks(code)")
        db.execute("CREATE INDEX IF NOT EXISTS by_source ON checks(source,stamp)")
        db.execute("CREATE INDEX IF NOT EXISTS last_api ON checks(api_id,source,stamp)")
def add_api(db, api):
    cursor = db.execute(
        "INSERT INTO apis(name,url,method,expected,expect_json,timeout,max_ms,body) "
        "VALUES(:name,:url,:method,:expected,:expect_json,:timeout,:max_ms,:body)", api
    )
    return cursor.lastrowid  # save id to associate it with token in session temp memory, as we dont add it


def active_apis():
    with connect() as db:
        rows = db.execute("SELECT * FROM apis WHERE archived=0 ORDER BY name,id") # if not archived
        return [dict(row) for row in rows]
def save(api, api_id=None):  # adding or updating api
    with connect() as db:
        if api_id is None:
            return add_api(db, api)
        change = db.execute(
            "UPDATE apis SET name=:name,url=:url,method=:method,expected=:expected, "
            "expect_json=:expect_json,timeout=:timeout,max_ms=:max_ms,body=:body "
            "WHERE id=:id AND archived=0", dict(api, id=api_id)
        )
        if not change.rowcount:
            raise ValueError("This API is no longer active.")
        return api_id


def archive(api_id):  # archive api from active list
    with connect() as db:
        db.execute("UPDATE apis SET archived=1 WHERE id=?", (api_id,))
def snapshot(api, result):  # save result of check with api and time
    return dict(result, api_id=api["id"], name=api["name"],
                url=api["url"], method=api["method"],
                stamp=datetime.now(timezone.utc).isoformat(timespec="microseconds"))
def write_checks(db, results, source): # save results to db
    for result in results:
        fields = dict(result, source=source, issues=json.dumps(result["issues"]))  # to json
        db.execute(
            "INSERT INTO checks(api_id,name,url,method,stamp,code,expected,ms,passed,issues,advice,json_check,source) "
            "VALUES(:api_id,:name,:url,:method,:stamp,:code,:expected,:ms,:passed,:issues,:advice,:json_check,:source)",
            fields
        )


def record(results):  # for real http requests
    with connect() as db:
        write_checks(db, results, "Real Data")


def recent():  # last checks api for display in table
    with connect() as db:
        rows = db.execute(
            "SELECT c.* FROM checks c JOIN apis a ON c.api_id=a.id "
            "WHERE c.source='Real Data' AND a.archived=0 "
            "ORDER BY c.stamp DESC,c.id DESC LIMIT 20"
        )
        return [dict(row) for row in rows]
def latest_per_api():  # get 1 last api check
    with connect() as db:
        rows = db.execute(  # LEFT JOIN of apis and checks to see string without check too
            "SELECT c.* FROM apis a LEFT JOIN checks c ON c.id=("
            "SELECT id FROM checks WHERE api_id=a.id AND source='Real Data' "
            "ORDER BY stamp DESC,id DESC LIMIT 1) WHERE a.archived=0" # no archived last api
        )
        return [dict(row) for row in rows]
def active_trend():
    with connect() as db:
        rows = db.execute(
            "SELECT substr(stamp,1,10) AS day, AVG(ms) AS average FROM checks c "
            "JOIN apis a ON a.id=c.api_id WHERE a.archived=0 AND c.source='Real Data' " 
            "AND code IS NOT NULL GROUP BY day ORDER BY day" 
        )
        return [dict(row) for row in rows]