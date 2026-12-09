"""Tải bundle NSFW theo commit do người học chỉ định; không chạy cùng server."""

import argparse
import json
import re

from image_review.config import Settings
from image_review.providers.bundles import file_sha256
from image_review.providers.safety import MODEL_NAME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--revision", required=True, help="Commit SHA đầy đủ 40 ký tự từ model repository."
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.revision):
        raise SystemExit("Revision phải là commit SHA đầy đủ, không dùng main hoặc tên nhánh.")
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        raise SystemExit("Cài extra [safety] theo docs/MODEL_SETUP.md trước.") from None
    destination = Settings().safety_directory
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(
            "Thư mục safety đã có nội dung; chọn thư mục mới để không trộn các bundle."
        )
    filenames = ["config.json", "preprocessor_config.json", "model.safetensors"]
    print("Đang tải bundle NSFW theo commit đã chỉ định. Đây là thao tác CLI chủ động.", flush=True)
    snapshot_download(
        repo_id=MODEL_NAME, revision=args.revision, local_dir=destination, allow_patterns=filenames
    )
    manifest = {
        "model_id": MODEL_NAME,
        "revision": args.revision,
        "files": {name: file_sha256(destination / name) for name in filenames},
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Đã ghi manifest. Vẫn cần thử inference và đánh giá trước khi bật cho ảnh thật.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
