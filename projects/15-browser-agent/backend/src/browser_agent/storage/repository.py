"""Kho lưu trữ SQLite cho lịch sử phiên Mây Pilot & replay từng bước."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from browser_agent.domain.schemas import RunRecord, RunSummary


class RunRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pilot_runs (
                    run_id TEXT PRIMARY KEY,
                    goal TEXT NOT NULL,
                    start_url TEXT NOT NULL,
                    browser TEXT NOT NULL,
                    status TEXT NOT NULL,
                    steps_executed INTEGER NOT NULL DEFAULT 0,
                    hitl_pauses INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_pilot_runs_created ON pilot_runs (created_at DESC)"
            )
            conn.commit()

    def save(self, record: RunRecord) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pilot_runs (
                    run_id, goal, start_url, browser, status,
                    steps_executed, hitl_pauses, created_at, updated_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    status = excluded.status,
                    steps_executed = excluded.steps_executed,
                    hitl_pauses = excluded.hitl_pauses,
                    updated_at = excluded.updated_at,
                    payload_json = excluded.payload_json
                """,
                (
                    record.run_id,
                    record.goal,
                    record.start_url,
                    record.metrics.browser_used or record.browser,
                    record.status,
                    record.metrics.steps_executed,
                    record.metrics.hitl_pauses,
                    record.created_at,
                    record.updated_at,
                    record.model_dump_json(),
                ),
            )
            conn.commit()

    def get(self, run_id: str) -> RunRecord | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM pilot_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        if not row:
            return None
        return RunRecord.model_validate_json(row["payload_json"])

    def list_summaries(self, limit: int = 30) -> list[RunSummary]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, goal, start_url, browser, status,
                       steps_executed, hitl_pauses, created_at, updated_at
                FROM pilot_runs
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [RunSummary(**dict(r)) for r in rows]

    def delete(self, run_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM pilot_runs WHERE run_id = ?", (run_id,))
            conn.commit()
            return cur.rowcount > 0

    def list_all_ids(self) -> list[str]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT run_id FROM pilot_runs").fetchall()
        return [str(r["run_id"]) for r in rows]
