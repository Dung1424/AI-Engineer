import json

import httpx
import numpy as np
import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from document_rag.database import create_database
from document_rag.domain.errors import AppError, ConflictError
from document_rag.providers.generation import OllamaGenerator
from document_rag.providers.lexical import TfidfEmbedder
from document_rag.repositories.models import Base
from document_rag.services.chunking import split_pages


def test_migration_matches_orm(settings):
    engine, _ = create_database(settings.database_path)
    try:
        with engine.connect() as connection:
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    finally:
        engine.dispose()


def test_page_chunks_keep_exact_offsets_and_no_cross_page_overlap():
    pages = ["Dòng thứ nhất.\n" * 200, "Trang hai chứa thông tin khác.\n" * 80]
    chunks = split_pages("doc", "Tài liệu", "hash", pages)
    assert {row["page"] for row in chunks} == {1, 2}
    assert len({row["id"] for row in chunks}) == len(chunks)
    for row in chunks:
        assert pages[row["page"] - 1][row["start"] : row["end"]] == row["text"]


def test_lexical_roundtrip_does_not_fit_query_and_checks_recipe():
    embedder = TfidfEmbedder()
    encoded = embedder.build(["Đổi trả trong 7 ngày.", "Giao hàng trong 2 ngày."])
    recipe = json.loads(json.dumps(encoded.recipe))
    vector = embedder.query("Đổi trả", recipe)
    assert vector.shape == (encoded.matrix.shape[1],) and np.isfinite(vector).all()
    with pytest.raises(ConflictError):
        embedder.query("Đổi trả", {**recipe, "sklearn_version": "wrong"})


@pytest.mark.parametrize("kind", ["success", "bad_json", "not_done", "http", "timeout"])
def test_ollama_structured_output_contract(settings, kind):
    context = [{"id": "real-chunk", "title": "Đổi trả", "page": 1, "text": "Đổi trả trong 7 ngày."}]

    def handler(request):
        payload = json.loads(request.content)
        assert payload["stream"] is False and payload["format"]["type"] == "object"
        evidence = json.loads(payload["messages"][1]["content"])["evidence"]
        assert [row["chunk_id"] for row in evidence] == ["real-chunk"]
        if kind == "http":
            return httpx.Response(500, text="secret upstream detail")
        if kind == "timeout":
            raise httpx.ReadTimeout("secret", request=request)
        content = (
            "not-json"
            if kind == "bad_json"
            else json.dumps(
                {"answer": "7 ngày", "citation_ids": ["real-chunk"], "abstained": False}
            )
        )
        return httpx.Response(
            200,
            json={"done": kind != "not_done", "message": {"role": "assistant", "content": content}},
        )

    provider = OllamaGenerator(
        settings.model_copy(update={"ollama_model": "test-model"}), httpx.MockTransport(handler)
    )
    try:
        if kind == "success":
            assert provider.generate("Đổi trả?", context).citation_ids == ["real-chunk"]
        else:
            with pytest.raises(AppError) as error:
                provider.generate("Đổi trả?", context)
            assert "secret" not in error.value.message
    finally:
        provider.close()
