import numpy as np
import pytest
from conftest import ask, build, upload
from sqlalchemy import select

from document_rag.database import write_transaction
from document_rag.domain.entities import EncodedCorpus
from document_rag.domain.errors import ConflictError
from document_rag.domain.schemas import GenerationDraft
from document_rag.providers.lexical import TfidfEmbedder
from document_rag.repositories.models import IndexSnapshot, Workspace


def owner_id(app):
    with app.state.session_factory() as session:
        return session.scalar(select(Workspace.id))


def test_retrieval_and_quotes_are_from_actual_context(client, indexed):
    response = ask(client)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["mode"] == "extractive" and result["abstained"] is False
    assert "7 ngày" in result["answer"]
    for source in result["citations"]:
        assert source["chunk_id"] in result["context_ids"]
        assert (
            indexed["pages"][source["page"] - 1][source["start"] : source["end"]] == source["quote"]
        )
    assert [row["stage"] for row in result["trace"]] == ["retrieve", "generate", "validate"]


def test_unknown_terms_abstain_without_calling_generator(client, app, indexed):
    class Never:
        def generate(self, *args):
            raise AssertionError("Không được gọi generator khi rỗng context.")

    app.state.answering.generators["ollama"] = Never()
    response = ask(client, question="xyzunknowntermzzzz", mode="ollama").json()
    assert (
        response["abstained"] is True
        and response["citations"] == []
        and response["retrieved"] == []
    )


def test_missing_stale_index_and_wrong_dimension(client, app, indexed):
    upload(client, name="new.md", text="Nội dung bổ sung về giao hàng.")
    assert ask(client).json()["error"]["code"] == "index_stale"
    build(client)
    with write_transaction(app.state.session_factory) as session:
        index = session.scalar(select(IndexSnapshot))
        index.vector_bytes = b"bad"
    assert ask(client).json()["error"]["code"] == "invalid_index"


def test_document_filter_applied_before_ranking(client, indexed):
    other = upload(client, name="shipping.md", text="Giao hàng tiêu chuẩn trong 2 ngày.").json()[
        "document"
    ]
    build(client)
    result = ask(client, question="Giao hàng trong bao lâu?", document_ids=[other["id"]]).json()
    assert result["retrieved"] and all(
        hit["document_id"] == other["id"] for hit in result["retrieved"]
    )


def test_index_publish_rejects_corpus_changed_during_encoding(client, app, indexed):
    owner = owner_id(app)
    revision, previous, chunks = app.state.library_repository.corpus(owner)
    encoded = TfidfEmbedder().build([row["text"] for row in chunks])
    upload(client, name="new.md", text="Một tài liệu khác với thông tin mới.")
    with pytest.raises(ConflictError):
        app.state.indexes.publish(owner, revision, previous, chunks, encoded)
    assert client.get("/api/v1/workspace").json()["index"]["id"] == previous


def test_concurrent_index_publish_does_not_overwrite_newer_snapshot(client, app, indexed):
    owner = owner_id(app)
    revision, previous, chunks = app.state.library_repository.corpus(owner)
    encoded = TfidfEmbedder().build([row["text"] for row in chunks])
    first = app.state.indexes.publish(owner, revision, previous, chunks, encoded)
    with pytest.raises(ConflictError):
        app.state.indexes.publish(owner, revision, previous, chunks, encoded)
    assert client.get("/api/v1/workspace").json()["index"]["id"] == first["id"]


def test_citation_in_retrieved_but_not_context_is_rejected(client, app):
    upload(client, text="Tài liệu một về đổi trả.")
    upload(client, name="two.md", text="Tài liệu hai về giao hàng.")

    class Controlled:
        def build(self, texts):
            return EncodedCorpus(
                np.array([[1, 0], [0.5, 0.8660254]], dtype="<f4"),
                {"backend": "tfidf", "dimension": 2},
            )

        def query(self, *args):
            return np.array([1, 0])

    app.state.indexing.embedders["tfidf"] = Controlled()
    build(client)
    owner = owner_id(app)
    snapshot = app.state.indexes.query_snapshot(owner, [])
    excluded = snapshot.chunks[1]["id"]

    class WrongSource:
        def generate(self, question, context):
            assert len(context) == 1 and context[0]["id"] != excluded
            return GenerationDraft(
                answer="Trả lời với nguồn sai.", citation_ids=[excluded], abstained=False
            )

    app.state.answering.generators["ollama"] = WrongSource()
    response = ask(client, mode="ollama", top_k=2, min_score=0.6)
    assert response.status_code == 502 and response.json()["error"]["code"] == "invalid_citations"


@pytest.mark.parametrize("kind", ["repeated", "unknown", "abstained"])
def test_invalid_citation_shapes_fail(client, app, indexed, kind):
    class Invalid:
        def generate(self, question, context):
            known = context[0]["id"]
            ids = (
                [known, known]
                if kind == "repeated"
                else ["invented"]
                if kind == "unknown"
                else [known]
            )
            return GenerationDraft(
                answer="Một câu trả lời.", citation_ids=ids, abstained=kind == "abstained"
            )

    app.state.answering.generators["ollama"] = Invalid()
    assert ask(client, mode="ollama").status_code == 502


def test_source_deleted_while_model_runs_never_commits_reply(client, app, indexed):
    owner = owner_id(app)

    class DeleteDuringGeneration:
        def generate(self, question, context):
            app.state.library_repository.delete(owner, indexed["id"])
            return GenerationDraft(
                answer="Kết quả cũ.", citation_ids=[context[0]["id"]], abstained=False
            )

    app.state.answering.generators["ollama"] = DeleteDuringGeneration()
    response = ask(client, mode="ollama")
    assert response.status_code == 409
    assert client.get("/api/v1/questions").json()["total"] == 0


def test_new_source_while_generating_rejects_old_snapshot(client, app, indexed):
    owner = owner_id(app)

    class ModifyDuringGeneration:
        def generate(self, question, context):
            app.state.library.upload(owner, "updated.txt", b"New content is here.")
            return GenerationDraft(
                answer="Kết quả cũ.", citation_ids=[context[0]["id"]], abstained=False
            )

    app.state.answering.generators["ollama"] = ModifyDuringGeneration()
    response = ask(client, mode="ollama")
    assert response.status_code == 409
    assert client.get("/api/v1/questions").json()["items"][0]["status"] == "failed"


def test_semantic_mode_does_not_silently_fallback(client, indexed):
    response = client.post("/api/v1/indexes", json={"backend": "sentence_transformers"})
    assert (
        response.status_code == 503 and response.json()["error"]["code"] == "embedding_not_prepared"
    )
    assert client.get("/api/v1/workspace").json()["index"]["backend"] == "tfidf"
