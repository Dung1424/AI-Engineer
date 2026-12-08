"""SQLite giữ run,trace và publication trong transaction cục bộ."""

import json
import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path
from datetime import datetime, timezone
from report_flow.errors import NotFoundError, ConflictError


class Repository:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as connection:
            connection.executescript(
                """
CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY,request_key TEXT UNIQUE NOT NULL,request_hash TEXT NOT NULL,version INTEGER NOT NULL,state_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,run_id TEXT NOT NULL,kind TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS publications(report_id TEXT PRIMARY KEY,run_id TEXT UNIQUE NOT NULL,report_sha256 TEXT NOT NULL,markdown TEXT NOT NULL);
"""
            )

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def transaction(self):
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def load(self, connection, run_id):
        row = connection.execute(
            "SELECT * FROM runs WHERE run_id=?", (run_id,)
        ).fetchone()
        if row is None:
            raise NotFoundError("Không có run này.")
        state = json.loads(row["state_json"])
        state["version"] = row["version"]
        return state

    def save(self, connection, state):
        connection.execute(
            "UPDATE runs SET version=?,state_json=? WHERE run_id=?",
            (
                state["version"],
                json.dumps(state, ensure_ascii=False, allow_nan=False),
                state["run_id"],
            ),
        )

    def event(self, connection, run_id, kind, payload):
        connection.execute(
            "INSERT INTO events(run_id,kind,payload_json,created_at) VALUES(?,?,?,?)",
            (
                run_id,
                kind,
                json.dumps(payload, ensure_ascii=False, allow_nan=False),
                datetime.now(timezone.utc).isoformat(),
            ),
        )

    def get(self, run_id):
        connection = self.connect()
        try:
            return self.load(connection, run_id)
        finally:
            connection.close()

    def events(self, run_id):
        connection = self.connect()
        try:
            self.load(connection, run_id)
            return [
                {
                    "seq": row["seq"],
                    "kind": row["kind"],
                    "payload": json.loads(row["payload_json"]),
                    "created_at": row["created_at"],
                }
                for row in connection.execute(
                    "SELECT * FROM events WHERE run_id=? ORDER BY seq", (run_id,)
                )
            ]
        finally:
            connection.close()

    def publication(self, report_id):
        connection = self.connect()
        try:
            row = connection.execute(
                "SELECT * FROM publications WHERE report_id=?", (report_id,)
            ).fetchone()
            if row is None:
                raise NotFoundError("Không có bản công bố cục bộ này.")
            return dict(row)
        finally:
            connection.close()
