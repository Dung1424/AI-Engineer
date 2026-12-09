"""Cosine trên vector đã chuẩn hóa; gộp nhiều đoạn về một tài liệu."""

import numpy as np

from semantic_search.domain.errors import AppError


def normalize(vector, dimension=None):
    values = np.asarray(vector, dtype=np.float32)
    if values.ndim != 1 or (dimension and len(values) != dimension):
        raise AppError("invalid_vector", "Chiều vector không khớp model.", 503)
    norm = float(np.linalg.norm(values))
    if not np.isfinite(values).all() or not np.isfinite(norm) or norm < 1e-8:
        raise AppError("invalid_vector", "Model trả về vector không hợp lệ.", 503)
    return values / norm


def rank(query, entries, top_k, min_score, excluded_id=None):
    query = normalize(query)
    best = {}
    for entry in entries:
        if entry["asset_id"] == excluded_id:
            continue
        vector = normalize(entry["vector"], len(query))
        score = float(np.clip(np.dot(query, vector), -1, 1))
        if score < min_score:
            continue
        previous = best.get(entry["asset_id"])
        if previous is None or score > previous["score"]:
            best[entry["asset_id"]] = {**entry, "score": score}
    ordered = sorted(best.values(), key=lambda item: (-item["score"], item["asset_id"]))[:top_k]
    return [{key: value for key, value in item.items() if key != "vector"} for item in ordered]
