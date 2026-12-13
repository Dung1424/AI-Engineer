"""Truy vấn đơn theo đủ hai định danh; trả facts đã chọn, không lộ email."""

from sqlalchemy import select

from support_chat.database import write_transaction
from support_chat.domain.errors import AppError
from support_chat.repositories.models import Order, User
from support_chat.repositories.sessions import timestamp, validate_actor


class OrderRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def find(self, code, actor):
        with self.session_factory() as session:
            user = validate_actor(session, actor)
            if user.role != "customer":
                return None
            order = session.scalar(
                select(Order).where(Order.code == code, Order.customer_id == user.id)
            )
            if order is None:
                return None
            return {
                "found": True,
                "fixture": order.is_fixture,
                "order_code": order.code,
                "status": order.status,
                "description": order.description,
                "total": order.total,
                "currency": "VND",
                "expected_delivery": order.expected_delivery,
                "revision": order.revision,
                "fetched_at": timestamp(),
            }

    def assign(self, code, customer_email, allow_fixture=False):
        with write_transaction(self.session_factory) as session:
            user = session.scalar(
                select(User).where(
                    User.email_normalized == customer_email,
                    User.role == "customer",
                    User.status == "active",
                )
            )
            order = session.get(Order, code)
            if user is None or order is None:
                raise AppError(
                    "assignment_unavailable", "Không tìm thấy đơn hoặc khách hàng hợp lệ.", 404
                )
            if order.is_fixture and not allow_fixture:
                raise AppError(
                    "fixture_assignment", "Đơn mẫu cần cờ --allow-fixture để gán có chủ đích.", 409
                )
            order.customer_id = user.id
            order.revision += 1
            order.updated_at = timestamp()
