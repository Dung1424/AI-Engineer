import hashlib
import ssl
import urllib.request
import uuid

import certifi

WEIGHT_SHA = "ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e"
WEIGHT_URL = f"https://openaipublic.azureedge.net/main/whisper/models/{WEIGHT_SHA}/base.pt"


def weight_ready(directory, full=False):
    path = directory / "base.pt"
    if not path.is_file() or not 100_000_000 < path.stat().st_size < 200_000_000:
        return False
    return not full or digest(path) == WEIGHT_SHA


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def prepare_weights(directory):
    if weight_ready(directory, full=True):
        print("Whisper base đã có trọng số hợp lệ.")
        return
    directory.mkdir(parents=True, exist_ok=True)
    temporary = directory / (uuid.uuid4().hex + ".part")
    try:
        print("Đang tải Whisper base từ nguồn chính thức…", flush=True)
        with urllib.request.urlopen(
            WEIGHT_URL, context=ssl.create_default_context(cafile=certifi.where()), timeout=30
        ) as response:
            with temporary.open("wb") as target:
                size = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > 200_000_000:
                        raise ValueError("Trọng số vượt kích thước dự kiến.")
                    target.write(chunk)
        if digest(temporary) != WEIGHT_SHA:
            raise ValueError("SHA-256 của trọng số không khớp.")
        temporary.replace(directory / "base.pt")
        print("Đã chuẩn bị Whisper base.")
    finally:
        temporary.unlink(missing_ok=True)
