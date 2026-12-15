"""CLI khởi tạo database (có sao lưu), chuẩn bị OCR và tạo tài khoản theo vai trò."""

import argparse
import getpass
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


def create_user_cli(settings, email, name, role, workspace_email=None):
    from document_intake.repositories.auth import AuthRepository
    from document_intake.services.passwords import hash_password

    password = getpass.getpass("Nhập mật khẩu (tối thiểu 8 ký tự): ")
    if len(password) < 8:
        raise SystemExit("Mật khẩu cần ít nhất 8 ký tự.")
    engine, session_factory = create_database(settings.database_path)
    try:
        repo = AuthRepository(session_factory, settings)
        workspace_id = None
        if workspace_email:
            owner = repo.find_by_email(workspace_email)
            if owner is None:
                raise SystemExit(f"Không tìm thấy tài khoản chủ kho: {workspace_email}")
            workspace_id = owner.workspace_id
        user = repo.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role=role,
            workspace_id=workspace_id,
        )
        print(
            f"Đã tạo tài khoản {user['email']} ({user['role']}) trong kho {user['workspace_id']}."
        )
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Khởi tạo database, chuẩn bị model OCR hoặc tạo tài khoản."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db")
    sub.add_parser("prepare-ocr")
    user_cmd = sub.add_parser("create-user")
    user_cmd.add_argument("--email", required=True)
    user_cmd.add_argument("--name", required=True)
    user_cmd.add_argument("--role", choices=["clerk", "reviewer", "admin"], default="reviewer")
    user_cmd.add_argument("--workspace-owner", default=None)
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    elif args.command == "create-user":
        create_user_cli(settings, args.email, args.name, args.role, args.workspace_owner)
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
