"""Chuẩn bị schema hoặc tải model khi người học chủ động yêu cầu qua CLI."""

import argparse
import json
import sqlite3
from datetime import datetime, timezone

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from document_rag.config import BACKEND_ROOT, Settings
from document_rag.database import create_database


def migration_head():
    """Đọc revision mới nhất từ thư mục migrations thay vì cố định chuỗi phiên bản."""
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    return ScriptDirectory.from_config(config).get_current_head()


def initialize_database(settings):
    path = settings.database_path
    head = migration_head()
    if path.exists():
        with sqlite3.connect(path) as connection:
            version = connection.execute("SELECT version_num FROM alembic_version").fetchone()
            if version and version[0] != head:
                backup = path.with_name(
                    path.name
                    + "."
                    + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
                    + ".bak"
                )
                with sqlite3.connect(backup) as destination:
                    connection.backup(destination)
                    if destination.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                        raise RuntimeError("Bản sao lưu chưa hợp lệ; chưa nâng database.")
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def prepare_model(settings):
    if settings.embedding_model != "intfloat/multilingual-e5-small":
        raise SystemExit(
            "Recipe hiện chỉ hỗ trợ multilingual-e5-small; cần recipe riêng khi đổi model."
        )
    if settings.model_directory.exists() and any(settings.model_directory.iterdir()):
        raise SystemExit("Thư mục model đã có dữ liệu. Không tự ghi đè bundle đang dùng.")
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise SystemExit(
            "Cài python -m pip install -e '.[semantic]' trước khi chuẩn bị model."
        ) from exc
    from document_rag.providers.semantic import directory_fingerprint

    print(
        "Đang tải model từ Hugging Face; bước này chỉ chạy khi bạn gọi prepare-model.", flush=True
    )
    model = SentenceTransformer(settings.embedding_model, device="cpu", trust_remote_code=False)
    model.save(str(settings.model_directory), safe_serialization=True)
    manifest = {
        "model": settings.embedding_model,
        "fingerprint": directory_fingerprint(settings.model_directory),
    }
    (settings.model_directory / "rag-model-manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print("Đã chuẩn bị bundle model local. Khởi động lại API trước khi dùng.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init-db", "prepare-model"])
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration. Database:", settings.database_path)
    else:
        prepare_model(settings)
    return 0
