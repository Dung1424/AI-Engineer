"""Hồi quy tài liệu dài, cách ly nguồn và giới hạn ngữ cảnh; không gọi mạng."""

import hashlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from document_rag.domain.entities import QuerySnapshot
from document_rag.domain.errors import ConflictError
from document_rag.providers.cloudflare import CloudflareEmbedder
from document_rag.services.chunking import section_path, split_pages
from document_rag.services.ranking import tokens
from document_rag.services.retrieval import RetrievalService

FIXTURE = Path(__file__).parents[1] / "data/benchmarks/coworking.md"


def test_structured_chunks_keep_whole_source_and_scope():
    text = FIXTURE.read_text()
    chunks = split_pages("long", "Cẩm nang", hashlib.sha256(text.encode()).hexdigest(), [text])
    covered = np.zeros(len(text), dtype=bool)
    for chunk in chunks:
        assert text[chunk["start"] : chunk["end"]] == chunk["text"]
        assert len(chunk["text"]) <= 800
        assert chunk["start"] == 0 or text[chunk["start"] - 1].isspace()
        assert chunk["section_path"]
        covered[chunk["start"] : chunk["end"]] = True
    assert all(covered[position] or text[position].isspace() for position in range(len(text)))


def legacy_chunks(text):
    start, chunks = 0, []
    while start < len(text):
        end = min(start + 800, len(text))
        if end < len(text):
            boundary = text.rfind("\n", start + 400, end)
            if boundary > start + 120:
                end = boundary + 1
        piece = text[start:end]
        chunks.append(
            {
                "id": f"doc:{len(chunks):04d}",
                "document_id": "doc",
                "page": 1,
                "ordinal": len(chunks),
                "start": start,
                "end": end,
                "text": piece,
                "title": "Cẩm nang",
                "document_sha256": "test",
                "section_path": section_path(text, start, end),
            }
        )
        if end == len(text):
            break
        start = end - 120
    return chunks


class Dense:
    def query(self, *args):
        return np.array([1.0, 0.0])


def test_late_arrival_retrieves_complete_evidence_even_on_existing_79_chunks():
    text = FIXTURE.read_text()
    chunks = legacy_chunks(text)
    assert len(chunks) == 79
    snapshot = QuerySnapshot(
        "index", 1, {"backend": "cloudflare"}, np.tile([1.0, 0.0], (len(chunks), 1)), chunks
    )
    metrics = {}
    _, context = RetrievalService({"cloudflare": Dense()}, 5000).search(
        snapshot,
        "Đặt phòng B từ 14:00 đến 15:30 nhưng tôi đến 14:20 thì được dùng đến mấy giờ?",
        3,
        0.18,
        metrics,
    )
    assert any("Giờ kết thúc vẫn là 15:30" in item["text"] for item in context)
    assert metrics["method"] == "hybrid_rrf_neighbors_v2"
    assert metrics["context_chars"] <= 5000


def test_neighbor_expansion_stays_in_document_and_page():
    def chunk(identifier, ordinal, page, text):
        return {
            "id": identifier,
            "document_id": "allowed",
            "page": page,
            "ordinal": ordinal,
            "text": text,
            "title": "Nguồn",
            "section_path": "",
            "document_sha256": "test",
            "start": 0,
            "end": len(text),
        }

    chunks = [
        chunk("before", 0, 1, "Kết thúc lúc 15:30, khách đến muộn không đổi giờ."),
        chunk("anchor", 1, 1, "Phòng B cuộc họp 14:20 giờ đến muộn."),
        chunk("other-page", 2, 2, "Nội dung không được nối qua trang."),
    ]
    matrix = np.array([[0.5, 0.866], [1.0, 0.0], [0.3, 0.95]])
    snapshot = QuerySnapshot("i", 1, {"backend": "cloudflare"}, matrix, chunks)
    hits, context = RetrievalService({"cloudflare": Dense()}, 5000).search(
        snapshot, "Phòng B đến muộn 14:20", 1, 0.6
    )
    assert any(item["id"] == "before" for item in context)
    assert not any(item["id"] == "other-page" for item in context)
    assert all(item["id"] in {hit["id"] for hit in hits} for item in context)


def test_query_cache_uses_model_recipe_ttl_and_returns_copy(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("document_rag.providers.cloudflare.time.monotonic", lambda: clock[0])

    class Client:
        settings = SimpleNamespace(cloudflare_embedding_model="model-one")
        calls = 0

        def embeddings(self, texts):
            self.calls += 1
            return np.array([[1.0, 2.0]])

    client = Client()
    embedder = CloudflareEmbedder(client)
    recipe = {"recipe_version": 1, "model": "model-one", "dimension": 2}
    metrics = {}
    embedder.query_observed("Câu hỏi", recipe, metrics)
    assert metrics["query_cache_hit"] is False
    vector = embedder.query_observed("Câu hỏi", recipe, metrics)
    assert metrics["query_cache_hit"] is True and client.calls == 1
    vector[0] = 999
    assert embedder.query("Câu hỏi", recipe)[0] == 1
    clock[0] = 401
    embedder.query("Câu hỏi", recipe)
    assert client.calls == 2
    with pytest.raises(ConflictError):
        embedder.query("Câu hỏi", {**recipe, "model": "another-model"})


def test_clock_and_general_bigrams_are_preserved_in_keyword_ranking():
    words = tokens("Phòng B bắt đầu 14:20, phòng A lúc 15:30; xem Điều 5 và mã MAY-1003")
    assert {"phong_b", "phong_a", "14:20", "15:30", "dieu_5", "may-1003"}.issubset(words)
    assert "room_b" not in words and "14:20_phong" not in words
