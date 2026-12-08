import argparse
import json

from alembic import command
from alembic.config import Config

from document_intake.config import BACKEND_ROOT, Settings
from document_intake.database import create_database
from document_intake.domain.errors import AppError


def initialize_database(settings):
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Khởi tạo database hoặc chủ động tải model OCR local."
    )
    parser.add_argument("command", choices=["init-db", "prepare-ocr"])
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    else:
        from document_intake.providers.paddle import create_ocr

        print("Đang chuẩn bị PaddleOCR CPU; lần đầu có thể tải model từ nhà cung cấp.", flush=True)
        path = BACKEND_ROOT / "runtime" / "ocr-ready.json"
        path.unlink(missing_ok=True)
        try:
            create_ocr(settings.ocr_language)
        except AppError as error:
            raise SystemExit(f"{error.code}: {error.message}") from None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"language": settings.ocr_language, "ocr_version": "PP-OCRv3"}),
            encoding="utf-8",
        )
        print("Đã khởi tạo model. Cần kiểm bằng ảnh đại diện trước khi tin dữ liệu OCR.")
    return 0
