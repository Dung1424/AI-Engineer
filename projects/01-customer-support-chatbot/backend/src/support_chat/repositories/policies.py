"""Bản chính sách bất biến; chỉ bản công bố được đưa vào tool và trang khách."""

import json
import uuid

from sqlalchemy import select

from support_chat.database import write_transaction
from support_chat.domain.errors import AppError, ConflictError
from support_chat.repositories.commerce import audit, require_role
from support_chat.repositories.models import Policy, PolicyRevision
from support_chat.repositories.sessions import timestamp


def revision_data(row):
    return {
        "id": row.id,
        "number": row.number,
        "title": row.title,
        "sections": json.loads(row.sections_json),
        "created_at": row.created_at,
    }


def policy_data(session, row):
    revisions = session.scalars(
        select(PolicyRevision)
        .where(PolicyRevision.policy_code == row.code)
        .order_by(PolicyRevision.number.desc())
    ).all()
    return {
        "code": row.code,
        "revision": row.revision,
        "published_revision": row.published_revision,
        "history": [revision_data(revision) for revision in revisions],
    }


class PolicyRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def published(self, topic="all"):
        with self.session_factory() as session:
            query = select(Policy, PolicyRevision).join(
                PolicyRevision,
                (PolicyRevision.policy_code == Policy.code)
                & (PolicyRevision.number == Policy.published_revision),
            )
            if topic != "all":
                query = query.where(Policy.code == topic)
            result = []
            for policy, revision in session.execute(query.order_by(Policy.code)):
                sections = json.loads(revision.sections_json)
                result.append(
                    {
                        "id": policy.code,
                        "title": revision.title,
                        "content": "\n\n".join(section["content"] for section in sections),
                        "sections": sections,
                        "revision": revision.number,
                        "revision_id": revision.id,
                        "published": True,
                    }
                )
            return result

    def list(self, actor):
        with self.session_factory() as session:
            require_role(session, actor, "admin")
            return {
                "items": [
                    policy_data(session, row)
                    for row in session.scalars(select(Policy).order_by(Policy.code))
                ]
            }

    def save(self, actor, payload, code=None):
        with write_transaction(self.session_factory) as session:
            require_role(session, actor, "admin")
            row = session.get(Policy, code or payload.code)
            if code:
                if row is None:
                    raise AppError("not_found", "Không tìm thấy chính sách.", 404)
                if code != payload.code:
                    raise ConflictError("policy_code_locked", "Giữ nguyên mã chính sách khi sửa.")
                if row.revision != payload.revision:
                    raise ConflictError(
                        "revision_conflict", "Chính sách đã thay đổi. Tải lại trước khi sửa."
                    )
                row.revision += 1
            else:
                if row:
                    raise ConflictError("policy_exists", "Mã chính sách đã có.")
                row = Policy(code=payload.code, revision=1)
                session.add(row)
                session.flush()
            number = (
                max(
                    [
                        r
                        for r in session.scalars(
                            select(PolicyRevision.number).where(
                                PolicyRevision.policy_code == row.code
                            )
                        )
                    ]
                    + [0]
                )
                + 1
            )
            session.add(
                PolicyRevision(
                    id=uuid.uuid4().hex,
                    policy_code=row.code,
                    number=number,
                    title=payload.title.strip(),
                    sections_json=json.dumps(
                        [s.model_dump() for s in payload.sections], ensure_ascii=False
                    ),
                    author_id=actor.user_id,
                    created_at=timestamp(),
                )
            )
            audit(session, actor, "policy_draft_saved", row.code)
            session.flush()
            return policy_data(session, row)

    def publish(self, actor, code, payload):
        with write_transaction(self.session_factory) as session:
            require_role(session, actor, "admin")
            row = session.get(Policy, code)
            if row is None:
                raise AppError("not_found", "Không tìm thấy chính sách.", 404)
            if row.revision != payload.revision:
                raise ConflictError(
                    "revision_conflict", "Chính sách đã thay đổi. Tải lại trước khi công bố."
                )
            target = session.scalar(
                select(PolicyRevision).where(
                    PolicyRevision.policy_code == code, PolicyRevision.number == payload.number
                )
            )
            if target is None:
                raise AppError("not_found", "Không tìm thấy phiên bản chính sách.", 404)
            row.published_revision = target.number
            row.revision += 1
            audit(session, actor, "policy_published", f"{code}:{target.number}")
            return policy_data(session, row)
