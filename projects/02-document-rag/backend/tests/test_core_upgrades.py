"""Kiểm thử nâng cấp lõi RAG: hybrid rescue, chunking TXT/PDF, span, incremental index và reranker."""

import hashlib
import json

import httpx
import numpy as np
import pytest
from conftest import upload
from pydantic import SecretStr
from sqlalchemy import select

from document_rag.cli import migration_head
from document_rag.domain.entities import EncodedCorpus, QuerySnapshot
from document_rag.domain.errors import ProviderError
from document_rag.providers.cloudflare import (
    CloudflareReranker,
    evidence_spans,
)
from document_rag.providers.cloudflare_client import CloudflareClient
from document_rag.repositories.models import Workspace
from document_rag.services.chunking import split_pages
from document_rag.services.retrieval import RetrievalService


def test_plain_text_and_pdf_headings_build_section_paths():
    text = (
        "Chương 1: Quy định chung\n"
        "Mục 1.1: Phạm vi áp dụng\n"
        "Áp dụng cho toàn bộ thành viên đang hoạt động.\n\n"
        "Điều 2. Phí hủy lịch\n"
        "Hủy trước 6 giờ được hoàn 100% phí đặt chỗ.\n\n"
        "QUY ĐỊNH BỔ SUNG\n"
        "Mọi thắc mắc liên hệ bộ phận hỗ trợ."
    )
    chunks = split_pages("plain", "Quy định", hashlib.sha256(text.encode()).hexdigest(), [text])
    assert len(chunks) >= 3
    for chunk in chunks:
        assert text[chunk["start"] : chunk["end"]] == chunk["text"]
        assert chunk["section_path"]
    assert any("Chương 1: Quy định chung" in chunk["section_path"] for chunk in chunks)
    assert any("Điều 2. Phí hủy lịch" in chunk["section_path"] for chunk in chunks)
    assert any("QUY ĐỊNH BỔ SUNG" in chunk["section_path"] for chunk in chunks)


def test_evidence_spans_preserve_abbreviations_tables_and_distinct_sections():
    context = [
        {
            "id": "c1",
            "title": "Quy định",
            "page": 1,
            "section_path": "Gói A",
            "text": (
                "Chi nhánh tại TP. HCM do ThS. Minh phụ trách. Điều 1. Phí hủy: 0%.\n"
                "| Gói | Phí hủy | Ghi chú |\n"
                "| --- | --- | --- |\n"
                "| Gói A | 0% | Hủy trước 6 giờ. Hoàn đủ tiền. |\n"
            ),
        },
        {
            "id": "c2",
            "title": "Quy định",
            "page": 1,
            "section_path": "Gói B",
            "text": "Điều 1. Phí hủy: 0%.",
        },
    ]
    sources, known = evidence_spans(context)
    quotes_c1 = [span["text"] for span in sources[0]["spans"]]
    assert "Chi nhánh tại TP. HCM do ThS. Minh phụ trách." in quotes_c1
    assert "Điều 1. Phí hủy: 0%." in quotes_c1
    assert "| Gói A | 0% | Hủy trước 6 giờ. Hoàn đủ tiền. |" in quotes_c1
    # Cùng câu nhưng khác section_path vẫn được giữ để không mất trích dẫn của mục khác.
    assert [span["text"] for span in sources[1]["spans"]] == ["Điều 1. Phí hủy: 0%."]
    assert len(known) == len(quotes_c1) + 1


def test_hybrid_rescues_exact_code_below_cosine_threshold_but_still_abstains_noise():
    class LowCosine:
        def query(self, *args):
            return np.array([1.0, 0.0])

    chunks = [
        {
            "id": "doc:0",
            "document_id": "doc",
            "page": 1,
            "ordinal": 0,
            "start": 0,
            "end": 42,
            "text": "Hợp đồng mã HD-2026-09 có hiệu lực 12 tháng.",
            "title": "Hợp đồng",
            "section_path": "Danh mục",
            "document_sha256": "abc",
        },
        {
            "id": "doc:1",
            "document_id": "doc",
            "page": 1,
            "ordinal": 1,
            "start": 43,
            "end": 90,
            "text": "Giờ làm việc từ thứ hai đến thứ sáu hàng tuần.",
            "title": "Hợp đồng",
            "section_path": "Chung",
            "document_sha256": "abc",
        },
    ]
    # Cosine chỉ 0.10 (< min_score 0.18), nhưng khớp chính xác mã HD-2026-09.
    matrix = np.array([[0.10, 0.995], [0.10, 0.995]], dtype="<f4")
    snapshot = QuerySnapshot("idx", 1, {"backend": "cloudflare"}, matrix, chunks)
    service = RetrievalService({"cloudflare": LowCosine()}, 5000)

    metrics = {}
    _, context = service.search(snapshot, "Thời hạn hợp đồng HD-2026-09?", 2, 0.18, metrics)
    assert [item["id"] for item in context] == ["doc:0"]
    assert metrics["lexical_rescued_count"] == 1

    # Câu hỏi không liên quan không được cứu nhầm.
    noise_metrics = {}
    _, empty_context = service.search(
        snapshot, "Dự báo thời tiết cuối tuần?", 2, 0.18, noise_metrics
    )
    assert empty_context == []


