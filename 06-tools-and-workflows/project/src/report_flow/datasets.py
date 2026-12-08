"""Snapshot từ catalog; không nhận đường dẫn file tùy ý từ model/request."""

import hashlib
from report_flow.config import DATA_DIR, DATASETS, MAX_BYTES
from report_flow.errors import PermanentToolError


def snapshot_dataset(dataset_id):
    if dataset_id not in DATASETS:
        raise PermanentToolError("Dataset không thuộc catalog.")
    content = (DATA_DIR / DATASETS[dataset_id]).read_bytes()
    if len(content) > MAX_BYTES:
        raise PermanentToolError("Dataset vượt giới hạn byte.")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PermanentToolError("Dataset cần UTF-8.") from exc
    return {
        "dataset_id": dataset_id,
        "sha256": hashlib.sha256(content).hexdigest(),
        "csv_text": text,
    }
