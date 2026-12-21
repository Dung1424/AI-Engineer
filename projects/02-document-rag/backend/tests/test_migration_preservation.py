"""Nâng schema không đổi chủ kho cũ hoặc xóa dữ liệu; backup thực sự đọc được."""

import sqlite3

from alembic import command
from alembic.config import Config

from document_rag.cli import initialize_database
from document_rag.config import BACKEND_ROOT
from document_rag.database import create_database


def test_legacy_migration_backs_up_and_preserves_sources(settings):
    path = settings.database_path.with_name("legacy.sqlite3")
    engine, _ = create_database(path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "0001")
    finally:
        engine.dispose()
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO workspaces(id, corpus_revision) VALUES (?, ?)", ("old-browser", 1))
        db.execute(
            "INSERT INTO documents(id, owner_id, title, filename, format, sha256, pages_json, character_count, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                "old-doc",
                "old-browser",
                "Fixture",
                "fixture.txt",
                "txt",
                "test-sha",
                '["legacy test only"]',
                16,
                "2026-12-14",
            ),
        )
        db.execute(
            "INSERT INTO chunks(id, document_id, ordinal, page, start, end, text) VALUES (?,?,?,?,?,?,?)",
            ("old-chunk", "old-doc", 0, 1, 0, 16, "legacy test only"),
        )
    initialize_database(settings.model_copy(update={"database_path": path}))
    backups = list(path.parent.glob("legacy.sqlite3.*.bak"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as backup:
        assert backup.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0001"
        assert backup.execute("SELECT text FROM chunks").fetchone()[0] == "legacy test only"
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0002"
        assert db.execute(
            "SELECT owner_id, family_id, version, is_active FROM documents"
        ).fetchone() == ("old-browser", "old-doc", 1, 1)
        assert db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1
        tables = {
            row[0]
            for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        assert "users" not in tables and "auth_sessions" not in tables
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
