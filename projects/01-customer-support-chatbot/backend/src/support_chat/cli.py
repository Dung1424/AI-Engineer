"""Migration, tài khoản local và fixture opt-in; mật khẩu nhập qua prompt ẩn."""

import argparse
import json
from getpass import getpass
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import select

from support_chat.config import BACKEND_ROOT, Settings
from support_chat.database import configure_journal, create_database
from support_chat.domain.errors import AppError
from support_chat.maintenance import backup_database
from support_chat.repositories.models import Conversation, Message, Ticket, Turn
from support_chat.seed import seed_database


def migration_config():
    return Config(str(BACKEND_ROOT / "alembic.ini"))


def migration_head():
    return ScriptDirectory.from_config(migration_config()).get_current_head()


def initialize_database(settings):
    existed = settings.database_path.is_file()
    engine, _ = create_database(settings.database_path, settings.sqlite_busy_timeout_ms)
    try:
        with engine.connect() as connection:
            revision = MigrationContext.configure(connection).get_current_revision()
        if existed and revision != migration_head():
            backup_database(settings.database_path, settings.database_path.parent / "backups")
        config = migration_config()
        config.attributes["engine"] = engine
        command.upgrade(config, "head")
        configure_journal(engine)
        settings.database_path.chmod(0o600)
    finally:
        engine.dispose()


def export_legacy(session_factory, destination):
    """Xuất bản ghi cũ mà không tự gán cho tài khoản mới."""
    with session_factory() as session:
        conversations = session.scalars(
            select(Conversation).where(Conversation.is_legacy.is_(True))
        ).all()
        ids = [row.id for row in conversations]

        def values(rows):
            return [
                {column.name: getattr(row, column.name) for column in row.__table__.columns}
                for row in rows
            ]

        result = {"conversations": values(conversations)}
        for model in [Turn, Message, Ticket]:
            result[model.__tablename__] = values(
                session.scalars(select(model).where(model.conversation_id.in_(ids))).all()
            )
    with Path(destination).open("x", encoding="utf8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
    Path(destination).chmod(0o600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-db")
    commands.add_parser("seed-demo")
    user = commands.add_parser("create-user")
    user.add_argument("--email", required=True)
    user.add_argument("--role", choices=["customer", "staff", "admin"], default="customer")
    reset = commands.add_parser("reset-password")
    reset.add_argument("--email", required=True)
    disable = commands.add_parser("disable-user")
    disable.add_argument("--email", required=True)
    assign = commands.add_parser("assign-order")
    assign.add_argument("--code", required=True)
    assign.add_argument("--customer-email", required=True)
    assign.add_argument("--allow-fixture", action="store_true")
    export = commands.add_parser("export-legacy")
    export.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã migrate và bật WAL. init-db không tự nạp dữ liệu mẫu.")
        return 0
    engine, factory = create_database(settings.database_path, settings.sqlite_busy_timeout_ms)
    try:
        from support_chat.domain.schemas import Credentials
        from support_chat.repositories.orders import OrderRepository
        from support_chat.repositories.users import UserRepository
        from support_chat.services.passwords import hash_password

        users = UserRepository(factory)
        if args.command in {"create-user", "reset-password"}:
            password = getpass("Mật khẩu (ít nhất 12 ký tự): ")
            if password != getpass("Nhập lại mật khẩu: "):
                raise ValueError()
            credentials = Credentials(email=args.email, password=password)
            encoded = hash_password(credentials.password)
            if args.command == "create-user":
                users.create(credentials.email, encoded, args.role)
            else:
                users.reset_password(credentials.email, encoded)
        elif args.command == "disable-user":
            users.disable(args.email.strip().casefold())
        elif args.command == "seed-demo":
            seed_database(factory)
        elif args.command == "assign-order":
            OrderRepository(factory).assign(
                args.code, args.customer_email.strip().casefold(), args.allow_fixture
            )
        elif args.command == "export-legacy":
            export_legacy(factory, args.output)
        print("Đã hoàn tất thao tác local.")
        return 0
    except AppError as exc:
        print(exc.message)
        return 2
    except (ValueError, FileExistsError):
        print("Thông tin chưa hợp lệ hoặc file xuất đã có; kiểm tra email, mật khẩu và đường dẫn.")
        return 2
    finally:
        engine.dispose()
