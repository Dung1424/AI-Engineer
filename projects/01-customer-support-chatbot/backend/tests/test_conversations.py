import pytest
from conftest import new_conversation, send
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from support_chat.main import create_app
from support_chat.repositories.models import Message, Ticket, Turn


def test_crud_pagination_and_cascade(client, app):
    first, second = new_conversation(client), new_conversation(client)
    response = client.get("/api/v1/conversations?limit=1&offset=0").json()
    assert response["total"] == 2 and len(response["items"]) == 1
    assert (
        client.patch(f"/api/v1/conversations/{first}", json={"title": "Câu hỏi đổi trả"}).json()[
            "title"
        ]
        == "Câu hỏi đổi trả"
    )
    assert send(client, first).status_code == 200
    assert client.delete(f"/api/v1/conversations/{first}").status_code == 204
    assert client.get(f"/api/v1/conversations/{first}").status_code == 404
    with app.state.session_factory() as session:
        for model in [Message, Turn, Ticket]:
            assert session.scalar(select(func.count()).select_from(model)) == 0
    assert client.get(f"/api/v1/conversations/{second}").status_code == 200


def test_browser_isolation_for_every_mutation(client, settings):
    conversation_id = new_conversation(client)
    assistant_id = send(client, conversation_id).json()["message"]["id"]
    with TestClient(create_app(settings), base_url="http://localhost") as stranger:
        from conftest import authenticate_client

        authenticate_client(stranger, "other@example.com")
        assert stranger.get("/api/v1/conversations").json()["total"] == 0
        path = f"/api/v1/conversations/{conversation_id}"
        for method, url, body in [
            ("get", path, None),
            ("delete", path, None),
            ("patch", path, {"title": "Đổi tên"}),
            ("post", path + "/messages", {"content": "Xin chào", "request_id": "stranger-001"}),
            ("post", path + "/handoff", {"reason": "Hỗ trợ"}),
            ("post", path + "/resume", {}),
            ("patch", path + f"/messages/{assistant_id}/feedback", {"rating": 1}),
        ]:
            response = stranger.request(method.upper(), url, json=body)
            assert response.status_code == 404, response.text


@pytest.mark.parametrize(
    "payload",
    [
        {"content": " ", "request_id": "valid-request"},
        {"content": "Hi", "request_id": "bad"},
        {"content": "x" * 2001, "request_id": "valid-request"},
        {"content": True, "request_id": "valid-request"},
        {"content": "Hi", "request_id": "valid-request", "provider_url": "http://evil"},
    ],
)
def test_message_schema(client, payload):
    conversation_id = new_conversation(client)
    assert (
        client.post(f"/api/v1/conversations/{conversation_id}/messages", json=payload).status_code
        == 422
    )


def test_handoff_reuses_waiting_ticket_and_routes_messages_without_bot(client):
    conversation_id = new_conversation(client)
    path = f"/api/v1/conversations/{conversation_id}"
    first = client.post(path + "/handoff", json={"reason": "Tôi cần nhân viên"}).json()
    second = client.post(path + "/handoff", json={"reason": "Gửi lại yêu cầu"}).json()
    assert first["id"] == second["id"] and first["status"] == "waiting"
    assert (
        send(client, conversation_id, request_id="support-message-001").json()["message"]["turn_id"]
        is None
    )
    assert client.post(path + "/resume", json={}).json()["status"] == "active"
    assert send(client, conversation_id).status_code == 200
    assert client.get(path).json()["ticket"]["status"] == "cancelled"


def test_feedback_only_owned_assistant_messages(client):
    conversation_id = new_conversation(client)
    reply = send(client, conversation_id).json()["message"]
    path = f"/api/v1/conversations/{conversation_id}"
    assert (
        client.patch(path + f"/messages/{reply['id']}/feedback", json={"rating": 1}).json()[
            "rating"
        ]
        == 1
    )
    assert (
        client.patch(path + f"/messages/{reply['id']}/feedback", json={"rating": None}).json()[
            "rating"
        ]
        is None
    )
    assert (
        client.patch(path + f"/messages/{reply['id']}/feedback", json={"rating": 2}).status_code
        == 422
    )
    user_id = client.get(path).json()["messages"][0]["id"]
    assert (
        client.patch(path + f"/messages/{user_id}/feedback", json={"rating": 1}).status_code == 404
    )


def test_origin_body_and_session_cookie(client):
    response = client.get("/api/v1/conversations")
    cookie = response.headers.get("set-cookie", "")
    # Cookie có thể đã có từ fixture request khác; token không xuất hiện trong JSON.
    if cookie:
        assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert (
        client.post(
            "/api/v1/conversations",
            json={"provider": "demo"},
            headers={"Origin": "https://evil.example"},
        ).status_code
        == 403
    )
    assert client.post("/api/v1/conversations", content=b"x" * 17000).status_code == 413
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-request-id"]


def test_no_implicit_fallback_to_demo(client):
    conversation_id = new_conversation(client, "ollama")
    response = send(client, conversation_id)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_not_configured"
    detail = client.get(f"/api/v1/conversations/{conversation_id}").json()
    assert len(detail["messages"]) == 1 and detail["messages"][0]["turn_status"] == "failed"


def test_feedback_does_not_coerce_boolean(client):
    conversation_id = new_conversation(client)
    message_id = send(client, conversation_id).json()["message"]["id"]
    response = client.patch(
        f"/api/v1/conversations/{conversation_id}/messages/{message_id}/feedback",
        json={"rating": True},
    )
    assert response.status_code == 422


def test_user_title_is_preserved_on_first_send(client):
    conversation_id = new_conversation(client)
    path = f"/api/v1/conversations/{conversation_id}"
    client.patch(path, json={"title": "Hỗ trợ đơn của tôi"})
    assert send(client, conversation_id).status_code == 200
    assert client.get(path).json()["title"] == "Hỗ trợ đơn của tôi"


def test_unexpected_errors_return_safe_json(client, app, monkeypatch, caplog):
    def broken_list(*args):
        raise RuntimeError("sensitive-debug-value")

    monkeypatch.setattr(app.state.services.conversations, "list", broken_list)
    response = client.get("/api/v1/conversations")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "sensitive-debug-value" not in response.text
    assert "sensitive-debug-value" not in caplog.text
