from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from conftest import new_conversation, send
from sqlalchemy import func, select

from support_chat.database import write_transaction
from support_chat.domain.entities import BotReply
from support_chat.domain.errors import ConflictError, ProviderError
from support_chat.repositories.models import Message, Turn
from support_chat.repositories.turns import TurnRepository


def test_idempotent_send_and_mismatched_payload(client):
    conversation_id = new_conversation(client)
    first = send(client, conversation_id).json()
    repeated = send(client, conversation_id).json()
    assert first["message"]["id"] == repeated["message"]["id"]
    assert repeated["replayed"] is True
    detail = client.get(f"/api/v1/conversations/{conversation_id}").json()
    assert len(detail["messages"]) == 2
    assert send(client, conversation_id, "Nội dung khác cùng key").status_code == 409


def test_provider_failure_retry_keeps_single_user_message(client, app):
    class FlakyProvider:
        calls = 0

        def reply(self, history, actor=None):
            self.calls += 1
            if self.calls == 1:
                raise ProviderError("provider_timeout", "Hết thời gian.")
            return BotReply("Đã thử lại thành công.")

    provider = FlakyProvider()
    app.state.services.chat.providers["demo"] = provider
    conversation_id = new_conversation(client)
    assert send(client, conversation_id).status_code == 503
    assert send(client, conversation_id).status_code == 200
    messages = client.get(f"/api/v1/conversations/{conversation_id}").json()["messages"]
    assert len(messages) == 2 and messages[0]["role"] == "user"
    assert provider.calls == 2


def test_inflight_request_rejects_overlap_without_holding_database_lock(client, app):
    entered, release = Event(), Event()

    class SlowProvider:
        def reply(self, history, actor=None):
            entered.set()
            assert release.wait(5)
            return BotReply("Đã xử lý.")

    app.state.services.chat.providers["demo"] = SlowProvider()
    conversation_id = new_conversation(client)
    path = f"/api/v1/conversations/{conversation_id}"
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(send, client, conversation_id)
        try:
            assert entered.wait(3)
            assert send(client, conversation_id).status_code == 409
            assert send(client, conversation_id, request_id="different-key-001").status_code == 409
            assert client.delete(path).status_code == 409
            assert client.post(path + "/handoff", json={"reason": "Cần hỗ trợ"}).status_code == 200
            # Tạo một hội thoại khác vẫn ghi được DB trong khi model đang chờ.
            assert new_conversation(client) != conversation_id
        finally:
            release.set()
        assert future.result().status_code == 409


def test_expired_attempt_can_resume_and_old_result_is_rejected(client, app):
    conversation_id = new_conversation(client)
    with app.state.session_factory() as session:
        from support_chat.repositories.models import Conversation

        owner_id = session.get(Conversation, conversation_id).owner_id
    repository = TurnRepository(app.state.session_factory, 150)
    first = repository.reserve(conversation_id, owner_id, "expired-request-001", "Xin chào")
    with write_transaction(app.state.session_factory) as session:
        session.get(Turn, first.turn_id).lease_expires_at = "2000-01-01T00:00:00+00:00"
    resumed = repository.reserve(conversation_id, owner_id, "expired-request-001", "Xin chào")
    assert resumed.attempt_token != first.attempt_token
    with pytest.raises(ConflictError):
        repository.complete(conversation_id, owner_id, first, BotReply("Kết quả cũ"))
    repository.complete(conversation_id, owner_id, resumed, BotReply("Kết quả mới"))
    with app.state.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Message)) == 2


def test_history_only_contains_completed_pairs_and_is_bounded(client, app):
    conversation_id = new_conversation(client)
    send(client, conversation_id, request_id="history-completed-001")
    app.state.services.chat.providers["demo"] = type(
        "Failing",
        (),
        {"reply": lambda self, history, actor=None: (_ for _ in ()).throw(ProviderError())},
    )()
    assert (
        send(client, conversation_id, "Tin nhắn thất bại", "history-failed-001").status_code == 503
    )
    captured = []

    class Capture:
        def reply(self, history, actor=None):
            captured.extend(history)
            return BotReply("Đã nhận")

    app.state.services.chat.providers["demo"] = Capture()
    assert send(client, conversation_id, "Câu tiếp theo", "history-next-001").status_code == 200
    assert [row["role"] for row in captured] == ["user", "assistant", "user"]
    assert all(row["content"] != "Tin nhắn thất bại" for row in captured)
