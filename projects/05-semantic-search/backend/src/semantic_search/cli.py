import argparse

from alembic import command
from alembic.config import Config

from semantic_search.config import BACKEND_ROOT, Settings
from semantic_search.database import create_database
from semantic_search.providers.bundles import prepare_bundle


def initialize_database(settings):
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo SQLite hoặc tải model tìm kiếm local.")
    parser.add_argument("command", choices=["init-db", "prepare-models"])
    parser.add_argument("--kind", choices=["text", "image", "all"], default="all")
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    else:
        try:
            for kind in ["text", "image"] if args.kind == "all" else [args.kind]:
                prepare_bundle(settings.model_directory, kind)
        except Exception as error:
            raise SystemExit(
                "Chưa chuẩn bị xong model. Loại lỗi: "
                + type(error).__name__
                + ". Xem docs/MODEL_SETUP.md rồi chạy lại."
            ) from None
    return 0
