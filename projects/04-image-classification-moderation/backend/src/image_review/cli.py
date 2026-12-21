"""CLI khởi tạo và nâng cấp database SQLite (có tự động sao lưu trước khi migrate)."""

import argparse
import sqlite3
from datetime import datetime, timezone

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from image_review.config import BACKEND_ROOT, Settings
from image_review.database import create_database


def migration_head():
    """Đọc revision mới nhất từ thư mục migrations thay vì cố định chuỗi phiên bản."""
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    return ScriptDirectory.from_config(config).get_current_head()


def initialize_database(settings):
    path = settings.database_path
    head = migration_head()
    if path.exists():
        with sqlite3.connect(path) as connection:
            has_alembic = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='alembic_version'"
            ).fetchone()
            version = (
                connection.execute("SELECT version_num FROM alembic_version").fetchone()
                if has_alembic
                else None
            )
            if version and version[0] != head:
                backup = path.with_name(
                    path.name
                    + "."
                    + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
                    + ".bak"
                )
                with sqlite3.connect(backup) as destination:
                    connection.backup(destination)
                    if destination.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                        raise RuntimeError("Bản sao lưu chưa hợp lệ; chưa nâng database.")
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo và nâng cấp SQLite cho Mây Lens.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db")
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    return 0
