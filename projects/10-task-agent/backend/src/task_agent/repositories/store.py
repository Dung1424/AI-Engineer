"""Giao dịch ngắn, đọc theo chủ sở hữu, hiệu ứng ghi có khóa idempotency."""

import hashlib
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from task_agent.database import write_transaction
from task_agent.domain.errors import AppError
from task_agent.domain.fixtures import HANDBOOK, TEAMS, TICKETS
from task_agent.domain.schemas import ENGINE
from task_agent.repositories.models import Action, Event, Run, Ticket


def encode(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def fingerprint(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, session_factory):
        self.sessions = session_factory

    @staticmethod
    def require_run(session, owner, run_id):
        run = session.get(Run, run_id)
        if run is None or run.owner != owner:
            raise AppError("not_found", "Không tìm thấy lần chạy trong phiên này.", 404)
        return run

    @staticmethod
    def ticket_value(ticket):
        return {
            **json.loads(ticket.payload),
            "revision": ticket.revision,
            "team_id": ticket.team_id,
            "priority": ticket.priority,
            "note": ticket.note,
        }

    def ensure_workspace(self, owner):
        with write_transaction(self.sessions) as session:
            for payload in TICKETS:
                if session.get(Ticket, (owner, payload["id"])) is None:
                    session.add(Ticket(owner=owner, id=payload["id"], payload=encode(payload)))

    def workspace(self, owner):
        self.ensure_workspace(owner)
        with self.sessions() as session:
            tickets = [
                self.ticket_value(t)
                for t in session.scalars(
                    select(Ticket).where(Ticket.owner == owner).order_by(Ticket.id)
                )
            ]
            runs = [
                self.run_value(r)
                for r in session.scalars(
                    select(Run).where(Run.owner == owner).order_by(Run.created_at.desc())
                )
            ]
        return {
            "tickets": tickets,
            "teams": self.teams(owner),
            "handbook": HANDBOOK,
            "runs": runs,
            "engine": ENGINE,
        }

    def ticket(self, owner, ticket_id):
        with self.sessions() as session:
            ticket = session.get(Ticket, (owner, ticket_id))
            if ticket is None:
                raise AppError("not_found", "Ticket không thuộc phiên này.", 404)
            return self.ticket_value(ticket)

    def teams(self, owner, session=None):
        if session is None:
            with self.sessions() as connection:
                return self.teams(owner, connection)
        tickets = list(session.scalars(select(Ticket).where(Ticket.owner == owner)))
        return [
            {
                **team,
                "assigned": sum(t.team_id == team["id"] for t in tickets),
                "available": max(
                    0, team["capacity"] - sum(t.team_id == team["id"] for t in tickets)
                ),
            }
            for team in TEAMS
        ]

    @staticmethod
    def run_value(run):
        return {
            "id": run.id,
            "ticket_id": run.ticket_id,
            "goal": run.goal,
            "mode": run.mode,
            "provider": json.loads(run.provider),
            "engine": run.engine,
            "status": run.status,
            "proposal": json.loads(run.proposal),
            "proposal_hash": run.proposal_hash,
            "decision": json.loads(run.decision),
            "result": json.loads(run.result),
            "error": run.error,
            "created_at": run.created_at,
            "updated_at": run.updated_at,
        }

    def detail(self, owner, run_id):
        with self.sessions() as session:
            run = self.require_run(session, owner, run_id)
            events = [
                {
                    "id": e.id,
                    "key": e.event_key,
                    "kind": e.kind,
                    "payload": json.loads(e.payload),
                    "created_at": e.created_at,
                }
                for e in session.scalars(
                    select(Event).where(Event.run_id == run_id).order_by(Event.id)
                )
            ]
            action = session.get(Action, run_id)
            return {
                **self.run_value(run),
                "events": events,
                "receipt": json.loads(action.receipt) if action else None,
            }

    @staticmethod
    def ensure_queue(session):
        if (
            session.scalar(
                select(func.count()).select_from(Run).where(Run.status.in_(["queued", "running"]))
            )
            >= 8
        ):
            raise AppError("queue_limit", "Hàng đợi local đã đầy; đợi tác vụ hiện tại.", 409)

    def reserve(self, owner, data, provider):
        payload_hash = fingerprint(data.model_dump(exclude={"request_id"}))
        with write_transaction(self.sessions) as session:
            previous = session.scalar(
                select(Run).where(Run.owner == owner, Run.request_id == data.request_id)
            )
            if previous:
                if previous.payload_hash != payload_hash:
                    raise AppError("request_conflict", "Mã yêu cầu đã dùng cho nội dung khác.", 409)
                return previous.id, True
            if session.get(Ticket, (owner, data.ticket_id)) is None:
                raise AppError("not_found", "Mở workspace trước khi tạo lần chạy.", 404)
            if (
                session.scalar(select(func.count()).select_from(Run).where(Run.owner == owner))
                >= 20
            ):
                raise AppError("run_limit", "Phiên local giới hạn 20 lần chạy.", 409)
            self.ensure_queue(session)
            run_id = uuid.uuid4().hex
            session.add(
                Run(
                    id=run_id,
                    owner=owner,
                    request_id=data.request_id,
                    payload_hash=payload_hash,
                    ticket_id=data.ticket_id,
                    goal=data.goal,
                    mode=data.mode,
                    provider=encode(provider),
                    engine=ENGINE,
                    status="queued",
                    created_at=now(),
                    updated_at=now(),
                )
            )
            return run_id, False

    def claim(self, run_id):
        with write_transaction(self.sessions) as session:
            run = session.get(Run, run_id)
            if run is None or run.status != "queued":
                return None
            run.status, run.updated_at = "running", now()
            return {**self.run_value(run), "owner": run.owner}

    def event(self, run_id, key, kind, payload):
        with write_transaction(self.sessions) as session:
            old = session.scalar(
                select(Event).where(Event.run_id == run_id, Event.event_key == key)
            )
            if old:
                return json.loads(old.payload)
            session.add(
                Event(
                    run_id=run_id,
                    event_key=key,
                    kind=kind,
                    payload=encode(payload),
                    created_at=now(),
                )
            )
            return payload

    def cached_event(self, run_id, key):
        with self.sessions() as session:
            event = session.scalar(
                select(Event).where(Event.run_id == run_id, Event.event_key == key)
            )
            return json.loads(event.payload) if event else None

    def save_proposal(self, run_id, proposal):
        with write_transaction(self.sessions) as session:
            run = session.get(Run, run_id)
            value_hash = fingerprint(proposal)
            if run.proposal_hash and run.proposal_hash != value_hash:
                raise AppError(
                    "proposal_changed", "Đề xuất đã lưu không được thay đổi khi tiếp tục.", 409
                )
            run.proposal, run.proposal_hash = encode(proposal), value_hash
            return value_hash

    def settle(self, run_id, status, result=None, error=""):
        with write_transaction(self.sessions) as session:
            run = session.get(Run, run_id)
            if run.status != "running":
                return
            run.status, run.updated_at, run.error = status, now(), error
            if result is not None:
                run.result = encode(result)

    def decide(self, owner, run_id, data):
        value = data.model_dump(exclude={"request_id"})
        with write_transaction(self.sessions) as session:
            run = self.require_run(session, owner, run_id)
            if run.decision_request_id == data.request_id:
                if run.decision_hash != fingerprint(value):
                    raise AppError("request_conflict", "Mã duyệt đã dùng cho quyết định khác.", 409)
                return True
            if run.status != "awaiting_review" or run.decision_request_id:
                raise AppError(
                    "not_waiting", "Lần chạy không còn chờ duyệt; tải lại trạng thái.", 409
                )
            if run.proposal_hash != data.proposal_hash:
                raise AppError("proposal_changed", "Bạn đang duyệt một đề xuất cũ.", 409)
            self.ensure_queue(session)
            run.decision_request_id, run.decision_hash = data.request_id, fingerprint(value)
            run.decision, run.status, run.updated_at = encode(value), "queued", now()
            return False

    def retry(self, owner, run_id):
        with write_transaction(self.sessions) as session:
            run = self.require_run(session, owner, run_id)
            if run.status not in {"failed", "interrupted"}:
                raise AppError("not_retryable", "Chỉ tiếp tục lần chạy lỗi hoặc bị ngắt.", 409)
            if run.engine != ENGINE:
                raise AppError("engine_changed", "Phiên bản graph khác; cần tạo lần chạy mới.", 409)
            self.ensure_queue(session)
            run.status, run.error, run.updated_at = "queued", "", now()

    def interrupt(self):
        with write_transaction(self.sessions) as session:
            for run in session.scalars(select(Run).where(Run.status.in_(["queued", "running"]))):
                run.status, run.error, run.updated_at = (
                    "interrupted",
                    "Server đã dừng; có thể tiếp tục từ checkpoint.",
                    now(),
                )

    def apply(self, run_id, proposal, proposal_hash):
        with write_transaction(self.sessions) as session:
            run = session.get(Run, run_id)
            previous = session.get(Action, run_id)
            if previous:
                if previous.proposal_hash != proposal_hash:
                    raise AppError(
                        "action_conflict", "Hiệu ứng ghi không khớp đề xuất đã thực hiện.", 409
                    )
                return json.loads(previous.receipt)
            decision = json.loads(run.decision)
            if (
                run.status != "running"
                or decision.get("decision") != "approve"
                or decision.get("proposal_hash") != proposal_hash
                or run.proposal_hash != proposal_hash
                or fingerprint(proposal) != proposal_hash
            ):
                raise AppError(
                    "approval_required", "Chưa có phê duyệt đúng đề xuất; không cập nhật.", 409
                )
            ticket = session.get(Ticket, (run.owner, run.ticket_id))
            if ticket.revision != proposal["ticket_revision"]:
                raise AppError(
                    "ticket_changed",
                    "Ticket đã thay đổi sau khi đọc. Tạo lần chạy mới để đánh giá lại.",
                    409,
                )
            team = next(t for t in self.teams(run.owner, session) if t["id"] == proposal["team_id"])
            if team["available"] <= 0 and ticket.team_id != team["id"]:
                raise AppError("team_full", "Nhóm đã hết chỗ nhận việc. Cần một đề xuất mới.", 409)
            before = self.ticket_value(ticket)
            ticket.team_id, ticket.priority, ticket.note = (
                proposal["team_id"],
                proposal["priority"],
                proposal["draft_note"],
            )
            ticket.revision += 1
            receipt = {
                "run_id": run_id,
                "proposal_hash": proposal_hash,
                "ticket_id": ticket.id,
                "before": before,
                "after": self.ticket_value(ticket),
                "applied_at": now(),
                "scope": "local_ticket_only",
            }
            session.add(
                Action(
                    run_id=run_id,
                    proposal_hash=proposal_hash,
                    receipt=encode(receipt),
                    created_at=now(),
                )
            )
            return receipt
