"""Lưu trữ hồ sơ sở thích, Onboarding, Policy động, Exposure Telemetry và Catalog CRUD."""

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import delete, func, select

from recommendation.database import write_transaction
from recommendation.domain.errors import AppError
from recommendation.domain.profile import apply_change
from recommendation.providers.dataset import canonical_json
from recommendation.repositories.models import (
    CustomCatalogItem,
    FeedbackEvent,
    ItemState,
    Profile,
    RecommendationImpression,
    RecommendationPolicy,
)

DEFAULT_POLICY = {
    "content_weight": 0.60,
    "collaborative_weight": 0.30,
    "popular_weight": 0.10,
    "diversity_lambda": 0.78,
    "negative_penalty": 0.35,
    "cold_item_boost": 0.08,
    "recency_half_life_days": 14.0,
    "updated_at": "",
    "updated_by": "",
}


def _policy_dict(row) -> dict:
    if row is None:
        return dict(DEFAULT_POLICY)
    return {
        "content_weight": float(row.content_weight),
        "collaborative_weight": float(row.collaborative_weight),
        "popular_weight": float(row.popular_weight),
        "diversity_lambda": float(row.diversity_lambda),
        "negative_penalty": float(row.negative_penalty),
        "cold_item_boost": float(row.cold_item_boost),
        "recency_half_life_days": float(row.recency_half_life_days),
        "updated_at": row.updated_at or "",
        "updated_by": row.updated_by or "",
    }


def _custom_item_dict(row: CustomCatalogItem) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "description": row.description,
        "body": row.body,
        "category": row.category,
        "category_label": row.category_label,
        "tags": json.loads(row.tags_json or "[]"),
        "minutes": int(row.minutes),
        "level": row.level,
        "custom": True,
        "created_by": row.created_by,
        "created_at": row.created_at,
    }


class ProfileRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    def profile(session, owner):
        profile = session.get(Profile, owner)
        if profile is None:
            profile = Profile(owner_id=owner, revision=0, preferred_categories_json="[]")
            session.add(profile)
            session.flush()
        return profile

    @staticmethod
    def check_revision(profile, expected):
        if profile.revision != expected:
            raise AppError(
                "revision_conflict", "Hồ sơ đã thay đổi. Tải lại trước khi thao tác tiếp.", 409
            )

    def snapshot(self, owner):
        with write_transaction(self.session_factory) as session:
            profile = self.profile(session, owner)
            states = session.scalars(select(ItemState).where(ItemState.owner_id == owner)).all()
            events = session.scalars(
                select(FeedbackEvent)
                .where(FeedbackEvent.owner_id == owner)
                .order_by(FeedbackEvent.id.desc())
                .limit(40)
            ).all()
            preferred = json.loads(profile.preferred_categories_json or "[]")
            return {
                "revision": profile.revision,
                "preferred_categories": preferred,
                "states": [
                    {
                        "item_id": state.item_id,
                        "views": state.views,
                        "liked": state.liked,
                        "hidden": state.hidden,
                        "updated_at": state.updated_at or "",
                    }
                    for state in states
                ],
                "history": [
                    {
                        "id": event.id,
                        "action": event.action,
                        "details": json.loads(event.details),
                        "revision": event.applied_revision,
                        "created_at": event.created_at,
                    }
                    for event in events
                ],
            }

    def mutate(self, owner, command, changes):
        payload = command.model_dump(exclude={"revision", "request_id"})
        digest = hashlib.sha256(canonical_json(payload).encode()).hexdigest()
        now_iso = datetime.now(timezone.utc).isoformat()
        with write_transaction(self.session_factory) as session:
            profile = self.profile(session, owner)
            prior = session.scalar(
                select(FeedbackEvent).where(
                    FeedbackEvent.owner_id == owner, FeedbackEvent.request_id == command.request_id
                )
            )
            if prior:
                if prior.payload_hash != digest:
                    raise AppError(
                        "idempotency_conflict", "Mã yêu cầu đã dùng cho nội dung khác.", 409
                    )
                return {
                    "revision": profile.revision,
                    "applied_revision": prior.applied_revision,
                    "duplicate": True,
                }
            self.check_revision(profile, command.revision)
            count = session.scalar(
                select(func.count())
                .select_from(FeedbackEvent)
                .where(FeedbackEvent.owner_id == owner)
            )
            if count >= 1000:
                raise AppError("event_limit", "Phiên đạt giới hạn 1.000 thao tác.", 409)
            changed = False
            if command.action == "reset":
                result = session.execute(delete(ItemState).where(ItemState.owner_id == owner))
                prev_pref = json.loads(profile.preferred_categories_json or "[]")
                if prev_pref:
                    profile.preferred_categories_json = "[]"
                    changed = True
                changed = changed or (result.rowcount > 0)
            elif command.action == "onboarding":
                next_pref = sorted(dict.fromkeys(command.categories or []))
                prev_pref = json.loads(profile.preferred_categories_json or "[]")
                if next_pref != prev_pref:
                    profile.preferred_categories_json = json.dumps(next_pref, ensure_ascii=False)
                    changed = True
            else:
                for change in changes:
                    key = (owner, change["item_id"])
                    row = session.get(ItemState, key)
                    state = (
                        {"views": row.views, "liked": row.liked, "hidden": row.hidden}
                        if row
                        else {"views": 0, "liked": False, "hidden": False}
                    )
                    updated = apply_change(state, change)
                    if updated != state:
                        if row is None:
                            row = ItemState(
                                owner_id=owner,
                                item_id=change["item_id"],
                                updated_at=now_iso,
                                **updated,
                            )
                            session.add(row)
                        else:
                            for name, value in updated.items():
                                setattr(row, name, value)
                            row.updated_at = now_iso
                        changed = True
                # Quy chiếu ngược về lần hiển thị gần nhất (Exposure Attribution cho Online CTR).
                if command.action in {"view", "like", "hide"} and command.item_id:
                    last_imp = session.scalar(
                        select(RecommendationImpression)
                        .where(
                            RecommendationImpression.owner_id == owner,
                            RecommendationImpression.item_id == command.item_id,
                        )
                        .order_by(RecommendationImpression.id.desc())
                        .limit(1)
                    )
                    if last_imp is not None:
                        if command.action == "view":
                            last_imp.clicked = True
                        elif command.action == "like" and command.value:
                            last_imp.liked = True
                        elif command.action == "hide" and command.value:
                            last_imp.hidden = True
            if changed:
                profile.revision += 1
            session.add(
                FeedbackEvent(
                    owner_id=owner,
                    request_id=command.request_id,
                    payload_hash=digest,
                    action=command.action,
                    details=canonical_json(payload),
                    applied_revision=profile.revision,
                    created_at=now_iso,
                )
            )
            return {
                "revision": profile.revision,
                "applied_revision": profile.revision,
                "duplicate": False,
                "changed": changed,
            }

    def confirm_revision(self, owner, expected):
        with self.session_factory() as session:
            profile = session.get(Profile, owner)
            if profile is None or profile.revision != expected:
                raise AppError("revision_conflict", "Hồ sơ đổi trong lúc tính. Lấy gợi ý mới.", 409)

    def get_policy(self) -> dict:
        with self.session_factory() as session:
            return _policy_dict(session.get(RecommendationPolicy, "default"))

    def update_policy(self, values: dict, updated_by: str) -> dict:
        now_iso = datetime.now(timezone.utc).isoformat()
        with write_transaction(self.session_factory) as session:
            row = session.get(RecommendationPolicy, "default")
            if row is None:
                row = RecommendationPolicy(id="default")
                session.add(row)
            for key in (
                "content_weight",
                "collaborative_weight",
                "popular_weight",
                "diversity_lambda",
                "negative_penalty",
                "cold_item_boost",
                "recency_half_life_days",
            ):
                if key in values and values[key] is not None:
                    setattr(row, key, float(values[key]))
            row.updated_at = now_iso
            row.updated_by = updated_by
            session.flush()
            return _policy_dict(row)

    def log_impressions(self, owner: str, request_id: str, mode: str, effective_mode: str, items):
        if not items:
            return
        now_iso = datetime.now(timezone.utc).isoformat()
        with write_transaction(self.session_factory) as session:
            for item in items:
                session.add(
                    RecommendationImpression(
                        owner_id=owner,
                        request_id=request_id,
                        item_id=item["item_id"],
                        rank=int(item["rank"]),
                        mode=mode,
                        effective_mode=effective_mode,
                        score=float(item["score"]),
                        is_cold_item=bool(item.get("is_cold_item", False)),
                        created_at=now_iso,
                    )
                )

    def analytics_summary(self) -> dict:
        with self.session_factory() as session:
            rows = session.scalars(select(RecommendationImpression)).all()
            total = len(rows)
            if total == 0:
                return {
                    "impressions": 0,
                    "clicks": 0,
                    "likes": 0,
                    "hides": 0,
                    "ctr": 0.0,
                    "like_rate": 0.0,
                    "hide_rate": 0.0,
                    "cold_impressions": 0,
                    "cold_ctr": 0.0,
                    "avg_click_rank": 0.0,
                    "by_mode": {},
                }
            clicks = sum(1 for r in rows if r.clicked)
            likes = sum(1 for r in rows if r.liked)
            hides = sum(1 for r in rows if r.hidden)
            cold_rows = [r for r in rows if r.is_cold_item]
            cold_clicks = sum(1 for r in cold_rows if r.clicked or r.liked)
            clicked_ranks = [r.rank for r in rows if r.clicked or r.liked]
            by_mode = {}
            for row in rows:
                bucket = by_mode.setdefault(
                    row.effective_mode, {"impressions": 0, "clicks": 0, "likes": 0, "hides": 0}
                )
                bucket["impressions"] += 1
                bucket["clicks"] += int(row.clicked)
                bucket["likes"] += int(row.liked)
                bucket["hides"] += int(row.hidden)
            for bucket in by_mode.values():
                imp = max(1, bucket["impressions"])
                bucket["ctr"] = round(bucket["clicks"] / imp, 4)
            return {
                "impressions": total,
                "clicks": clicks,
                "likes": likes,
                "hides": hides,
                "ctr": round(clicks / total, 4),
                "like_rate": round(likes / total, 4),
                "hide_rate": round(hides / total, 4),
                "cold_impressions": len(cold_rows),
                "cold_ctr": round(cold_clicks / len(cold_rows), 4) if cold_rows else 0.0,
                "avg_click_rank": round(sum(clicked_ranks) / len(clicked_ranks), 2)
                if clicked_ranks
                else 0.0,
                "by_mode": by_mode,
            }

    def list_custom_items(self) -> list:
        with self.session_factory() as session:
            rows = session.scalars(
                select(CustomCatalogItem).order_by(CustomCatalogItem.created_at.asc())
            ).all()
            return [_custom_item_dict(row) for row in rows]

    def add_custom_item(self, item: dict, created_by: str) -> dict:
        now_iso = datetime.now(timezone.utc).isoformat()
        with write_transaction(self.session_factory) as session:
            if session.get(CustomCatalogItem, item["id"]) is not None:
                raise AppError("item_exists", "Mã tài nguyên này đã tồn tại.", 409)
            row = CustomCatalogItem(
                id=item["id"],
                title=item["title"],
                description=item["description"],
                body=item["body"],
                category=item["category"],
                category_label=item["category_label"],
                tags_json=json.dumps(item["tags"], ensure_ascii=False),
                minutes=int(item["minutes"]),
                level=item["level"],
                created_by=created_by,
                created_at=now_iso,
            )
            session.add(row)
            session.flush()
            return _custom_item_dict(row)

    def delete_custom_item(self, item_id: str) -> bool:
        with write_transaction(self.session_factory) as session:
            row = session.get(CustomCatalogItem, item_id)
            if row is None:
                return False
            session.delete(row)
            return True

    def export_live_interactions(self) -> list:
        """Xuất tương tác thực (xem/thích không bị ẩn) từ mọi tài khoản để Admin retrain vòng lặp."""
        with self.session_factory() as session:
            rows = session.scalars(select(ItemState)).all()
            exported = []
            for row in rows:
                if row.hidden:
                    continue
                if row.liked:
                    exported.append(
                        {
                            "user_id": f"live-{row.owner_id[:12]}",
                            "item_id": row.item_id,
                            "event_type": "like",
                        }
                    )
                elif row.views > 0:
                    exported.append(
                        {
                            "user_id": f"live-{row.owner_id[:12]}",
                            "item_id": row.item_id,
                            "event_type": "view",
                        }
                    )
            return exported
