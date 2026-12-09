import argparse
import hashlib
import json
import ssl
import urllib.request
import uuid

import certifi
from alembic import command
from alembic.config import Config

from image_review.config import BACKEND_ROOT, Settings
from image_review.database import create_database
from image_review.providers.classifier import WEIGHT_NAME, WEIGHT_SHA256, WEIGHT_URL, weight_status


def initialize_database(settings):
    engine, _ = create_database(settings.database_path)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.attributes["engine"] = engine
    try:
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def prepare_model(settings):
    if weight_status(settings.model_directory):
        print("Đã có trọng số hợp lệ; không tải lại.")
        return
    settings.model_directory.mkdir(parents=True, exist_ok=True)
    temporary = settings.model_directory / (uuid.uuid4().hex + ".part")
    try:
        print("Đang tải trọng số MobileNetV3 Small từ nguồn chính thức PyTorch…", flush=True)
        request = urllib.request.Request(
            WEIGHT_URL, headers={"User-Agent": "AI-Engineer-Learning/1.0"}
        )
        with urllib.request.urlopen(
            request, timeout=20, context=ssl.create_default_context(cafile=certifi.where())
        ) as response:
            with temporary.open("wb") as output:
                size = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > 20 * 1024 * 1024:
                        raise ValueError("Trọng số vượt kích thước dự kiến.")
                    output.write(chunk)
        digest = hashlib.sha256(temporary.read_bytes()).hexdigest()
        if digest != WEIGHT_SHA256:
            raise ValueError("Hash trọng số không khớp nguồn torchvision.")
        temporary.replace(settings.model_directory / WEIGHT_NAME)
        (settings.model_directory / "manifest.json").write_text(
            json.dumps(
                {
                    "model": "mobilenet_v3_small",
                    "weights": "IMAGENET1K_V1",
                    "sha256": digest,
                    "source": WEIGHT_URL,
                },
                indent=2,
            )
        )
        print("Đã chuẩn bị trọng số, SHA-256:", digest)
    except Exception as error:
        raise SystemExit(
            "Chưa tải được model hoặc hash không hợp lệ. Xem docs/MODEL_SETUP.md. Loại lỗi: "
            + type(error).__name__
        ) from None
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(
        description="Khởi tạo SQLite hoặc chuẩn bị trọng số phân loại local."
    )
    parser.add_argument("command", choices=["init-db", "prepare-model"])
    args = parser.parse_args()
    settings = Settings()
    if args.command == "init-db":
        initialize_database(settings)
        print("Đã áp dụng migration:", settings.database_path)
    else:
        prepare_model(settings)
    return 0
