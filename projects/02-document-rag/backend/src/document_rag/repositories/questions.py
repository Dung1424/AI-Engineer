"""Lượt hỏi có key, lease và attempt token; kết quả chỉ commit trên snapshot còn hiện hành."""

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from document_rag.database import write_transaction
from document_rag.domain.entities import Reservation
from document_rag.domain.errors import ConflictError, NotFoundError
from document_rag.repositories.library import timestamp
from document_rag.repositories.models import Question, Workspace


def assert_fresh(workspace, index_id, revision):
    if workspace.active_index_id != index_id or workspace.corpus_revision != revision:
        raise ConflictError(
            "corpus_changed",
            "Kho tài liệu hoặc chỉ mục đã đổi trong lúc trả lời. Hãy hỏi lại trên chỉ mục mới.",
        )


def question_data(question):
    status = (
        "failed"
        if question.status == "running" and question.lease_expires_at <= timestamp()
        else question.status
    )
    result = json.loads(question.result_json) if question.result_json else None
    return {
        "id": question.id,
        "question": question.question,
        "mode": question.mode,
        "status": status,
        "created_at": question.created_at,
        "completed_at": question.completed_at,
        "corpus_revision": question.corpus_revision,
        "abstained": result.get("abstained") if result else None,
        "error_code": question.error_code
        or ("query_expired" if status != question.status else None),
        "error_message": question.error_message
        or ("Lượt hỏi bị gián đoạn. Bạn có thể thử lại." if status != question.status else None),
    }


