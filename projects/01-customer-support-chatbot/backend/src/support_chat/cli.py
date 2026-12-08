"""Lệnh chuẩn bị database, không tự mở server hoặc tải model."""

import argparse

from alembic import command
from alembic.config import Config

from support_chat.config import BACKEND_ROOT, Settings
from support_chat.database import create_database
from support_chat.seed import seed_database


def initialize_database(settings):
    engine, session_factory = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    command.upgrade(config, "head")
    seed_database(session_factory)
    engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init-db"])
    parser.parse_args()
    settings = Settings()
    initialize_database(settings)
    print("Đã áp dụng migration và chuẩn bị dữ liệu giả lập.")
    print("Database:", settings.database_path)
    return 0
