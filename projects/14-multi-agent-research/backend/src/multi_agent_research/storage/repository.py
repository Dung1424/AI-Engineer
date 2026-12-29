"""Kho lưu trữ SQLite cho các phiên Mini Anthropic Deep Research (kèm checkpoint chờ duyệt kế hoạch)."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from multi_agent_research.domain.schemas import RunRecord, RunSummary


class RunRepository:
    """Lưu trữ toàn bộ RunRecord (plan, subagent_briefs, sources, tasks, events, report V1/V2) trong SQLite."""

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
                CREATE TABLE IF NOT EXISTS deep_research_runs (
                    run_id TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    complexity TEXT NOT NULL DEFAULT 'moderate',
                    status TEXT NOT NULL,
                    grounding_score INTEGER,
                    decision TEXT,
                    subagents_count INTEGER NOT NULL DEFAULT 0,
                    sources_count INTEGER NOT NULL DEFAULT 0,
                    tasks_done INTEGER NOT NULL DEFAULT 0,
                    tasks_total INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_deep_research_created ON deep_research_runs (created_at DESC)"
            )
            conn.commit()

    def save(self, record: RunRecord) -> None:
        final_cite = record.citation_final or record.citation_v1
        tasks_done = sum(1 for t in record.tasks if t.status == "done")
        complexity = record.plan.complexity if record.plan else "moderate"
        subagents_count = len(record.subagent_briefs) or (len(record.plan.subagents) if record.plan else 0)
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO deep_research_runs (
                    run_id, query, complexity, status, grounding_score, decision,
                    subagents_count, sources_count, tasks_done, tasks_total,
                    created_at, updated_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    complexity = excluded.complexity,
                    status = excluded.status,
                    grounding_score = excluded.grounding_score,
                    decision = excluded.decision,
                    subagents_count = excluded.subagents_count,
                    sources_count = excluded.sources_count,
                    tasks_done = excluded.tasks_done,
                    tasks_total = excluded.tasks_total,
                    updated_at = excluded.updated_at,
                    payload_json = excluded.payload_json
                """,
                (
                    record.run_id,
                    record.query,
                    complexity,
                    record.status,
                    final_cite.grounding_score if final_cite else None,
                    final_cite.decision if final_cite else None,
                    subagents_count,
                    len(record.sources),
                    tasks_done,
                    len(record.tasks),
                    record.created_at,
                    record.updated_at,
                    record.model_dump_json(),
                ),
            )
            conn.commit()

    def get(self, run_id: str) -> RunRecord | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM deep_research_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        if not row:
            return None
        return RunRecord.model_validate_json(row["payload_json"])

    def list_summaries(self, limit: int = 30) -> list[RunSummary]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, query, complexity, status, grounding_score, decision,
                       subagents_count, sources_count, tasks_done, tasks_total,
                       created_at, updated_at
                FROM deep_research_runs
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [RunSummary(**dict(r)) for r in rows]

    def delete(self, run_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM deep_research_runs WHERE run_id = ?", (run_id,))
            conn.commit()
            return cur.rowcount > 0
