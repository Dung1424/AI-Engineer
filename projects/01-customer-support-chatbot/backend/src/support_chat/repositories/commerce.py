"""Lưu sản phẩm và đơn; kiểm danh tính trong transaction, ghi đơn nguyên tử."""

import hashlib
import json
import uuid

from sqlalchemy import func, select

from support_chat.database import write_transaction
from support_chat.domain.errors import AppError, ConflictError
from support_chat.repositories.models import (
    AuditEvent,
    CheckoutRequest,
    Order,
    OrderItem,
    Product,
    User,
)
from support_chat.repositories.sessions import timestamp, validate_actor

ORDER_STATUSES = {
    "pending": "Đang chuẩn bị",
    "confirmed": "Đã xác nhận",
    "shipping": "Đang giao hàng",
    "delivered": "Đã giao hàng",
    "cancelled": "Đã hủy",
}
TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"shipping", "cancelled"},
    "shipping": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


def require_role(session, actor, role):
    user = validate_actor(session, actor)
    if user.role != role:
        raise AppError("role_not_allowed", "Bạn không có quyền thực hiện thao tác này.", 403)
    return user


def audit(session, actor, action, resource):
    session.add(
        AuditEvent(
            id=uuid.uuid4().hex,
            actor_id=actor.user_id,
            action=action,
            resource=resource,
            created_at=timestamp(),
        )
    )


def product_data(row):
    return {
        key: getattr(row, key)
        for key in (
            "id",
            "name",
            "description",
            "image_url",
            "price_vnd",
            "active",
            "revision",
            "created_at",
            "updated_at",
        )
    }


def order_data(session, row):
    result = {
        key: getattr(row, key)
        for key in (
            "code",
            "customer_id",
            "status",
            "description",
            "total_vnd",
            "shipping_fee",
            "fulfillment_status",
            "payment_method",
            "payment_status",
            "recipient_name",
            "phone",
            "address",
            "expected_delivery",
            "revision",
            "created_at",
            "updated_at",
            "is_fixture",
        )
    }
    result["items"] = [
        {
            key: getattr(item, key)
            for key in (
                "product_id",
                "name",
                "price_vnd",
                "quantity",
            )
        }
        for item in session.scalars(select(OrderItem).where(OrderItem.order_code == row.code))
    ]
    return result


class CommerceRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def products(self, offset, limit, actor=None, admin=False):
        with self.session_factory() as session:
            if admin:
                require_role(session, actor, "admin")
            query = select(Product)
            if not admin:
                query = query.where(Product.active.is_(True))
            total = session.scalar(select(func.count()).select_from(query.subquery()))
            rows = session.scalars(
                query.order_by(Product.created_at, Product.id).offset(offset).limit(limit)
            )
            return {"items": [product_data(row) for row in rows], "total": total}

    def product(self, product_id, actor=None, admin=False):
        with self.session_factory() as session:
            if admin:
                require_role(session, actor, "admin")
            row = session.get(Product, product_id)
            if row is None or (not admin and not row.active):
                raise AppError("not_found", "Không tìm thấy sản phẩm này.", 404)
            return product_data(row)

    def save_product(self, actor, payload, product_id=None):
        with write_transaction(self.session_factory) as session:
            require_role(session, actor, "admin")
            if product_id:
                row = session.get(Product, product_id)
                if row is None:
                    raise AppError("not_found", "Không tìm thấy sản phẩm này.", 404)
                if row.revision != payload.revision:
                    raise ConflictError(
                        "revision_conflict", "Sản phẩm đã thay đổi. Tải lại trước khi sửa."
                    )
                row.revision += 1
            else:
                row = Product(id=uuid.uuid4().hex, revision=1, created_at=timestamp())
                session.add(row)
            for key, value in payload.model_dump(exclude={"revision"}).items():
                setattr(row, key, value)
            row.updated_at = timestamp()
            audit(session, actor, "product_updated" if product_id else "product_created", row.id)
            session.flush()
            return product_data(row)

    def customers(self, actor, offset, limit, query):
        with self.session_factory() as session:
            require_role(session, actor, "admin")
            statement = select(User).where(User.role == "customer", User.status == "active")
            if query:
                statement = statement.where(User.email_normalized.contains(query, autoescape=True))
            total = session.scalar(select(func.count()).select_from(statement.subquery()))
            return {
                "items": [
                    {"id": r.id, "email": r.email_normalized}
                    for r in session.scalars(
                        statement.order_by(User.email_normalized).offset(offset).limit(limit)
                    )
                ],
                "total": total,
            }

    def checkout(self, actor, payload, customer_id=None):
        canonical = payload.model_dump(exclude={"request_id"})
        canonical["items"] = sorted(canonical["items"], key=lambda item: item["product_id"])
        digest = hashlib.sha256(
            json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()
        with write_transaction(self.session_factory) as session:
            user = require_role(session, actor, "admin" if customer_id else "customer")
            target = session.get(User, customer_id) if customer_id else user
            if target is None or target.role != "customer" or target.status != "active":
                raise AppError("customer_unavailable", "Khách hàng không còn khả dụng.", 404)
            previous = session.get(CheckoutRequest, (target.id, payload.request_id))
            if previous:
                if previous.request_hash != digest:
                    raise ConflictError(
                        "request_conflict", "Mã yêu cầu đã dùng cho nội dung đặt hàng khác."
                    )
                return order_data(session, session.get(Order, previous.order_code))
            products = []
            subtotal = 0
            for item in payload.items:
                product = session.get(Product, item.product_id)
                if product is None or not product.active:
                    raise ConflictError(
                        "product_unavailable", "Có sản phẩm đã ngừng bán. Kiểm tra lại giỏ hàng."
                    )
                if product.price_vnd != item.price_vnd:
                    raise ConflictError(
                        "price_changed", "Giá sản phẩm đã đổi. Cập nhật giỏ và xác nhận lại."
                    )
                products.append((product, item.quantity))
                subtotal += product.price_vnd * item.quantity
            fee = 0 if subtotal >= 500000 else 30000
            codes = session.scalars(select(Order.code)).all()
            number = (
                max(
                    [
                        int(code[4:])
                        for code in codes
                        if code.startswith("MAY-") and code[4:].isdigit()
                    ]
                    + [1000]
                )
                + 1
            )
            if number > 9999:
                raise AppError("order_capacity", "Đã đạt giới hạn mã đơn của bản local.", 409)
            now = timestamp()
            row = Order(
                code=f"MAY-{number:04d}",
                customer_id=target.id,
                email=target.email_normalized,
                is_fixture=False,
                status=ORDER_STATUSES["pending"],
                fulfillment_status="pending",
                description=", ".join(f"{p.name} × {q}" for p, q in products),
                total=str(subtotal + fee),
                total_vnd=subtotal + fee,
                shipping_fee=fee,
                expected_delivery="Trong 2–4 ngày làm việc sau khi xác nhận",
                recipient_name=payload.recipient_name,
                phone=payload.phone,
                address=payload.address,
                payment_method=payload.payment_method,
                payment_status="simulated" if payload.payment_method == "demo" else "unpaid",
                revision=1,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.flush()
            for product, quantity in products:
                session.add(
                    OrderItem(
                        id=uuid.uuid4().hex,
                        order_code=row.code,
                        product_id=product.id,
                        name=product.name,
                        price_vnd=product.price_vnd,
                        quantity=quantity,
                    )
                )
            session.add(
                CheckoutRequest(
                    customer_id=target.id,
                    request_id=payload.request_id,
                    request_hash=digest,
                    order_code=row.code,
                )
            )
            audit(session, actor, "order_created", row.code)
            session.flush()
            return order_data(session, row)

    def orders(self, actor, offset, limit, admin=False):
        with self.session_factory() as session:
            user = require_role(session, actor, "admin" if admin else "customer")
            query = select(Order)
            if not admin:
                query = query.where(Order.customer_id == user.id)
            total = session.scalar(select(func.count()).select_from(query.subquery()))
            rows = session.scalars(
                query.order_by(Order.created_at.desc(), Order.code.desc())
                .offset(offset)
                .limit(limit)
            )
            return {"items": [order_data(session, row) for row in rows], "total": total}

    def order(self, actor, code, admin=False):
        with self.session_factory() as session:
            user = require_role(session, actor, "admin" if admin else "customer")
            row = session.get(Order, code)
            if row is None or (not admin and row.customer_id != user.id):
                raise AppError("not_found", "Không tìm thấy đơn hàng này.", 404)
            return order_data(session, row)

    def update_order(self, actor, code, payload):
        with write_transaction(self.session_factory) as session:
            require_role(session, actor, "admin")
            row = session.get(Order, code)
            if row is None:
                raise AppError("not_found", "Không tìm thấy đơn hàng này.", 404)
            if row.revision != payload.revision:
                raise ConflictError("revision_conflict", "Đơn đã thay đổi. Tải lại trước khi sửa.")
            new_status = payload.fulfillment_status
            if (
                new_status != row.fulfillment_status
                and new_status not in TRANSITIONS[row.fulfillment_status]
            ):
                raise ConflictError(
                    "invalid_transition", "Không thể chuyển trạng thái đơn theo cách này."
                )
            if payload.customer_id and payload.customer_id != row.customer_id:
                target = session.get(User, payload.customer_id)
                if target is None or target.role != "customer" or target.status != "active":
                    raise AppError("customer_unavailable", "Khách hàng không còn khả dụng.", 404)
                if session.scalar(
                    select(CheckoutRequest).where(CheckoutRequest.order_code == code)
                ):
                    raise ConflictError(
                        "owner_locked",
                        "Đơn khách đã đặt giữ nguyên chủ; chỉ gán chủ cho đơn nhập riêng hoặc đơn mẫu.",
                    )
                row.customer_id, row.email = target.id, target.email_normalized
            row.fulfillment_status = new_status
            row.status = ORDER_STATUSES[new_status]
            row.expected_delivery = payload.expected_delivery
            row.revision += 1
            row.updated_at = timestamp()
            audit(session, actor, "order_updated", row.code)
            session.flush()
            return order_data(session, row)
