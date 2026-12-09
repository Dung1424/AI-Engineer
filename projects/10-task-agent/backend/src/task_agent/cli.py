import argparse

from alembic import command
from alembic.config import Config

from task_agent.config import BACKEND_ROOT, Settings
from task_agent.database import create_database


def initialize_database(settings):
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo database local.")
    parser.add_argument("command", choices=["init-db"])
    parser.parse_args()
    initialize_database(Settings())
    print("Đã áp dụng migration.")
    return 0