def test_incremental_indexing_reuses_unchanged_vectors_and_reembeds_on_model_change(client, app):
    class CountingEmbedder:
        def __init__(self, model="bge-m3"):
            self.model = model
            self.calls = []

        def can_reuse(self, recipe):
            return (
                recipe.get("backend") == "cloudflare"
                and recipe.get("recipe_version") == 1
                and recipe.get("model") == self.model
            )

        def build(self, texts):
            self.calls.append(list(texts))
            vectors = np.array(
                [[float(len(text) % 7 + 1), float(index + 1)] for index, text in enumerate(texts)],
                dtype="<f4",
            )
            return EncodedCorpus(
                vectors,
                {
                    "backend": "cloudflare",
                    "recipe_version": 1,
                    "model": self.model,
                    "dimension": 2,
                },
            )

    embedder = CountingEmbedder()
    app.state.indexing.embedders["cloudflare"] = embedder
    first_doc = upload(client, name="one.md", text="# Mục 1\nNội dung tài liệu đầu tiên.").json()[
        "document"
    ]
    first_build = client.post("/api/v1/indexes", json={"backend": "cloudflare"}).json()
    assert first_build["reused_chunks"] == 0 and first_build["embedded_chunks"] == 1
    assert len(embedder.calls) == 1

    second_doc = upload(client, name="two.md", text="# Mục 2\nNội dung tài liệu thứ hai.").json()[
        "document"
    ]
    second_build = client.post("/api/v1/indexes", json={"backend": "cloudflare"}).json()
    assert second_build["reused_chunks"] == 1 and second_build["embedded_chunks"] == 1
    assert len(embedder.calls) == 2 and len(embedder.calls[1]) == 1

    # Xóa tài liệu thứ hai: chỉ cần tái dùng vector tài liệu đầu, 0 lần gọi embedder.
    assert client.delete(f"/api/v1/documents/{second_doc['id']}").status_code == 204
    third_build = client.post("/api/v1/indexes", json={"backend": "cloudflare"}).json()
    assert third_build["reused_chunks"] == 1 and third_build["embedded_chunks"] == 0
    assert len(embedder.calls) == 2

    # Đổi model embedding: buộc embed lại toàn bộ.
    embedder.model = "bge-m3-v2"
    fourth_build = client.post("/api/v1/indexes", json={"backend": "cloudflare"}).json()
    assert fourth_build["reused_chunks"] == 0 and fourth_build["embedded_chunks"] == 1
    assert len(embedder.calls) == 3

    with app.state.session_factory() as session:
        owner = session.scalar(select(Workspace.id))
    snapshot = app.state.indexes.query_snapshot(owner, [first_doc["id"]])
    assert len(snapshot.chunks) == 1


@pytest.mark.parametrize("shape", ["response_id", "data_index", "invalid_index", "timeout", "auth"])
def test_cloudflare_reranker_contract(settings, shape):
    settings = settings.model_copy(
        update={"cloudflare_account_id": "test", "cloudflare_api_token": SecretStr("secret")}
    )

    def handler(request):
        assert "/ai/run/@cf/baai/bge-reranker-base" in str(request.url)
        body = json.loads(request.content)
        assert body["query"] == "phí hủy" and len(body["contexts"]) == 2
        if shape == "auth":
            return httpx.Response(403)
        if shape == "timeout":
            raise httpx.ReadTimeout("slow", request=request)
        if shape == "response_id":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {"response": [{"id": 1, "score": 3.5}, {"id": 0, "score": -1.0}]},
                },
            )
        if shape == "data_index":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {"data": [{"index": 1, "score": 2.0}, {"index": 0, "score": 0.1}]},
                },
            )
        return httpx.Response(
            200,
            json={"success": True, "result": {"response": [{"id": 9, "score": 1.0}]}},
        )

    client = CloudflareClient(settings, httpx.MockTransport(handler))
    try:
        reranker = CloudflareReranker(client)
        obs = {}
        if shape in ("response_id", "data_index"):
            scored = reranker.rerank("phí hủy", ["Đoạn 0", "Đoạn 1"], observation=obs)
            assert scored[0][0] == 1 and scored[0][1] > scored[1][1]
            assert obs["reranker_model"] == "@cf/baai/bge-reranker-base"
        else:
            with pytest.raises(ProviderError) as exc:
                reranker.rerank("phí hủy", ["Đoạn 0", "Đoạn 1"], observation=obs)
            if shape == "auth":
                assert exc.value.code == "provider_auth_error"
            elif shape == "timeout":
                assert exc.value.code == "provider_timeout"
            else:
                assert exc.value.code == "reranker_error"
    finally:
        client.close()


