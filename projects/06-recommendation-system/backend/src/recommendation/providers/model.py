"""Fit offline bằng pandas/scikit-learn; serving chỉ đọc ma trận đã xác minh."""

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass

import numpy as np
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

    @property
    def popularity(self):
        return self.counts / max(1, self.counts.max())


def fit_model(dataset):
    ids = [item["id"] for item in dataset.items]
    features = [
        " ".join(
            [item["title"], item["description"], item["category_label"], " ".join(item["tags"] * 3)]
        )
        for item in dataset.items
    ]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", sublinear_tf=True)
    content = np.clip(cosine_similarity(vectorizer.fit_transform(features)), 0, 1)
    events = dataset.training.copy()
    events["weight"] = events["event_type"].map({"view": 1.0, "like": 4.0})
    user_items = events.pivot_table(
        index="user_id", columns="item_id", values="weight", aggfunc="max", fill_value=0.0
    ).reindex(columns=ids, fill_value=0.0)
    values = user_items.to_numpy(dtype=float)
    observed = (values > 0).astype(float)
    cooccurrence = observed.T @ observed
    counts = observed.sum(axis=0)
    collaborative = np.clip(cosine_similarity(values.T), 0, 1)
    collaborative *= cooccurrence / (cooccurrence + 3.0)
    collaborative[cooccurrence < 2] = 0.0
    np.fill_diagonal(collaborative, 0.0)
    return RecommendationModel(
        ids,
        content,
        collaborative,
        cooccurrence,
        counts,
        dataset.fingerprint,
        len(user_items),
        len(events),
        dataset.metadata["cutoff"],
    )


def save_model(model, path):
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
    }
    envelope = {
        "sha256": hashlib.sha256(canonical_json(payload).encode()).hexdigest(),
        "payload": payload,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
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


def load_model(path, dataset):
    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("Artifact vượt giới hạn local.")
    envelope = json.loads(path.read_text())
    payload = envelope["payload"]
    if hashlib.sha256(canonical_json(payload).encode()).hexdigest() != envelope["sha256"]:
        raise ValueError("Checksum artifact không khớp.")
    ids = [item["id"] for item in dataset.items]
    if (
        payload["recipe"] != RECIPE
        or payload["fingerprint"] != dataset.fingerprint
        or payload["ids"] != ids
    ):
        raise ValueError("Artifact chưa khớp dữ liệu hoặc recipe hiện tại.")
    matrices = [
        np.asarray(payload[name], dtype=float)
        for name in ("content", "collaborative", "cooccurrence")
    ]
    counts = np.asarray(payload["counts"], dtype=float)
    n = len(ids)
    for matrix in matrices:
        if matrix.shape != (n, n) or not np.isfinite(matrix).all() or (matrix < 0).any():
            raise ValueError("Ma trận không hợp lệ.")
        if not np.allclose(matrix, matrix.T):
            raise ValueError("Ma trận tương đồng cần đối xứng.")
        matrix.setflags(write=False)
    if (matrices[0] > 1 + 1e-8).any() or (matrices[1] > 1 + 1e-8).any():
        raise ValueError("Điểm tương đồng vượt miền giá trị.")
    if counts.shape != (n,) or not np.isfinite(counts).all() or (counts < 0).any():
        raise ValueError("Bộ đếm không hợp lệ.")
    if not np.allclose(np.diag(matrices[0]), 1) or not np.allclose(np.diag(matrices[1]), 0):
        raise ValueError("Đường chéo không khớp recipe.")
    counts.setflags(write=False)
    return RecommendationModel(
        ids,
        *matrices,
        counts,
        dataset.fingerprint,
        int(payload["training_users"]),
        int(payload["training_events"]),
        payload["cutoff"],
    )
