"""CLI khởi tạo database Alembic cho Mây Voice."""

import sys
from pathlib import Path

from alembic import command
from alembic.config import Config

from voice_agent.config import Settings
from voice_agent.repositories.store import Store


def init_db():
    settings = Settings()
    if settings.database_url.startswith("sqlite:///"):
        Path(settings.database_url[len("sqlite:///") :]).parent.mkdir(parents=True, exist_ok=True)
    backend_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "migrations"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(cfg, "head")
    Store(settings.database_url).ensure_seeded()


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "init-db":
        init_db()
        return 0
    print("Cách dùng: voice-agent init-db")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
