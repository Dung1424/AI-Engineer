"""Dữ liệu giả lập công khai để thử tool, seed không ghi đè dữ liệu đã có."""

from support_chat.database import write_transaction
from support_chat.repositories.models import Order

SAMPLE_ORDERS = [
    {
        "code": "MAY-1001",
        "email": "linh@example.com",
        "status": "Đang giao hàng",
        "description": "Túi canvas Mây, màu tự nhiên",
        "total": "289000",
        "expected_delivery": "Trong 2 ngày làm việc tới",
    },
    {
        "code": "MAY-1002",
        "email": "nam@example.com",
        "status": "Đang chuẩn bị",
        "description": "Bình giữ nhiệt Mây, màu xanh",
        "total": "520000",
        "expected_delivery": "Trong 3–4 ngày làm việc tới",
    },
]


def seed_database(session_factory):
    with write_transaction(session_factory) as session:
        for data in SAMPLE_ORDERS:
            if session.get(Order, data["code"]) is None:
                session.add(Order(**data))
