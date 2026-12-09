import hashlib


def file_sha256(path):
    """Đọc theo khối để không nạp toàn bộ model nặng chỉ để tính fingerprint."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
