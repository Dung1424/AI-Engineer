import logging
import time

from recommendation.domain.errors import AppError
from recommendation.domain.profile import PRESETS
from recommendation.domain.ranking import recommend
from recommendation.providers.model import load_model


class RecommendationService:
    def __init__(self, repository, dataset, model_path):
        self.repository, self.dataset = repository, dataset
        self.by_id = {item["id"]: item for item in dataset.items}
        try:
            self.model = load_model(model_path, dataset)
        except (OSError, ValueError, KeyError, TypeError):
            self.model = None
            logging.getLogger("recommendation.model").warning("model_unavailable")

    def model_status(self):
        return {
            "ready": self.model is not None,
            "fingerprint": self.dataset.fingerprint,
            "synthetic": True,
            "cutoff": self.dataset.metadata["cutoff"],
            "training_users": self.model.training_users if self.model else 0,
            "training_events": self.model.training_events if self.model else 0,
            "cold_items": int((self.model.counts == 0).sum()) if self.model else 0,
        }

    def workspace(self, owner):
        return {
            "catalog": self.dataset.items,
            "profile": self.repository.snapshot(owner),
            "model": self.model_status(),
        }

    def feedback(self, owner, data):
        if data.item_id is not None and data.item_id not in self.by_id:
            raise AppError("not_found", "Tài nguyên không tồn tại trong catalog.", 404)
        if data.action == "preset":
            changes = PRESETS[data.preset_id]
        elif data.action == "reset":
            changes = []
        else:
            changes = [{"item_id": data.item_id, "operation": data.action, "value": data.value}]
        return self.repository.mutate(owner, data, changes)

    def recommendations(self, owner, data):
        if self.model is None:
            raise AppError(
                "model_unavailable", "Chạy recommendation build-model rồi khởi động lại API.", 503
            )
        if data.category and data.category not in {item["category"] for item in self.dataset.items}:
            raise AppError("invalid_category", "Chủ đề lọc chưa được hỗ trợ.", 422)
        profile = self.repository.snapshot(owner)
        if profile["revision"] != data.revision:
            raise AppError("revision_conflict", "Hồ sơ đã đổi. Tải lại để lấy gợi ý mới.", 409)
        started = time.perf_counter()
        result = recommend(
            self.model,
            self.dataset.items,
            profile["states"],
            data.mode,
            data.category,
            data.exclude_seen,
            data.top_k,
        )
        self.repository.confirm_revision(owner, profile["revision"])
        return {
            **result,
            "revision": profile["revision"],
            "fingerprint": self.model.fingerprint,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }
