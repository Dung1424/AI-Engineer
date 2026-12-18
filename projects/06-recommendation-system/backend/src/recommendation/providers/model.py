"""Fit offline bằng pandas/scikit-learn (hỗ trợ 1.000+ bài với .npz nén + SHA-256); serving chỉ đọc ma trận đã xác minh."""

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from recommendation.providers.dataset import RECIPE, canonical_json


@dataclass
class RecommendationModel:
    ids: list
    content: np.ndarray
    collaborative: np.ndarray
    cooccurrence: np.ndarray
    counts: np.ndarray
    fingerprint: str
    training_users: int
    training_events: int
    cutoff: str
    live_events_included: int = 0

    @property
    def popularity(self):
        return self.counts / max(1, self.counts.max())


def compute_model_fingerprint(dataset, extra_items=None, extra_events=None) -> str:
    if not extra_items and not extra_events:
        return dataset.fingerprint
    items = list(dataset.items) + list(extra_items or [])
    base_source = dataset.training.assign(
        occurred_at=dataset.training["occurred_at"].astype(str)
    ).to_dict("records")
    # Tóm gọn signature cho extra_items và extra_events để nhanh ngay cả khi có 1.000+ bài và 15.000+ sự kiện.
    item_sig = [(it["id"], it["title"], it["category"], it["tags"]) for it in items]
    event_sig = sorted(
        (ev["user_id"], ev["item_id"], ev["event_type"]) for ev in (extra_events or [])
    )
    return hashlib.sha256(
        canonical_json(
            {
                "recipe": RECIPE,
                "items": item_sig,
                "training_count": len(base_source),
                "base_fp": dataset.fingerprint,
                "live_events": event_sig,
                "cutoff": dataset.metadata["cutoff"],
            }
        ).encode()
    ).hexdigest()


def fit_model(dataset, extra_items=None, extra_events=None):
    all_items = list(dataset.items) + list(extra_items or [])
    ids = [item["id"] for item in all_items]
    features = [
        " ".join(
            [item["title"], item["description"], item["category_label"], " ".join(item["tags"] * 3)]
        )
        for item in all_items
    ]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", sublinear_tf=True)
    content = np.clip(cosine_similarity(vectorizer.fit_transform(features)), 0, 1).astype(
        np.float32
    )
    # Bảo đảm đường chéo bằng đúng 1.0 và đối xứng chính xác sau float32.
    content = ((content + content.T) * 0.5).astype(np.float32)
    np.fill_diagonal(content, 1.0)

    events = dataset.training[["user_id", "item_id", "event_type"]].copy()
    id_set = set(ids)
    valid_live = [ev for ev in (extra_events or []) if ev.get("item_id") in id_set]
    if valid_live:
        events = pd.concat([events, pd.DataFrame(valid_live)], ignore_index=True)

    events["weight"] = events["event_type"].map({"view": 1.0, "like": 4.0})
    user_items = events.pivot_table(
        index="user_id", columns="item_id", values="weight", aggfunc="max", fill_value=0.0
    ).reindex(columns=ids, fill_value=0.0)
    values = user_items.to_numpy(dtype=np.float32)
    observed = (values > 0).astype(np.float32)
    cooccurrence = (observed.T @ observed).astype(np.float32)
    counts = observed.sum(axis=0).astype(np.float32)
    collaborative = np.clip(cosine_similarity(values.T), 0, 1).astype(np.float32)
    collaborative *= cooccurrence / (cooccurrence + 3.0)
    collaborative[cooccurrence < 2] = 0.0
    collaborative = ((collaborative + collaborative.T) * 0.5).astype(np.float32)
    np.fill_diagonal(collaborative, 0.0)
    fingerprint = compute_model_fingerprint(
        dataset, extra_items=extra_items, extra_events=valid_live
    )
    return RecommendationModel(
        ids,
        content,
        collaborative,
        cooccurrence,
        counts,
        fingerprint,
        len(user_items),
        len(events),
        dataset.metadata["cutoff"],
        live_events_included=len(valid_live),
    )


