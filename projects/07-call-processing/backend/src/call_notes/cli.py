import argparse
import getpass
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text

from call_notes.config import BACKEND_ROOT, Settings
from call_notes.database import create_database
from call_notes.repositories.auth import AuthRepository
from call_notes.services.passwords import hash_password


def alembic_config():
    return Config(str(BACKEND_ROOT / "alembic.ini"))


def migration_head():
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def backup_sqlite_database(database_path: Path):
    if not database_path.is_file():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    backup_path = database_path.with_name(f"{database_path.name}.bak-{stamp}")
    shutil.copy2(database_path, backup_path)
    return backup_path


def initialize_database(settings):
    head = migration_head()
    engine, _ = create_database(settings.database_path)
    config = alembic_config()
    config.attributes["engine"] = engine
    try:
        current = None
        try:
            with engine.connect() as connection:
                current = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
        except Exception:
            current = None
        if current and current != head:
            backup_sqlite_database(settings.database_path)
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def create_user_cli(args):
    settings = Settings()
    initialize_database(settings)
    password = (
        args.password or os.environ.get("CALL_USER_PASSWORD") or getpass.getpass("Mật khẩu: ")
    )
    if len(password) < 8:
        raise SystemExit("Mật khẩu cần tối thiểu 8 ký tự.")
    engine, session_factory = create_database(settings.database_path)
    try:
        repo = AuthRepository(session_factory, settings)
        user = repo.create_user(
            email=args.email,
            name=args.name,
            password_hash=hash_password(password),
            role=args.role,
            workspace_id=args.workspace_id,
        )
        print(
            f"Đã tạo tài khoản {user['email']} (role={user['role']}, workspace={user['workspace_id']})."
        )
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo database hoặc quản lý tài khoản.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init-db", help="Áp dụng migration SQLite mới nhất.")

    user_parser = subparsers.add_parser("create-user", help="Tạo tài khoản mới cho workspace.")
    user_parser.add_argument("--email", required=True)
    user_parser.add_argument("--name", required=True)
    user_parser.add_argument("--role", choices=["admin", "reviewer", "agent"], default="reviewer")
    user_parser.add_argument("--password", default="")
    user_parser.add_argument("--workspace-id", default=None)

    args = parser.parse_args()
    if args.command == "init-db":
        initialize_database(Settings())
        print(f"Đã áp dụng migration đến {migration_head()}.")
    elif args.command == "create-user":
        create_user_cli(args)
    return 0
