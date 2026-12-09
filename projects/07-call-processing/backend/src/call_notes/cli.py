import argparse

from alembic import command
from alembic.config import Config

from call_notes.config import BACKEND_ROOT, Settings
from call_notes.database import create_database
from call_notes.providers.weights import prepare_weights


def initialize_database(settings):
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo database hoặc tải Whisper base local.")
    parser.add_argument("command", choices=["init-db", "prepare-whisper"])
    args = parser.parse_args()
    if args.command == "init-db":
        initialize_database(Settings())
        print("Đã áp dụng migration.")
    else:
        try:
            prepare_weights(Settings().whisper_directory)
        except Exception as error:
            raise SystemExit(
                "Chưa chuẩn bị được model. Loại lỗi: " + type(error).__name__
            ) from None
    return 0
