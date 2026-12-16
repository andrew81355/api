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