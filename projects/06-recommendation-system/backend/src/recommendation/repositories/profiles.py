import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import delete, func, select

from recommendation.database import write_transaction
from recommendation.domain.errors import AppError
from recommendation.domain.profile import apply_change
from recommendation.providers.dataset import canonical_json
from recommendation.repositories.models import FeedbackEvent, ItemState, Profile


class ProfileRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    def profile(session, owner):
        profile = session.get(Profile, owner)
        if profile is None:
            profile = Profile(owner_id=owner, revision=0)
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
            return {
                "revision": profile.revision,
                "states": [
                    {key: getattr(state, key) for key in ("item_id", "views", "liked", "hidden")}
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
                raise AppError("event_limit", "Phiên local đạt giới hạn 1.000 thao tác.", 409)
            changed = False
            if command.action == "reset":
                result = session.execute(delete(ItemState).where(ItemState.owner_id == owner))
                changed = result.rowcount > 0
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
                            row = ItemState(owner_id=owner, item_id=change["item_id"], **updated)
                            session.add(row)
                        else:
                            for name, value in updated.items():
                                setattr(row, name, value)
                        changed = True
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
                    created_at=datetime.now(timezone.utc).isoformat(),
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
