"""Kiểm luồng mua hàng thật trong database tạm, phân quyền và bản chính sách."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import TEST_PASSWORD, authenticate_client, new_conversation, send
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from support_chat.domain.commerce_schemas import PlaceOrder
from support_chat.repositories.models import Order, OrderItem
from support_chat.repositories.orders import OrderRepository
from support_chat.services.passwords import hash_password
from support_chat.services.store_tools import StoreTools


@pytest.fixture
def admin(app):
    app.state.services.auth.users.create("admin@example.com", hash_password(TEST_PASSWORD), "admin")
    with TestClient(app, base_url="http://localhost") as value:
        value.headers["Origin"] = "http://localhost:8010"
        value.headers["X-CSRF-Token"] = value.get("/api/v1/auth/csrf").json()["csrf_token"]
        result = value.post(
            "/api/v1/auth/login", json={"email": "admin@example.com", "password": TEST_PASSWORD}
        )
        assert result.status_code == 200
        value.headers["X-CSRF-Token"] = result.json()["csrf_token"]
        yield value


def checkout_body(product_id="sample-product-1", **extra):
    return {
        "items": [{"product_id": product_id, "quantity": 2, "price_vnd": 289000}],
        "recipient_name": "Nguyễn An",
        "phone": "0901234567",
        "address": "12 Đường Hoa, Hà Nội",
        "payment_method": "cod",
        "request_id": "checkout-test-001",
        **extra,
    }


def product_body(**extra):
    return {
        "name": "Sản phẩm thử",
        "description": "Mô tả",
        "image_url": "",
        "price_vnd": 150000,
        "active": True,
        **extra,
    }


def test_customer_checkout_is_scoped_and_tool_sees_same_order(client, app):
    result = client.post("/api/v1/orders", json=checkout_body())
    assert result.status_code == 201, result.text
    order = result.json()
    assert order["total_vnd"] == 578000 and order["shipping_fee"] == 0
    assert order["payment_status"] == "unpaid" and not order["is_fixture"]
    assert order["items"][0]["quantity"] == 2
    assert client.get(f"/api/v1/orders/{order['code']}").json() == order
    actor = app.state.services.auth.authenticate(client.cookies.get("support_session"))
    found = StoreTools(OrderRepository(app.state.session_factory)).execute(
        "lookup_order", {"order_code": order["code"]}, actor
    )
    assert found.data["total"] == "578000" and found.data["revision"] == 1
    with TestClient(app, base_url="http://localhost") as other:
        authenticate_client(other, "other@example.com")
        assert other.get(f"/api/v1/orders/{order['code']}").status_code == 404
        assert other.get("/api/v1/orders").json()["total"] == 0


def test_checkout_shipping_and_demo_are_honest(client):
    body = checkout_body(payment_method="demo")
    body["items"][0]["quantity"] = 1
    result = client.post("/api/v1/orders", json=body).json()
    assert result["total_vnd"] == 319000 and result["shipping_fee"] == 30000
    assert result["payment_status"] == "simulated"


@pytest.mark.parametrize(
    "extra", [{"total_vnd": 1}, {"customer_id": "other"}, {"payment_status": "paid"}]
)
def test_checkout_does_not_accept_client_money_owner_or_payment(client, extra):
    assert client.post("/api/v1/orders", json=checkout_body(**extra)).status_code == 422


def test_bad_price_or_unavailable_product_rolls_back_whole_order(client, app):
    body = checkout_body()
    body["items"].append({"product_id": "missing", "price_vnd": 100, "quantity": 1})
    assert client.post("/api/v1/orders", json=body).status_code == 409
    body = checkout_body()
    body["items"][0]["price_vnd"] = 1
    assert client.post("/api/v1/orders", json=body).json()["error"]["code"] == "price_changed"
    with app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Order)) == 2
        assert session.scalar(select(func.count()).select_from(OrderItem)) == 0


def test_retry_is_same_order_and_conflicting_retry_rejected(client, app):
    body = checkout_body()
    first = client.post("/api/v1/orders", json=body).json()
    assert client.post("/api/v1/orders", json=body).json() == first
    body["items"][0]["quantity"] = 3
    assert client.post("/api/v1/orders", json=body).json()["error"]["code"] == "request_conflict"
    with app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(OrderItem)) == 1


def test_two_concurrent_checkouts_replay_one_order(client, app):
    actor = app.state.services.auth.authenticate(client.cookies.get("support_session"))
    payload = PlaceOrder.model_validate(checkout_body())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda _: app.state.services.commerce.checkout(actor, payload), range(2))
        )
    assert results[0]["code"] == results[1]["code"]
    assert client.get("/api/v1/orders").json()["total"] == 1


def test_admin_products_enforce_revisions_and_storefront_visibility(client, admin):
    assert client.post("/api/v1/admin/products", json=product_body()).status_code == 403
    created = admin.post("/api/v1/admin/products", json=product_body()).json()
    path = f"/api/v1/admin/products/{created['id']}"
    changed = admin.patch(path, json=product_body(active=False, revision=1))
    assert changed.status_code == 200
    assert admin.patch(path, json=product_body(revision=1)).status_code == 409
    assert client.get(f"/api/v1/products/{created['id']}").status_code == 404
    assert admin.get(path).json()["active"] is False
    assert client.get("/api/v1/admin/orders").status_code == 403
    assert client.get("/api/v1/admin/policies").status_code == 403


def test_admin_order_update_uses_revision_and_safe_status_transitions(client, admin):
    order = client.post("/api/v1/orders", json=checkout_body()).json()
    path = f"/api/v1/admin/orders/{order['code']}"
    assert (
        admin.patch(
            path,
            json={"revision": 1, "fulfillment_status": "delivered", "expected_delivery": "Hôm nay"},
        ).status_code
        == 409
    )
    changed = admin.patch(
        path,
        json={"revision": 1, "fulfillment_status": "confirmed", "expected_delivery": "Ngày mai"},
    )
    assert changed.status_code == 200 and changed.json()["revision"] == 2
    assert client.get(f"/api/v1/orders/{order['code']}").json()["status"] == "Đã xác nhận"
    assert (
        admin.patch(
            path, json={"revision": 1, "fulfillment_status": "confirmed", "expected_delivery": ""}
        ).status_code
        == 409
    )


def test_admin_creates_order_for_existing_customer(client, admin):
    customer = client.get("/api/v1/auth/me").json()
    result = admin.post(
        "/api/v1/admin/orders", json={**checkout_body(), "customer_id": customer["id"]}
    )
    assert result.status_code == 201
    assert client.get("/api/v1/orders").json()["items"][0]["code"] == result.json()["code"]
    assert (
        admin.get("/api/v1/admin/customers?query=customer").json()["items"][0]["id"]
        == customer["id"]
    )


def test_policy_draft_is_private_and_publication_dynamic(client, admin, app):
    payload = {
        "code": "warranty",
        "title": "Bảo hành",
        "sections": [{"id": "duration", "title": "Thời hạn", "content": "Bảo hành 12 tháng."}],
    }
    created = admin.post("/api/v1/admin/policies", json=payload)
    assert created.status_code == 201
    assert all(row["id"] != "warranty" for row in client.get("/api/v1/store").json()["policies"])
    published = admin.post(
        "/api/v1/admin/policies/warranty/publish", json={"revision": 1, "number": 1}
    )
    assert published.status_code == 200
    tools = StoreTools(OrderRepository(app.state.session_factory))
    snapshot = tools.execute("get_store_policy", {"topic": "warranty"}).source
    assert snapshot["items"][0]["revision"] == 1
    assert (
        "warranty"
        in tools.definitions()[0]["function"]["parameters"]["properties"]["topic"]["enum"]
    )
    payload["sections"][0]["content"] = "Bảo hành 24 tháng."
    changed = admin.patch("/api/v1/admin/policies/warranty", json={**payload, "revision": 2})
    assert changed.status_code == 200
    assert (
        "12 tháng"
        in tools.execute("get_store_policy", {"topic": "warranty"}).data["policies"][0]["content"]
    )
    assert (
        admin.post(
            "/api/v1/admin/policies/warranty/publish", json={"revision": 2, "number": 2}
        ).status_code
        == 409
    )
    assert (
        admin.post(
            "/api/v1/admin/policies/warranty/publish", json={"revision": 3, "number": 2}
        ).status_code
        == 200
    )
    assert (
        "24 tháng"
        in tools.execute("get_store_policy", {"topic": "warranty"}).data["policies"][0]["content"]
    )
    assert "12 tháng" in snapshot["items"][0]["content"]
    assert len(admin.get("/api/v1/admin/policies/warranty/revisions").json()["history"]) == 2


def test_product_changes_do_not_rewrite_order_snapshots(client, admin):
    order = client.post("/api/v1/orders", json=checkout_body()).json()
    admin.patch(
        "/api/v1/admin/products/sample-product-1",
        json=product_body(name="Tên mới", price_vnd=999000, revision=1),
    )
    assert client.get(f"/api/v1/orders/{order['code']}").json()["items"] == order["items"]
    assert client.post("/api/v1/orders", json=checkout_body()).json()["code"] == order["code"]


def test_staff_does_not_get_store_management_by_role(app):
    app.state.services.auth.users.create("staff@example.com", hash_password(TEST_PASSWORD), "staff")
    with TestClient(app, base_url="http://localhost") as value:
        value.headers["Origin"] = "http://localhost:8010"
        value.headers["X-CSRF-Token"] = value.get("/api/v1/auth/csrf").json()["csrf_token"]
        login = value.post(
            "/api/v1/auth/login", json={"email": "staff@example.com", "password": TEST_PASSWORD}
        ).json()
        value.headers["X-CSRF-Token"] = login["csrf_token"]
        assert value.get("/api/v1/admin/products").status_code == 403
        assert value.get("/api/v1/orders").status_code == 403
        assert value.post("/api/v1/orders", json=checkout_body()).status_code == 403


def test_old_chat_sources_survive_policy_publication(client, admin):
    conversation_id = new_conversation(client)
    reply = send(client, conversation_id, "Chính sách đổi trả thế nào?").json()
    sources = reply["message"]["sources"]
    policy = next(
        p for p in admin.get("/api/v1/admin/policies").json()["items"] if p["code"] == "returns"
    )
    payload = {
        "code": "returns",
        "title": "Đổi trả mới",
        "revision": policy["revision"],
        "sections": [{"id": "overview", "title": "Thời hạn", "content": "Đổi trả 14 ngày."}],
    }
    saved = admin.patch("/api/v1/admin/policies/returns", json=payload).json()
    admin.post(
        "/api/v1/admin/policies/returns/publish",
        json={"revision": saved["revision"], "number": saved["history"][0]["number"]},
    )
    history = client.get(f"/api/v1/conversations/{conversation_id}").json()
    assert history["messages"][-1]["sources"] == sources
    assert "7 ngày" in str(sources) and "14 ngày" not in str(sources)


@pytest.mark.parametrize("mutation", ["duplicate", "quantity", "blank", "image", "price_bool"])
def test_invalid_store_inputs_are_rejected(client, admin, mutation):
    if mutation in {"duplicate", "quantity"}:
        body = checkout_body()
        if mutation == "duplicate":
            body["items"].append(dict(body["items"][0]))
        else:
            body["items"][0]["quantity"] = -1
        assert client.post("/api/v1/orders", json=body).status_code == 422
        assert (
            admin.post(
                "/api/v1/admin/orders", json={**body, "customer_id": "some-customer"}
            ).status_code
            == 422
        )
    else:
        body = product_body()
        body[{"blank": "name", "image": "image_url", "price_bool": "price_vnd"}[mutation]] = {
            "blank": "   ",
            "image": "javascript:alert(1)",
            "price_bool": True,
        }[mutation]
        assert admin.post("/api/v1/admin/products", json=body).status_code == 422


def test_anonymous_catalog_works_and_checkout_is_protected(app):
    with TestClient(app, base_url="http://localhost") as anonymous:
        assert anonymous.get("/api/v1/products").json()["total"] == 4
        assert anonymous.get("/api/v1/orders").status_code == 401
        assert anonymous.get("/api/v1/admin/products").status_code == 401
        anonymous.headers["Origin"] = "http://localhost:8010"
        assert anonymous.post("/api/v1/orders", json=checkout_body()).status_code == 401


def test_revoked_account_cannot_finish_checkout(client, app):
    from support_chat.domain.errors import AuthenticationError

    actor = app.state.services.auth.authenticate(client.cookies.get("support_session"))
    app.state.services.auth.users.disable("customer@example.com")
    with pytest.raises(AuthenticationError):
        app.state.services.commerce.checkout(actor, PlaceOrder.model_validate(checkout_body()))
