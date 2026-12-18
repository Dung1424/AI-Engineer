"""Điều phối nghiệp vụ gợi ý, Exposure Logging, Item-to-Item, Policy động, Catalog CRUD và Retrain hot-swap."""

import logging
import threading
import time

from recommendation.domain.errors import AppError
from recommendation.domain.profile import PRESETS
from recommendation.domain.ranking import recommend, similar_items
from recommendation.providers.model import fit_model, load_model, save_model


class RecommendationService:
    def __init__(self, repository, dataset, model_path):
        self.repository = repository
        self.dataset = dataset
        self.model_path = model_path
        self._lock = threading.RLock()
        self.items = list(dataset.items)
        self.by_id = {item["id"]: item for item in self.items}
        self.model = None
        self._load_initial_state()

    def _load_initial_state(self):
        try:
            custom = self.repository.list_custom_items()
        except Exception:
            custom = []
        self.items = list(self.dataset.items) + custom
        self.by_id = {item["id"]: item for item in self.items}
        try:
            self.model = load_model(self.model_path, self.dataset, extra_items=custom)
        except (OSError, ValueError, KeyError, TypeError):
            self.model = None
            logging.getLogger("recommendation.model").warning("model_unavailable")

    def model_status(self):
        with self._lock:
            model = self.model
            return {
                "ready": model is not None,
                "fingerprint": model.fingerprint if model else self.dataset.fingerprint,
                "synthetic": True,
                "cutoff": self.dataset.metadata["cutoff"],
                "training_users": model.training_users if model else 0,
                "training_events": model.training_events if model else 0,
                "live_events_included": model.live_events_included if model else 0,
                "cold_items": int((model.counts == 0).sum()) if model else 0,
                "total_items": len(self.items),
            }

    def workspace(self, owner, actor=None):
        with self._lock:
            catalog = list(self.items)
        payload = {
            "catalog": catalog,
            "profile": self.repository.snapshot(owner),
            "model": self.model_status(),
            "policy": self.repository.get_policy(),
        }
        if actor is not None:
            payload["user"] = {k: v for k, v in actor.items() if k != "csrf_token"}
            if actor.get("role") == "admin":
                payload["analytics"] = self.repository.analytics_summary()
        return payload

    def feedback(self, owner, data):
        with self._lock:
            by_id = dict(self.by_id)
            valid_categories = {item["category"] for item in self.items}
        if data.item_id is not None and data.item_id not in by_id:
            raise AppError("not_found", "Tài nguyên không tồn tại trong catalog.", 404)
        if data.action == "onboarding":
            bad = [c for c in (data.categories or []) if c not in valid_categories]
            if bad:
                raise AppError("invalid_category", "Chủ đề khởi tạo chưa được hỗ trợ.", 422)
            changes = []
        elif data.action == "preset":
            changes = PRESETS[data.preset_id]
        elif data.action == "reset":
            changes = []
        else:
            changes = [{"item_id": data.item_id, "operation": data.action, "value": data.value}]
        return self.repository.mutate(owner, data, changes)

    def recommendations(self, owner, data, request_id: str = ""):
        with self._lock:
            model = self.model
            items = list(self.items)
        if model is None:
            raise AppError(
                "model_unavailable",
                "Chạy recommendation build-model hoặc Retrain trong Admin Studio.",
                503,
            )
        if data.category and data.category not in {item["category"] for item in items}:
            raise AppError("invalid_category", "Chủ đề lọc chưa được hỗ trợ.", 422)
        profile = self.repository.snapshot(owner)
        if profile["revision"] != data.revision:
            raise AppError("revision_conflict", "Hồ sơ đã đổi. Tải lại để lấy gợi ý mới.", 409)
        policy = self.repository.get_policy()
        started = time.perf_counter()
        result = recommend(
            model,
            items,
            profile["states"],
            data.mode,
            data.category,
            data.exclude_seen,
            data.top_k,
            preferred_categories=profile.get("preferred_categories", []),
            policy=policy,
            diversity_lambda=data.diversity_lambda,
        )
        self.repository.confirm_revision(owner, profile["revision"])
        if request_id and result["results"]:
            self.repository.log_impressions(
                owner, request_id, data.mode, result["effective_mode"], result["results"]
            )
        return {
            **result,
            "revision": profile["revision"],
            "fingerprint": model.fingerprint,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }

    def similar(self, item_id: str, top_k: int = 4):
        with self._lock:
            model = self.model
            items = list(self.items)
            by_id = dict(self.by_id)
        if item_id not in by_id:
            raise AppError("not_found", "Tài nguyên không tồn tại trong catalog.", 404)
        if model is None:
            return {"source_id": item_id, "items": []}
        return {"source_id": item_id, "items": similar_items(model, items, item_id, top_k=top_k)}

    def analytics(self):
        return self.repository.analytics_summary()

    def update_policy(self, data, actor_email: str):
        return self.repository.update_policy(data.model_dump(), updated_by=actor_email)

    def _extra_seed_events(self) -> list:
        seed_csv = self.model_path.parent / "seeded_community_events.csv"
        if not seed_csv.exists():
            return []
        import csv

        rows = []
        with open(seed_csv, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if (
                    row.get("user_id")
                    and row.get("item_id")
                    and row.get("event_type") in {"view", "like"}
                ):
                    rows.append(
                        {
                            "user_id": row["user_id"],
                            "item_id": row["item_id"],
                            "event_type": row["event_type"],
                        }
                    )
        return rows

    def retrain(self, include_live_interactions: bool = True):
        started = time.perf_counter()
        custom = self.repository.list_custom_items()
        extra_events = self._extra_seed_events()
        if include_live_interactions:
            extra_events = extra_events + self.repository.export_live_interactions()
        new_model = fit_model(self.dataset, extra_items=custom, extra_events=extra_events)
        save_model(new_model, self.model_path)
        verified = load_model(
            self.model_path,
            self.dataset,
            extra_items=custom,
            expected_fingerprint=new_model.fingerprint,
        )
        with self._lock:
            self.items = list(self.dataset.items) + custom
            self.by_id = {item["id"]: item for item in self.items}
            self.model = verified
        return {
            "model": self.model_status(),
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }

    def create_catalog_item(self, data, actor_email: str):
        with self._lock:
            if data.id in self.by_id:
                raise AppError("item_exists", "Mã tài nguyên đã tồn tại trong catalog.", 409)
            if len(self.items) >= 2000:
                raise AppError("catalog_limit", "Bản local giới hạn tối đa 2.000 tài nguyên.", 409)
        created = self.repository.add_custom_item(data.model_dump(), created_by=actor_email)
        retrained = self.retrain(include_live_interactions=True)
        return {"item": created, "model": retrained["model"]}

    def delete_catalog_item(self, item_id: str):
        base_ids = {item["id"] for item in self.dataset.items}
        if item_id in base_ids:
            raise AppError("protected_item", "Không thể xóa tài nguyên gốc của bộ mẫu.", 400)
        removed = self.repository.delete_custom_item(item_id)
        if not removed:
            raise AppError("not_found", "Không tìm thấy tài nguyên tùy chỉnh cần xóa.", 404)
        retrained = self.retrain(include_live_interactions=True)
        return {"deleted": item_id, "model": retrained["model"]}
