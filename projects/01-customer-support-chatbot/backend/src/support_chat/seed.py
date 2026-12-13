"""Dữ liệu giả lập công khai để thử tool, seed không ghi đè dữ liệu đã có."""

import json
import uuid

from support_chat.database import write_transaction
from support_chat.repositories.models import Order, Policy, PolicyRevision, Product
from support_chat.repositories.sessions import timestamp
from support_chat.sample_policies import POLICIES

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
                session.add(Order(**data, is_fixture=True))

        for index, data in enumerate(
            [
                (
                    "Túi canvas Mây",
                    "Chiếc túi nhẹ cho những ngày thong dong. Vải canvas dày, quai rộng và ngăn trong tiện dụng.",
                    289000,
                ),
                (
                    "Bình giữ nhiệt Mây",
                    "Giữ một ngụm ấm bên bạn. Bình 500ml, nắp kín và bề mặt mịn dễ cầm.",
                    520000,
                ),
                (
                    "Sổ tay ngày mới",
                    "Dành một góc cho ý tưởng. Sổ bìa vải, 160 trang giấy kem, vừa vặn trong túi.",
                    129000,
                ),
                (
                    "Cốc gốm ban mai",
                    "Một khởi đầu chậm rãi. Cốc gốm 300ml với sắc men xanh dịu và quai cầm thoải mái.",
                    189000,
                ),
            ]
        ):
            product_id = f"sample-product-{index + 1}"
            if session.get(Product, product_id) is None:
                session.add(
                    Product(
                        id=product_id,
                        name=data[0],
                        description=data[1],
                        price_vnd=data[2],
                        image_url=f"/products/product-{index + 1}.svg",
                        active=True,
                        revision=1,
                        created_at=timestamp(),
                        updated_at=timestamp(),
                    )
                )
        for data in POLICIES:
            if session.get(Policy, data["id"]) is None:
                session.add(Policy(code=data["id"], revision=1, published_revision=1))
                session.flush()
                content = data["content"]
                if data["id"] == "payment":
                    content = "Cửa hàng hỗ trợ thanh toán khi nhận hàng (COD) và thanh toán mô phỏng cho bản thực hành. Thanh toán mô phỏng không thu tiền thật. Không gửi thông tin thẻ, mật khẩu hoặc mã OTP."
                session.add(
                    PolicyRevision(
                        id=uuid.uuid4().hex,
                        policy_code=data["id"],
                        number=1,
                        title=data["title"],
                        sections_json=json.dumps(
                            [
                                {
                                    "id": "overview",
                                    "title": data["title"],
                                    "content": content,
                                }
                            ],
                            ensure_ascii=False,
                        ),
                        author_id=None,
                        created_at=timestamp(),
                    )
                )
