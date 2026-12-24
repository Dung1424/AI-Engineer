"""CLI nội bộ khởi tạo database Alembic và sinh sẵn 3 video mẫu H.264 cho Mây Vision."""

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config

from video_analytics.config import BACKEND_ROOT, Settings
from video_analytics.repositories.store import Store


def init_db() -> None:
    cfg_settings = Settings()
    runtime_dir = cfg_settings.runtime_path()
    alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", cfg_settings.database_url)
    command.upgrade(alembic_cfg, "head")
    store = Store(cfg_settings.database_url, runtime_dir=Path(runtime_dir))
    store.seed_samples_if_empty()


def main() -> int:
    parser = argparse.ArgumentParser(description="Quản trị cơ sở dữ liệu Mây Vision.")
    parser.add_argument("command", choices=["init-db"])
    args = parser.parse_args()
    if args.command == "init-db":
        init_db()
        print("Mây Vision database & 3 video mẫu đã sẵn sàng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
