from concurrent.futures import ThreadPoolExecutor
from threading import Event

from conftest import ask, build
from sqlalchemy import select

from document_rag.database import write_transaction
from document_rag.domain.errors import ProviderError
from document_rag.domain.schemas import AskRequest, GenerationDraft
from document_rag.repositories.models import Question, Workspace


def test_idempotency_and_payload_conflict(client, indexed):
    first = ask(client).json()
    repeated = ask(client).json()
    assert first["id"] == repeated["id"] and repeated["replayed"] is True
    assert client.get("/api/v1/questions").json()["total"] == 1
    assert ask(client, top_k=1).status_code == 409
    build(client)
    assert ask(client).status_code == 409


def test_failed_query_can_retry_same_key_without_duplicate(client, app, indexed):
    class Flaky:
        calls = 0

        def generate(self, question, context):
            self.calls += 1
            if self.calls == 1:
                raise ProviderError("temporary_error", "Lỗi tạm thời.")
            return GenerationDraft(
                answer="Được đổi trả trong 7 ngày.",
                citation_ids=[context[0]["id"]],
                abstained=False,
            )

    provider = Flaky()
    app.state.answering.generators["ollama"] = provider
    assert ask(client, mode="ollama").status_code == 503
    assert ask(client, mode="ollama").status_code == 200
    assert provider.calls == 2 and client.get("/api/v1/questions").json()["total"] == 1


def test_pending_query_blocks_duplicate_but_not_other_database_work(client, app, indexed):
    entered, release = Event(), Event()

    class Slow:
        def generate(self, question, context):
            entered.set()
            assert release.wait(5)
            return GenerationDraft(
                answer="Được đổi trả 7 ngày.", citation_ids=[context[0]["id"]], abstained=False
            )

    app.state.answering.generators["ollama"] = Slow()
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(ask, client, mode="ollama")
        try:
            assert entered.wait(3)
            assert ask(client, mode="ollama").status_code == 409
            assert ask(client, mode="ollama", request_id="another-request-001").status_code == 409
            assert client.get("/api/v1/documents").status_code == 200
        finally:
            release.set()
        assert future.result().status_code == 200


def test_expired_question_replaces_attempt_token(client, app, indexed):
    with app.state.session_factory() as session:
        owner = session.scalar(select(Workspace.id))
    snapshot = app.state.indexes.query_snapshot(owner, [])
    request = AskRequest(
        question="Đổi trả thế nào?", request_id="expired-request-001", mode="extractive"
    )
    first = app.state.questions.reserve(owner, request, snapshot)
    with write_transaction(app.state.session_factory) as session:
        session.get(Question, first.question_id).lease_expires_at = "2000-01-01T00:00:00+00:00"
    second = app.state.questions.reserve(owner, request, snapshot)
    assert first.question_id == second.question_id and first.attempt_token != second.attempt_token


def test_question_schema_and_missing_model(client, indexed):
    assert ask(client, question=" ", request_id="bad").status_code == 422
    assert ask(client, min_score=1.1).status_code == 422
    assert ask(client, top_k=True).status_code == 422
    assert ask(client, provider_url="http://evil").status_code == 422
    response = ask(client, mode="ollama")
    assert (
        response.status_code == 503 and response.json()["error"]["code"] == "model_not_configured"
    )