def _sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def save_model(model, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    use_binary = len(model.ids) > 100
    if use_binary:
        npz_path = path.with_suffix(".npz")
        tmp_npz = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=path.parent, prefix=".model-", suffix=".npz", delete=False
            ) as out_npz:
                tmp_npz = out_npz.name
            np.savez_compressed(
                tmp_npz,
                content=model.content.astype(np.float32),
                collaborative=model.collaborative.astype(np.float32),
                cooccurrence=model.cooccurrence.astype(np.float32),
                counts=model.counts.astype(np.float32),
            )
            os.replace(tmp_npz, npz_path)
            tmp_npz = None
        finally:
            if tmp_npz and os.path.exists(tmp_npz):
                os.unlink(tmp_npz)
        payload = {
            "recipe": RECIPE,
            "storage": "npz_v1",
            "npz_file": npz_path.name,
            "npz_sha256": _sha256_file(npz_path),
            "ids": model.ids,
            "fingerprint": model.fingerprint,
            "training_users": model.training_users,
            "training_events": model.training_events,
            "cutoff": model.cutoff,
            "live_events_included": model.live_events_included,
        }
    else:
        payload = {
            "recipe": RECIPE,
            "ids": model.ids,
            "fingerprint": model.fingerprint,
            "content": model.content.tolist(),
            "collaborative": model.collaborative.tolist(),
            "cooccurrence": model.cooccurrence.tolist(),
            "counts": model.counts.tolist(),
            "training_users": model.training_users,
            "training_events": model.training_events,
            "cutoff": model.cutoff,
            "live_events_included": model.live_events_included,
        }

    envelope = {
        "sha256": hashlib.sha256(canonical_json(payload).encode()).hexdigest(),
        "payload": payload,
    }
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=".model-", delete=False
        ) as output:
            temporary = output.name
            output.write(canonical_json(envelope))
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def load_model(path, dataset, extra_items=None, expected_fingerprint=None):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Artifact vượt giới hạn local.")
    envelope = json.loads(path.read_text())
    payload = envelope["payload"]
    if hashlib.sha256(canonical_json(payload).encode()).hexdigest() != envelope["sha256"]:
        raise ValueError("Checksum artifact không khớp.")
    all_items = list(dataset.items) + list(extra_items or [])
    ids = [item["id"] for item in all_items]
    target_fp = expected_fingerprint or dataset.fingerprint
    if payload["recipe"] != RECIPE or payload["ids"] != ids:
        raise ValueError("Artifact chưa khớp dữ liệu hoặc recipe hiện tại.")
    if (
        expected_fingerprint is None
        and not extra_items
        and payload.get("live_events_included", 0) == 0
    ):
        if payload["fingerprint"] != target_fp:
            raise ValueError("Artifact chưa khớp fingerprint dữ liệu hiện tại.")
    elif expected_fingerprint is not None and payload["fingerprint"] != expected_fingerprint:
        raise ValueError("Artifact chưa khớp fingerprint dữ liệu hiện tại.")

    if payload.get("storage") == "npz_v1":
        npz_path = path.parent / payload["npz_file"]
        if not npz_path.exists() or _sha256_file(npz_path) != payload["npz_sha256"]:
            raise ValueError("Checksum file ma trận .npz không khớp.")
        with np.load(npz_path, allow_pickle=False) as archive:
            matrices = [
                np.asarray(archive[name], dtype=np.float32)
                for name in ("content", "collaborative", "cooccurrence")
            ]
            counts = np.asarray(archive["counts"], dtype=np.float32)
    else:
        matrices = [
            np.asarray(payload[name], dtype=float)
            for name in ("content", "collaborative", "cooccurrence")
        ]
        counts = np.asarray(payload["counts"], dtype=float)

    n = len(ids)
    for matrix in matrices:
        if matrix.shape != (n, n) or not np.isfinite(matrix).all() or (matrix < 0).any():
            raise ValueError("Ma trận không hợp lệ.")
        if not np.allclose(matrix, matrix.T, atol=1e-5):
            raise ValueError("Ma trận tương đồng cần đối xứng.")
        matrix.setflags(write=False)
    if (matrices[0] > 1 + 1e-5).any() or (matrices[1] > 1 + 1e-5).any():
        raise ValueError("Điểm tương đồng vượt miền giá trị.")
    if counts.shape != (n,) or not np.isfinite(counts).all() or (counts < 0).any():
        raise ValueError("Bộ đếm không hợp lệ.")
    if not np.allclose(np.diag(matrices[0]), 1, atol=1e-5) or not np.allclose(
        np.diag(matrices[1]), 0, atol=1e-5
    ):
        raise ValueError("Đường chéo không khớp recipe.")
    counts.setflags(write=False)
    return RecommendationModel(
        ids,
        *matrices,
        counts,
        payload["fingerprint"],
        int(payload["training_users"]),
        int(payload["training_events"]),
        payload["cutoff"],
        live_events_included=int(payload.get("live_events_included", 0)),
    )