def test_retrieval_applies_reranker_and_falls_back_on_transient_error():
    class UnitDense:
        def query(self, *args):
            return np.array([1.0, 0.0])

    chunks = [
        {
            "id": "c0",
            "document_id": "d1",
            "page": 1,
            "ordinal": 0,
            "start": 0,
            "end": 42,
            "text": "Hủy trước 6 giờ cần liên hệ quầy lễ tân.",
            "title": "Tài liệu",
            "section_path": "Lưu ý chung",
            "document_sha256": "h",
        },
        {
            "id": "c1",
            "document_id": "d1",
            "page": 1,
            "ordinal": 1,
            "start": 43,
            "end": 90,
            "text": "Mức phí hoàn tiền là 0 đồng khi báo sớm.",
            "title": "Tài liệu",
            "section_path": "Biểu phí",
            "document_sha256": "h",
        },
    ]
    # c0 đứng trước trong RRF (cosine & lexical đều cao hơn), nhưng reranker chọn c1 lên đầu.
    matrix = np.array([[0.9, 0.435], [0.5, 0.866]], dtype="<f4")
    snapshot = QuerySnapshot("idx", 1, {"backend": "cloudflare"}, matrix, chunks)

    class GoodReranker:
        def rerank(self, question, passages, observation=None):
            return [
                (idx, 4.2 if "Biểu phí" in passage else -2.0)
                for idx, passage in enumerate(passages)
            ]

    obs = {}
    hits, context = RetrievalService(
        {"cloudflare": UnitDense()}, 5000, reranker=GoodReranker()
    ).search(snapshot, "Hủy trước 6 giờ mất phí không?", 1, 0.18, obs)
    assert context[0]["id"] == "c1" and hits[0]["id"] == "c1"
    assert obs["method"] == "hybrid_rrf_rerank_neighbors_v2"
    assert obs["reranker_status"] == "applied"

    class FlakyReranker:
        def rerank(self, question, passages, observation=None):
            raise ProviderError("provider_timeout", "Quá thời gian.")

    fallback_obs = {}
    _, fallback_context = RetrievalService(
        {"cloudflare": UnitDense()}, 5000, reranker=FlakyReranker()
    ).search(snapshot, "Hủy trước 6 giờ mất phí không?", 1, 0.18, fallback_obs)
    assert fallback_context and fallback_obs["reranker_status"] == "fallback"
    assert fallback_obs["reranker_error_code"] == "provider_timeout"

    class AuthBrokenReranker:
        def rerank(self, question, passages, observation=None):
            raise ProviderError("provider_auth_error", "Sai token.")

    with pytest.raises(ProviderError) as exc:
        RetrievalService({"cloudflare": UnitDense()}, 5000, reranker=AuthBrokenReranker()).search(
            snapshot, "Hủy trước 6 giờ mất phí không?", 1, 0.18, {}
        )
    assert exc.value.code == "provider_auth_error"


def test_migration_head_and_retry_after_header(client, indexed):
    assert migration_head() == "0002"
    response = client.post(
        "/api/v1/questions",
        json={
            "question": "Đổi trả thế nào?",
            "request_id": "retry-after-test-01",
            "mode": "ollama",
        },
    )
    assert response.status_code == 503
    assert response.headers.get("Retry-After") == "1"


def test_probability_scale_reranker_rejects_low_score_below_min_score():
    class UnitDense:
        def query(self, *args):
            return np.array([1.0, 0.0])

    chunks = [
        {
            "id": "c0",
            "document_id": "d1",
            "page": 1,
            "ordinal": 0,
            "start": 0,
            "end": 30,
            "text": "Giới thiệu chung về không gian.",
            "title": "Tài liệu",
            "section_path": "Chung",
            "document_sha256": "h",
        },
        {
            "id": "c1",
            "document_id": "d1",
            "page": 1,
            "ordinal": 1,
            "start": 31,
            "end": 65,
            "text": "Mức phí hoàn tiền trước 6 giờ là 0 đồng.",
            "title": "Tài liệu",
            "section_path": "Phí",
            "document_sha256": "h",
        },
    ]
    # Cả hai có cosine dưới ngưỡng 0.18; reranker dạng xác suất [0, 1] chỉ chấm cao c1.
    matrix = np.array([[0.10, 0.995], [0.10, 0.995]], dtype="<f4")
    snapshot = QuerySnapshot("idx", 1, {"backend": "cloudflare"}, matrix, chunks)

    class ProbabilityReranker:
        def rerank(self, question, passages, observation=None):
            return [
                (idx, 0.97 if "hoàn tiền" in passage else 0.0004)
                for idx, passage in enumerate(passages)
            ]

    _, context = RetrievalService(
        {"cloudflare": UnitDense()}, 5000, reranker=ProbabilityReranker()
    ).search(snapshot, "Phí hoàn tiền thế nào?", 2, 0.18, {})
    assert [item["id"] for item in context] == ["c1"]
