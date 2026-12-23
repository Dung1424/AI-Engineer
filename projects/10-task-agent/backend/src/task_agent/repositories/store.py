"""Giao dịch ngắn, local-workspace, kho đơn hàng (Orders), Edit & Approve và biên nhận nguyên tử."""

import hashlib
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, func, select

from task_agent.database import write_transaction
from task_agent.domain.errors import AppError
from task_agent.domain.fixtures import HANDBOOK, ORDERS, TEAMS, TICKETS
from task_agent.domain.policy import detect_injection_signals, extract_order_id
from task_agent.domain.schemas import ENGINE
from task_agent.repositories.models import Action, Event, Order, Run, Ticket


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
            raise AppError("not_found", "Không tìm thấy lần chạy này.", 404)
        return run

    @staticmethod
    def ticket_value(ticket):
        payload = json.loads(ticket.payload)
        return {
            **payload,
            "revision": ticket.revision,
            "team_id": ticket.team_id,
            "priority": ticket.priority,
            "note": ticket.note,
            "security_flags": detect_injection_signals(
                payload.get("title", ""), payload.get("description", "")
            ),
        }

    @staticmethod
    def order_value(order):
        payload = json.loads(order.payload)
        return {
            **payload,
            "resolution_status": order.resolution_status,
            "refund_amount_vnd": order.refund_amount_vnd,
            "voucher_code": order.voucher_code,
        }

    def ensure_workspace(self, owner):
        with write_transaction(self.sessions) as session:
            if (
                session.scalar(
                    select(func.count()).select_from(Ticket).where(Ticket.owner == owner)
                )
                == 0
            ):
                for payload in TICKETS:
                    session.add(Ticket(owner=owner, id=payload["id"], payload=encode(payload)))
            if (
                session.scalar(select(func.count()).select_from(Order).where(Order.owner == owner))
                == 0
            ):
                for payload in ORDERS:
                    session.add(Order(owner=owner, id=payload["id"], payload=encode(payload)))

    def workspace(self, owner):
        self.ensure_workspace(owner)
        with self.sessions() as session:
            tickets = [
                self.ticket_value(t)
                for t in session.scalars(
                    select(Ticket).where(Ticket.owner == owner).order_by(Ticket.id)
                )
            ]
            orders = [
                self.order_value(o)
                for o in session.scalars(
                    select(Order).where(Order.owner == owner).order_by(Order.id)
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
            "orders": orders,
            "teams": self.teams(owner),
            "handbook": HANDBOOK,
            "runs": runs,
            "engine": ENGINE,
        }

    def order(self, owner, order_id):
        with self.sessions() as session:
            item = session.get(Order, (owner, order_id))
            if item is None:
                raise AppError(
                    "order_not_found", f"Không tìm thấy đơn hàng {order_id} trong hệ thống.", 404
                )
            return self.order_value(item)

    def create_ticket(self, owner, data):
        self.ensure_workspace(owner)
        with write_transaction(self.sessions) as session:
            existing = list(
                session.scalars(select(Ticket).where(Ticket.owner == owner).order_by(Ticket.id))
            )
            if len(existing) >= 20:
                raise AppError("ticket_limit", "Workspace cục bộ tối đa 20 ticket.", 409)
            max_num = 1000
            for item in existing:
                try:
                    num = int(item.id.split("-")[1])
                    if num > max_num:
                        max_num = num
                except (IndexError, ValueError):
                    pass
            ticket_id = f"TK-{max_num + 1}"
            detected_order = data.order_id or extract_order_id(data.title, data.description)
            payload = {
                "id": ticket_id,
                "title": data.title.strip(),
                "order_id": detected_order,
                "category": data.category,
                "severity": data.severity,
                "description": data.description.strip(),
            }
            ticket = Ticket(owner=owner, id=ticket_id, payload=encode(payload))
            session.add(ticket)
            session.flush()
            return self.ticket_value(ticket)

    def reset_workspace(self, owner):
        with write_transaction(self.sessions) as session:
            active = session.scalar(
                select(func.count())
                .select_from(Run)
                .where(Run.owner == owner, Run.status.in_(["queued", "running"]))
            )
            if active:
                raise AppError("run_active", "Đang có tác vụ chạy; đợi hoàn tất rồi đặt lại.", 409)
            run_ids = list(session.scalars(select(Run.id).where(Run.owner == owner)))
            if run_ids:
                session.execute(delete(Action).where(Action.run_id.in_(run_ids)))
                session.execute(delete(Event).where(Event.run_id.in_(run_ids)))
                session.execute(delete(Run).where(Run.id.in_(run_ids)))
            session.execute(delete(Ticket).where(Ticket.owner == owner))
            session.execute(delete(Order).where(Order.owner == owner))
            for payload in TICKETS:
                session.add(Ticket(owner=owner, id=payload["id"], payload=encode(payload)))
            for payload in ORDERS:
                session.add(Order(owner=owner, id=payload["id"], payload=encode(payload)))
        return self.workspace(owner)

    def ticket(self, owner, ticket_id):
        with self.sessions() as session:
            ticket = session.get(Ticket, (owner, ticket_id))
            if ticket is None:
                raise AppError("not_found", "Không tìm thấy ticket này.", 404)
            return self.ticket_value(ticket)

    def recent_tickets(self, owner):
        with self.sessions() as session:
            items = list(
                session.scalars(
                    select(Ticket).where(Ticket.owner == owner).order_by(Ticket.id.desc())
                )
            )
            return [
                {
                    "id": t.id,
                    "title": json.loads(t.payload)["title"],
                    "order_id": json.loads(t.payload).get("order_id"),
                    "team_id": t.team_id,
                    "priority": t.priority,
                }
                for t in items[:6]
            ]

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
                >= 40
            ):
                raise AppError(
                    "run_limit", "Workspace cục bộ giới hạn 40 lần chạy; hãy bấm Đặt lại.", 409
                )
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
        for field in ("edited_note", "edited_reply"):
            if value.get(field) is not None:
                value[field] = value[field].strip()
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
            edited_note = decision.get("edited_note")
            edited_reply = decision.get("edited_reply")
            final_note = edited_note if edited_note else proposal["draft_note"]
            final_reply = edited_reply if edited_reply else proposal["customer_reply"]
            edited_by_human = bool(
                (edited_note and edited_note != proposal["draft_note"])
                or (edited_reply and edited_reply != proposal["customer_reply"])
            )

            ticket.team_id = proposal["team_id"]
            ticket.priority = proposal["priority"]
            ticket.note = final_note
            ticket.revision += 1

            # Cập nhật đồng bộ bảng Orders trong cùng transaction!
            order_after = None
            order_id = proposal.get("order_id")
            action_type = proposal.get("action_type", "reply_only")
            if order_id:
                order_row = session.get(Order, (run.owner, order_id))
                if order_row is not None:
                    if action_type == "approve_refund":
                        order_row.resolution_status = "refunded"
                        order_row.refund_amount_vnd = int(proposal.get("refund_amount_vnd", 0))
                    elif action_type == "issue_voucher":
                        order_row.resolution_status = "voucher_issued"
                        order_row.voucher_code = (
                            proposal.get("voucher_code") or f"SORRY15-{order_id}"
                        )
                    elif action_type == "escalate_incident":
                        order_row.resolution_status = "escalated"
                    else:
                        order_row.resolution_status = "replied"
                    order_after = self.order_value(order_row)

            receipt = {
                "run_id": run_id,
                "proposal_hash": proposal_hash,
                "ticket_id": ticket.id,
                "order_id": order_id,
                "action_type": action_type,
                "action_label": proposal.get("action_label", action_type),
                "refund_amount_vnd": int(proposal.get("refund_amount_vnd", 0)),
                "voucher_code": proposal.get("voucher_code", ""),
                "before": before,
                "after": self.ticket_value(ticket),
                "order_after": order_after,
                "original_draft_note": proposal["draft_note"],
                "final_note": final_note,
                "original_customer_reply": proposal["customer_reply"],
                "final_customer_reply": final_reply,
                "edited_by_human": edited_by_human,
                "sla_target": proposal.get("sla_target"),
                "applied_at": now(),
                "scope": "local_ticket_and_order",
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
