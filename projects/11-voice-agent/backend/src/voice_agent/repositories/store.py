"""Kho lưu trữ SQLite với transaction BEGIN IMMEDIATE cho đơn hàng, cuộc gọi, lịch hẹn và phiếu hoàn tiền."""

import json
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from sqlalchemy import create_engine, delete, event, select, text
from sqlalchemy.orm import sessionmaker

from voice_agent.domain.dialog_state import default_dialog_state
from voice_agent.domain.errors import AppError
from voice_agent.domain.fixtures import (
    APPOINTMENT_SLOTS,
    ORDERS,
    POLICIES,
    QUICK_SCENARIOS,
    VOICE_PROFILES,
)
from voice_agent.domain.policy import order_qualifies_for_refund
from voice_agent.repositories.models import (
    Appointment,
    CallTurn,
    Order,
    RefundRequest,
    VoiceCall,
)

DEFAULT_OWNER = "local-workspace"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def encode(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def make_engine(database_url: str):
    if database_url.startswith("sqlite:///"):
        db_file = Path(database_url[len("sqlite:///") :])
        db_file.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(database_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _configure_sqlite(conn, _record):
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    return engine


@contextmanager
def write_transaction(sessions):
    session = sessions()
    try:
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class Store:
    def __init__(self, database_url: str):
        self.engine = make_engine(database_url)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)

    def check_ready(self) -> str:
        with self.engine.connect() as conn:
            version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
            if version != "0002":
                raise AppError("db_not_migrated", "Database chưa chạy migration 0002.", 503)
            return version

    def ensure_seeded(self, owner: str = DEFAULT_OWNER):
        with write_transaction(self.sessions) as session:
            existing = session.scalars(select(Order).where(Order.owner == owner)).all()
            if not existing:
                for order in ORDERS:
                    session.add(
                        Order(
                            owner=owner,
                            id=order["id"],
                            payload=encode(order),
                            resolution_status="none",
                            refund_amount_vnd=0,
                        )
                    )

    def reset(self, owner: str = DEFAULT_OWNER):
        with write_transaction(self.sessions) as session:
            call_ids = session.scalars(select(VoiceCall.id).where(VoiceCall.owner == owner)).all()
            if call_ids:
                session.execute(delete(CallTurn).where(CallTurn.call_id.in_(call_ids)))
            session.execute(delete(VoiceCall).where(VoiceCall.owner == owner))
            session.execute(delete(Appointment).where(Appointment.owner == owner))
            session.execute(delete(RefundRequest).where(RefundRequest.owner == owner))
            session.execute(delete(Order).where(Order.owner == owner))
            for order in ORDERS:
                session.add(
                    Order(
                        owner=owner,
                        id=order["id"],
                        payload=encode(order),
                        resolution_status="none",
                        refund_amount_vnd=0,
                    )
                )

    @staticmethod
    def _order_dict(row: Order) -> dict:
        data = json.loads(row.payload)
        data["resolution_status"] = row.resolution_status
        data["refund_amount_vnd"] = row.refund_amount_vnd
        return data

    @staticmethod
    def _call_dict(row: VoiceCall) -> dict:
        raw_state = json.loads(row.dialog_state_json or "{}")
        merged_state = {
            **default_dialog_state(),
            **(raw_state if isinstance(raw_state, dict) else {}),
        }
        return {
            "id": row.id,
            "caller_name": row.caller_name,
            "mode": row.mode,
            "voice": row.voice,
            "status": row.status,
            "barge_in_count": row.barge_in_count,
            "transferred_reason": row.transferred_reason,
            "summary": row.summary,
            "dialog_state": merged_state,
            "created_at": row.created_at,
            "ended_at": row.ended_at,
        }

    @staticmethod
    def _turn_dict(row: CallTurn) -> dict:
        return {
            "id": row.id,
            "call_id": row.call_id,
            "role": row.role,
            "text": row.text,
            "spoken_text": row.spoken_text,
            "interrupted": bool(row.interrupted),
            "tool_calls": json.loads(row.tool_calls_json or "[]"),
            "security_flags": json.loads(row.security_flags_json or "[]"),
            "latency": json.loads(row.latency_json or "{}"),
            "created_at": row.created_at,
        }

    @staticmethod
    def _appointment_dict(row: Appointment) -> dict:
        return {
            "id": row.id,
            "call_id": row.call_id,
            "customer_name": row.customer_name,
            "phone": row.phone,
            "slot": row.slot,
            "reason": row.reason,
            "status": row.status,
            "created_at": row.created_at,
        }

    @staticmethod
    def _refund_dict(row: RefundRequest) -> dict:
        return {
            "id": row.id,
            "call_id": row.call_id,
            "order_id": row.order_id,
            "amount_vnd": row.amount_vnd,
            "reason": row.reason,
            "status": row.status,
            "created_at": row.created_at,
        }

    def workspace(self, owner: str = DEFAULT_OWNER) -> dict:
        self.ensure_seeded(owner)
        with self.sessions() as session:
            orders = [
                self._order_dict(o)
                for o in session.scalars(
                    select(Order).where(Order.owner == owner).order_by(Order.id)
                ).all()
            ]
            calls = [
                self._call_dict(c)
                for c in session.scalars(
                    select(VoiceCall)
                    .where(VoiceCall.owner == owner)
                    .order_by(VoiceCall.created_at.desc())
                ).all()
            ]
            appointments = [
                self._appointment_dict(a)
                for a in session.scalars(
                    select(Appointment)
                    .where(Appointment.owner == owner)
                    .order_by(Appointment.created_at.desc())
                ).all()
            ]
            refund_requests = [
                self._refund_dict(r)
                for r in session.scalars(
                    select(RefundRequest)
                    .where(RefundRequest.owner == owner)
                    .order_by(RefundRequest.created_at.desc())
                ).all()
            ]
            booked_slots = {a["slot"] for a in appointments}
            slots = [{"slot": s, "available": s not in booked_slots} for s in APPOINTMENT_SLOTS]
            return {
                "owner": owner,
                "orders": orders,
                "calls": calls[:20],
                "appointments": appointments,
                "refund_requests": refund_requests,
                "appointment_slots": slots,
                "policies": POLICIES,
                "voices": VOICE_PROFILES,
                "quick_scenarios": QUICK_SCENARIOS,
            }

    def create_call(
        self,
        caller_name: str,
        mode: str,
        voice: str,
        owner: str = DEFAULT_OWNER,
    ) -> dict:
        self.ensure_seeded(owner)
        call_id = f"CALL-{uuid.uuid4().hex[:8].upper()}"
        with write_transaction(self.sessions) as session:
            row = VoiceCall(
                id=call_id,
                owner=owner,
                caller_name=caller_name,
                mode=mode,
                voice=voice,
                status="active",
                barge_in_count=0,
                transferred_reason="",
                summary="",
                dialog_state_json=encode(default_dialog_state()),
                created_at=now(),
                ended_at="",
            )
            session.add(row)
            return self._call_dict(row)

    def get_call(self, call_id: str, owner: str = DEFAULT_OWNER) -> dict:
        with self.sessions() as session:
            row = session.get(VoiceCall, call_id)
            if row is None or row.owner != owner:
                raise AppError("not_found", f"Không tìm thấy cuộc gọi {call_id}.", 404)
            turns = [
                self._turn_dict(t)
                for t in session.scalars(
                    select(CallTurn).where(CallTurn.call_id == call_id).order_by(CallTurn.id)
                ).all()
            ]
            appointments = [
                self._appointment_dict(a)
                for a in session.scalars(
                    select(Appointment)
                    .where(Appointment.call_id == call_id)
                    .order_by(Appointment.created_at.desc())
                ).all()
            ]
            refunds = [
                self._refund_dict(r)
                for r in session.scalars(
                    select(RefundRequest)
                    .where(RefundRequest.call_id == call_id)
                    .order_by(RefundRequest.created_at.desc())
                ).all()
            ]
            return {
                **self._call_dict(row),
                "turns": turns,
                "appointments": appointments,
                "refund_requests": refunds,
            }

    def add_turn(
        self,
        call_id: str,
        role: str,
        text_value: str,
        spoken_text: str = "",
        interrupted: bool = False,
        tool_calls: Optional[List[dict]] = None,
        security_flags: Optional[List[str]] = None,
        latency: Optional[Dict[str, int]] = None,
    ) -> dict:
        with write_transaction(self.sessions) as session:
            row = CallTurn(
                call_id=call_id,
                role=role,
                text=text_value,
                spoken_text=spoken_text,
                interrupted=1 if interrupted else 0,
                tool_calls_json=encode(tool_calls or []),
                security_flags_json=encode(security_flags or []),
                latency_json=encode(latency or {}),
                created_at=now(),
            )
            session.add(row)
            session.flush()
            return self._turn_dict(row)

    def mark_last_assistant_interrupted(
        self, call_id: str, heard_text: Optional[str] = None
    ) -> Optional[dict]:
        with write_transaction(self.sessions) as session:
            call_row = session.get(VoiceCall, call_id)
            if call_row:
                call_row.barge_in_count += 1
            last_turn = session.scalars(
                select(CallTurn)
                .where(CallTurn.call_id == call_id, CallTurn.role == "assistant")
                .order_by(CallTurn.id.desc())
                .limit(1)
            ).first()
            if last_turn:
                last_turn.interrupted = 1
                if heard_text is not None and heard_text.strip():
                    last_turn.spoken_text = heard_text.strip()
                return self._turn_dict(last_turn)
            return None

    def save_dialog_state(self, call_id: str, dialog_state: dict) -> dict:
        with write_transaction(self.sessions) as session:
            row = session.get(VoiceCall, call_id)
            if row is None:
                raise AppError("not_found", f"Không tìm thấy cuộc gọi {call_id}.", 404)
            row.dialog_state_json = encode(dialog_state)
            return self._call_dict(row)

    def update_call_status(
        self,
        call_id: str,
        status: str,
        summary: Optional[str] = None,
        transferred_reason: Optional[str] = None,
    ) -> dict:
        with write_transaction(self.sessions) as session:
            row = session.get(VoiceCall, call_id)
            if row is None:
                raise AppError("not_found", f"Không tìm thấy cuộc gọi {call_id}.", 404)
            row.status = status
            if summary is not None:
                row.summary = summary
            if transferred_reason is not None:
                row.transferred_reason = transferred_reason
            if status in ("ended", "transferred") and not row.ended_at:
                row.ended_at = now()
            return self._call_dict(row)

    def lookup_order(self, order_id: str, owner: str = DEFAULT_OWNER) -> Optional[dict]:
        self.ensure_seeded(owner)
        with self.sessions() as session:
            row = session.get(Order, (owner, order_id))
            return self._order_dict(row) if row else None

    def book_appointment(
        self,
        call_id: str,
        customer_name: str,
        phone: str,
        slot: str,
        reason: str,
        owner: str = DEFAULT_OWNER,
    ) -> dict:
        with write_transaction(self.sessions) as session:
            clash = session.scalars(
                select(Appointment).where(
                    Appointment.owner == owner,
                    Appointment.slot == slot,
                    Appointment.status == "confirmed",
                )
            ).first()
            if clash:
                raise AppError(
                    "slot_taken",
                    f"Khung giờ '{slot}' đã có khách đặt trước. Các khung giờ còn trống: "
                    + ", ".join(self._available_slots_in_session(session, owner)),
                    409,
                )
            apt_id = f"APT-{uuid.uuid4().hex[:6].upper()}"
            row = Appointment(
                id=apt_id,
                owner=owner,
                call_id=call_id,
                customer_name=customer_name,
                phone=phone,
                slot=slot,
                reason=reason,
                status="confirmed",
                created_at=now(),
            )
            session.add(row)
            return self._appointment_dict(row)

    @staticmethod
    def _available_slots_in_session(session, owner: str) -> List[str]:
        taken = set(
            session.scalars(
                select(Appointment.slot).where(
                    Appointment.owner == owner, Appointment.status == "confirmed"
                )
            ).all()
        )
        return [s for s in APPOINTMENT_SLOTS if s not in taken]

    def create_refund_request(
        self,
        call_id: str,
        order_id: str,
        reason: str,
        owner: str = DEFAULT_OWNER,
    ) -> dict:
        with write_transaction(self.sessions) as session:
            order_row = session.get(Order, (owner, order_id))
            if order_row is None:
                raise AppError(
                    "order_not_found", f"Không tìm thấy đơn hàng {order_id} trong kho.", 404
                )
            order = self._order_dict(order_row)
            if not order_qualifies_for_refund(order):
                raise AppError(
                    "refund_policy_violation",
                    f"Đơn {order_id} không đủ điều kiện hoàn tiền tự động (mua {order['days_since_purchase']} ngày, "
                    f"thanh toán: {order['payment_status']}, giao hàng: {order['delivery_status']}).",
                    409,
                )
            existing = session.scalars(
                select(RefundRequest).where(
                    RefundRequest.owner == owner, RefundRequest.order_id == order_id
                )
            ).first()
            if existing:
                return self._refund_dict(existing)
            ref_id = f"REF-{uuid.uuid4().hex[:6].upper()}"
            row = RefundRequest(
                id=ref_id,
                owner=owner,
                call_id=call_id,
                order_id=order_id,
                amount_vnd=int(order["amount_vnd"]),
                reason=reason,
                status="pending_approval",
                created_at=now(),
            )
            order_row.resolution_status = "refund_pending"
            order_row.refund_amount_vnd = int(order["amount_vnd"])
            session.add(row)
            return self._refund_dict(row)
