import argparse

from alembic import command
from alembic.config import Config

from recommendation.config import BACKEND_ROOT, Settings
from recommendation.database import create_database
from recommendation.providers.dataset import load_dataset
from recommendation.providers.model import fit_model, save_model


def initialize_database(settings):
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def build_model(settings):
    model = fit_model(load_dataset(settings.data_directory))
    save_model(model, settings.model_path)
    return model


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo database và build model gợi ý offline.")
    parser.add_argument("command", choices=["init-db", "build-model"])
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    else:
        model = build_model(settings)
        print(
            f"Đã build model: {len(model.ids)} tài nguyên, {model.training_users} hồ sơ mẫu, {model.training_events} tương tác trước mốc."
        )
    return 0
