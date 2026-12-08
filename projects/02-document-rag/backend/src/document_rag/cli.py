"""Chuẩn bị schema hoặc tải model khi người học chủ động yêu cầu qua CLI."""

import argparse
import json

from alembic import command
from alembic.config import Config

from document_rag.config import BACKEND_ROOT, Settings
from document_rag.database import create_database


def initialize_database(settings):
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