class QuestionRepository:
    def __init__(self, session_factory, lease_seconds):
        self.session_factory, self.lease_seconds = session_factory, lease_seconds

    def reserve(self, owner_id, request, snapshot):
        parameters = request.model_dump()
        parameters["document_ids"] = sorted(parameters["document_ids"])
        fingerprint = hashlib.sha256(
            json.dumps(
                {"parameters": parameters, "index_id": snapshot.index_id}, sort_keys=True
            ).encode()
        ).hexdigest()
        with write_transaction(self.session_factory) as session:
            workspace = session.get(Workspace, owner_id)
            assert_fresh(workspace, snapshot.index_id, snapshot.corpus_revision)
            question = session.scalar(
                select(Question).where(
                    Question.owner_id == owner_id, Question.request_id == request.request_id
                )
            )
            if question and question.request_hash != fingerprint:
                raise ConflictError(
                    "idempotency_conflict",
                    "Mã yêu cầu đã dùng cho câu hỏi/tham số hoặc chỉ mục khác. Hãy gửi thành lượt hỏi mới.",
                )
            if question and question.status == "completed":
                return Reservation(
                    question.id,
                    question.attempt_token,
                    {**json.loads(question.result_json), "replayed": True},
                )
            running = session.scalar(
                select(Question).where(Question.owner_id == owner_id, Question.status == "running")
            )
            if running and running.lease_expires_at > timestamp():
                raise ConflictError(
                    "query_in_progress", "Đang có câu hỏi được xử lý trong phiên này. Vui lòng chờ."
                )
            if running:
                running.status = "failed"
                running.error_code, running.error_message = (
                    "query_expired",
                    "Lượt hỏi bị gián đoạn. Bạn có thể thử lại.",
                )
                session.flush()
            lease = (datetime.now(timezone.utc) + timedelta(seconds=self.lease_seconds)).isoformat()
            if question is None:
                count = session.scalar(
                    select(func.count()).select_from(Question).where(Question.owner_id == owner_id)
                )
                if count >= 500:
                    raise ConflictError(
                        "history_full",
                        "Lịch sử đã đủ 500 lượt. Xóa các lượt không cần trước khi hỏi thêm.",
                    )
                question = Question(
                    id=uuid.uuid4().hex,
                    owner_id=owner_id,
                    request_id=request.request_id,
                    request_hash=fingerprint,
                    parameters_json=json.dumps(parameters, ensure_ascii=False),
                    question=request.question,
                    mode=request.mode,
                    index_id=snapshot.index_id,
                    corpus_revision=snapshot.corpus_revision,
                    status="running",
                    attempt_token=uuid.uuid4().hex,
                    lease_expires_at=lease,
                    used_documents_json="[]",
                    created_at=timestamp(),
                )
                session.add(question)
            else:
                question.status, question.attempt_token, question.lease_expires_at = (
                    "running",
                    uuid.uuid4().hex,
                    lease,
                )
                question.error_code = question.error_message = None
            session.flush()
            return Reservation(question.id, question.attempt_token)

    def record_sources(self, owner_id, reservation, snapshot, document_ids):
        with write_transaction(self.session_factory) as session:
            question = self._current(session, owner_id, reservation)
            assert_fresh(
                session.get(Workspace, owner_id), snapshot.index_id, snapshot.corpus_revision
            )
            question.used_documents_json = json.dumps(sorted(set(document_ids)))

    def complete(self, owner_id, reservation, snapshot, result, session_guard=None):
        with write_transaction(self.session_factory) as session:
            if session_guard:
                session_guard(session)
            question = self._current(session, owner_id, reservation)
            assert_fresh(
                session.get(Workspace, owner_id), snapshot.index_id, snapshot.corpus_revision
            )
            question.status, question.completed_at = "completed", timestamp()
            question.error_code = question.error_message = None
            result = {
                **result,
                "id": question.id,
                "created_at": question.created_at,
                "completed_at": question.completed_at,
                "replayed": False,
            }
            question.result_json = json.dumps(result, ensure_ascii=False, allow_nan=False)
            return result

    def _current(self, session, owner_id, reservation):
        question = session.get(Question, reservation.question_id)
        if (
            question is None
            or question.owner_id != owner_id
            or question.status != "running"
            or question.attempt_token != reservation.attempt_token
        ):
            raise ConflictError(
                "stale_attempt",
                "Lượt xử lý đã bị thay thế hoặc tài liệu nguồn đã bị xóa. Hãy tải lại và hỏi mới.",
            )
        return question

    def fail(self, owner_id, reservation, error):
        with write_transaction(self.session_factory) as session:
            question = session.get(Question, reservation.question_id)
            if (
                question
                and question.owner_id == owner_id
                and question.status == "running"
                and question.attempt_token == reservation.attempt_token
            ):
                question.status, question.completed_at = "failed", timestamp()
                question.error_code, question.error_message = error.code, error.message

    def list(self, owner_id, offset, limit):
        with self.session_factory() as session:
            condition = Question.owner_id == owner_id
            count = session.scalar(select(func.count()).select_from(Question).where(condition))
            rows = session.scalars(
                select(Question)
                .where(condition)
                .order_by(Question.created_at.desc(), Question.id)
                .offset(offset)
                .limit(limit)
            )
            return {"items": [question_data(row) for row in rows], "total": count}

    def detail(self, owner_id, question_id):
        with self.session_factory() as session:
            question = session.scalar(
                select(Question).where(Question.id == question_id, Question.owner_id == owner_id)
            )
            if question is None:
                raise NotFoundError()
            return {
                **question_data(question),
                "parameters": json.loads(question.parameters_json),
                "result": json.loads(question.result_json) if question.result_json else None,
                "outdated": question.corpus_revision
                != session.get(Workspace, owner_id).corpus_revision,
            }

    def delete(self, owner_id, question_id):
        with write_transaction(self.session_factory) as session:
            question = session.scalar(
                select(Question).where(Question.id == question_id, Question.owner_id == owner_id)
            )
            if question is None:
                raise NotFoundError()
            if question.status == "running" and question.lease_expires_at > timestamp():
                raise ConflictError("query_in_progress", "Chờ lượt hỏi hoàn tất trước khi xóa.")
            session.delete(question)
