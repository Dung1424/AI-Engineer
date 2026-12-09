"""Đọc catalog và chia cộng đồng mẫu tại một mốc thời gian toàn cục."""

import hashlib
import json
from dataclasses import dataclass

import pandas as pd

RECIPE = "tfidf-word12-tags3-itemcos-maxfeedback-shrink3-v1"


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@dataclass
class Dataset:
    items: list
    training: pd.DataFrame
    future: pd.DataFrame
    metadata: dict
    fingerprint: str


def load_dataset(directory):
    items = json.loads((directory / "catalog.json").read_text())
    metadata = json.loads((directory / "dataset.json").read_text())
    ids = [item["id"] for item in items]
    if not ids or len(set(ids)) != len(ids) or len(ids) > 100:
        raise ValueError("Catalog cần ID duy nhất, tối đa 100 tài nguyên ở bản local.")
    for item in items:
        for key in ("title", "description", "body", "category", "category_label", "level"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise ValueError("Metadata tài nguyên thiếu nội dung.")
        if not item["tags"] or not all(isinstance(tag, str) for tag in item["tags"]):
            raise ValueError("Nhãn tài nguyên không hợp lệ.")
    events = pd.read_csv(directory / "community_events.csv", dtype=str, keep_default_na=False)
    if not set(events["item_id"]).issubset(ids) or not set(events["event_type"]).issubset(
        {"view", "like"}
    ):
        raise ValueError("Tương tác tham chiếu tài nguyên hoặc sự kiện chưa hỗ trợ.")
    if (events["user_id"].str.len() == 0).any():
        raise ValueError("Thiếu mã hồ sơ mẫu.")
    events["occurred_at"] = pd.to_datetime(events["occurred_at"], utc=True, errors="raise")
    cutoff = pd.Timestamp(metadata["cutoff"])
    if cutoff.tzinfo is None or metadata.get("synthetic") is not True:
        raise ValueError("Dataset này phải có mốc UTC và nhãn dữ liệu mô phỏng.")
    events = events.sort_values(["occurred_at", "user_id", "item_id"], kind="stable")
    training = events[events["occurred_at"] < cutoff].copy()
    future = events[events["occurred_at"] >= cutoff].copy()
    if training.empty:
        raise ValueError("Chưa có dữ liệu trước mốc huấn luyện.")
    source = training.assign(occurred_at=training["occurred_at"].astype(str)).to_dict("records")
    fingerprint = hashlib.sha256(
        canonical_json(
            {
                "recipe": RECIPE,
                "items": items,
                "training": source,
                "cutoff": metadata["cutoff"],
            }
        ).encode()
    ).hexdigest()
    return Dataset(items, training, future, metadata, fingerprint)
