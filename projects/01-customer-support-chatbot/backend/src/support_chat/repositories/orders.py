"""Truy vấn đơn theo đủ hai định danh; trả facts đã chọn, không lộ email."""

from sqlalchemy import select

from support_chat.repositories.models import Order


class OrderRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def find(self, code: str, email: str):
        with self.session_factory() as session:
            order = session.scalar(
                select(Order).where(Order.code == code, Order.email == email.strip().lower())
            )
            if order is None:
                return None
            return {
                "found": True,
                "order_code": order.code,
                "status": order.status,
                "description": order.description,
                "total": order.total,
                "currency": "VND",
                "expected_delivery": order.expected_delivery,
            }
