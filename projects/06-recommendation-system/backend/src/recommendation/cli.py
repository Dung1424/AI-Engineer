"""CLI khởi tạo database (kèm sao lưu tự động), build model offline và tạo tài khoản RBAC."""

import argparse
import getpass
import sqlite3
from datetime import datetime, timezone

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from recommendation.config import BACKEND_ROOT, Settings
from recommendation.database import create_database
from recommendation.providers.dataset import load_dataset
from recommendation.providers.model import fit_model, save_model


def migration_head():
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    return ScriptDirectory.from_config(config).get_current_head()


def initialize_database(settings):
    if settings.database_path.exists() and settings.database_path.stat().st_size > 0:
        backup_dir = settings.database_path.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"{settings.database_path.stem}-{stamp}.sqlite3"
        with sqlite3.connect(str(settings.database_path)) as src:
            with sqlite3.connect(str(backup_path)) as dst:
                src.backup(dst)
            with sqlite3.connect(str(backup_path)) as check:
                if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise RuntimeError("Bản sao lưu SQLite chưa hợp lệ; hủy nâng cấp.")
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def build_model(settings):
    import csv

    from recommendation.repositories.profiles import ProfileRepository

    dataset = load_dataset(settings.data_directory)
    extra_items = []
    extra_events = []
    if settings.database_path.exists():
        engine, session_factory = create_database(settings.database_path)
        try:
            repo = ProfileRepository(session_factory)
            try:
                extra_items = repo.list_custom_items()
                extra_events = repo.export_live_interactions()
            except Exception:
                extra_items = []
        finally:
            engine.dispose()
    seed_csv = settings.model_path.parent / "seeded_community_events.csv"
    if seed_csv.exists():
        with open(seed_csv, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if (
                    row.get("user_id")
                    and row.get("item_id")
                    and row.get("event_type") in {"view", "like"}
                ):
                    extra_events.append(
                        {
                            "user_id": row["user_id"],
                            "item_id": row["item_id"],
                            "event_type": row["event_type"],
                        }
                    )
    model = fit_model(
        dataset,
        extra_items=extra_items or None,
        extra_events=extra_events or None,
    )
    save_model(model, settings.model_path)
    return model


def create_user_cli(settings, email, name, role):
    from recommendation.repositories.auth import AuthRepository
    from recommendation.services.passwords import hash_password

    password = getpass.getpass("Nhập mật khẩu (tối thiểu 8 ký tự): ")
    if len(password) < 8:
        raise SystemExit("Mật khẩu cần ít nhất 8 ký tự.")
    engine, session_factory = create_database(settings.database_path)
    try:
        repo = AuthRepository(session_factory, settings)
        user = repo.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role=role,
        )
        print(f"Đã tạo tài khoản {user['email']} ({user['role']}).")
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Khởi tạo database, build model gợi ý offline hoặc tạo tài khoản RBAC."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db")
    sub.add_parser("build-model")
    user_cmd = sub.add_parser("create-user")
    user_cmd.add_argument("--email", required=True)
    user_cmd.add_argument("--name", required=True)
    user_cmd.add_argument("--role", choices=["admin", "member"], default="member")
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    elif args.command == "create-user":
        create_user_cli(settings, args.email, args.name, args.role)
    else:
        model = build_model(settings)
        print(
            f"Đã build model: {len(model.ids)} tài nguyên, {model.training_users} hồ sơ mẫu, {model.training_events} tương tác trước mốc."
        )
    return 0
