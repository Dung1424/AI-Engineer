"""CLI khởi tạo database (có sao lưu) và chuẩn bị OCR."""

import argparse
import json
import sqlite3
from datetime import datetime, timezone

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from document_intake.config import BACKEND_ROOT, Settings
from document_intake.database import create_database
from document_intake.domain.errors import AppError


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
    parser = argparse.ArgumentParser(description="Khởi tạo database hoặc chuẩn bị model OCR.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db")
    sub.add_parser("prepare-ocr")
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    else:
        from document_intake.providers.paddle import PaddleVietOCREngine, create_ocr

        print(
            "Đang chuẩn bị OCR CPU (PP-OCRv5 + VietOCR cho tiếng Việt); lần đầu có thể tải model.",
            flush=True,
        )
        path = BACKEND_ROOT / "runtime" / "ocr-ready.json"
        path.unlink(missing_ok=True)
        try:
            engine = create_ocr(settings.ocr_language, allow_download=True)
        except AppError as error:
            raise SystemExit(f"{error.code}: {error.message}") from None
        path.parent.mkdir(parents=True, exist_ok=True)
        ocr_version = "PP-OCRv5+VietOCR" if isinstance(engine, PaddleVietOCREngine) else "PP-OCRv3"
        path.write_text(
            json.dumps({"language": settings.ocr_language, "ocr_version": ocr_version}),
            encoding="utf-8",
        )
        print(
            f"Đã khởi tạo model ({ocr_version}). Cần kiểm bằng ảnh đại diện trước khi tin dữ liệu OCR."
        )
    return 0
