"""Hợp đồng mạng mock; không dùng các test này làm bằng chứng chất lượng model thật."""

import json

import httpx
import numpy as np
import pytest

from document_rag.domain.errors import ProviderError
from document_rag.providers.cloudflare import CloudflareEmbedder, CloudflareGenerator
from document_rag.providers.cloudflare_client import CloudflareClient


@pytest.mark.parametrize("kind", ["ok", "missing", "duplicate", "nan", "zero", "auth", "timeout"])
def test_embedding_response_contract(settings, kind):
    settings = settings.model_copy(update={"cloudflare_account_id": "test"})
    from pydantic import SecretStr

    settings.cloudflare_api_token = SecretStr("test-secret")

    def handler(request):
        assert request.url.path.endswith("/embeddings")
        assert json.loads(request.content)["input"] == ["tài liệu", "câu hỏi"]
        if kind == "auth":
            return httpx.Response(403)
        if kind == "timeout":
            raise httpx.ReadTimeout("private", request=request)
        values = [{"index": 0, "embedding": [1, 0]}, {"index": 1, "embedding": [0, 1]}]
        if kind == "missing":
            values.pop()
        if kind == "duplicate":
            values[1]["index"] = 0
        if kind == "nan":
            values[0]["embedding"][0] = "NaN"
        if kind == "zero":
            values[0]["embedding"] = [0, 0]
        return httpx.Response(200, json={"data": values})

    client = CloudflareClient(settings, httpx.MockTransport(handler))
    try:
        if kind == "ok":
            result = CloudflareEmbedder(client).build(["tài liệu", "câu hỏi"])
            assert result.matrix.shape == (2, 2) and np.isfinite(result.matrix).all()
            assert result.recipe["backend"] == "cloudflare"
        else:
            with pytest.raises(ProviderError):
                client.embeddings(["tài liệu", "câu hỏi"])
    finally:
        client.close()


@pytest.mark.parametrize(
    "kind",
    [
        "ok",
        "quote_fabricated",
        "chunk_fabricated",
        "empty",
        "abstain",
        "contradictory",
        "truncated",
    ],
)
def test_grounding_contract(settings, kind):
    from pydantic import SecretStr

    settings = settings.model_copy(
        update={"cloudflare_account_id": "test", "cloudflare_api_token": SecretStr("secret")}
    )
    claim = {
        "text": "Đổi trả trong 7 ngày.",
        "evidence_ids": ["e1"],
    }
    if kind == "quote_fabricated":
        claim["evidence_ids"] = ["invented-evidence"]
    if kind == "chunk_fabricated":
        claim["evidence_ids"] = ["other-account"]
    draft = {
        "abstained": kind in ("abstain", "contradictory"),
        "claims": [] if kind in ("empty", "abstain") else [claim],
    }

    def handler(request):
        payload = json.loads(request.content)
        assert payload["temperature"] == 0 and payload["stream"] is False
        assert "tools" not in payload
        assert payload["chat_template_kwargs"]["enable_thinking"] is False
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "length" if kind == "truncated" else "stop",
                        "message": {"role": "assistant", "content": json.dumps(draft)},
                    }
                ]
            },
        )

    client = CloudflareClient(settings, httpx.MockTransport(handler))
    try:
        generator = CloudflareGenerator(client)
        context = [{"id": "doc:0", "title": "Đổi trả", "page": 1, "text": "Đổi trả trong 7 ngày."}]
        if kind in ("ok", "abstain", "contradictory"):
            result = generator.generate("Đổi trả bao lâu?", context)
            assert result.abstained == (kind in ("abstain", "contradictory"))
            if kind == "contradictory":
                assert result.claims == [] and result.citation_ids == []
            if kind == "ok":
                assert result.claims[0]["evidence"][0]["quote"] == "Đổi trả trong 7 ngày."
                assert result.observation["http_total_ms"] >= result.observation["headers_ms"] >= 0
                assert result.observation["body_read_ms"] >= 0
        else:
            with pytest.raises(ProviderError):
                generator.generate("Đổi trả bao lâu?", context)
    finally:
        client.close()


@pytest.mark.parametrize(
    "model,field,reasoning",
    [
        ("@cf/zai-org/glm-4.7-flash", "max_completion_tokens", None),
        ("@cf/qwen/qwen3.8-27b", "max_completion_tokens", "low"),
        ("@cf/meta/llama-3.3-70b-instruct-fp8-fast", "max_tokens", None),
    ],
)
def test_model_specific_request_contract(settings, model, field, reasoning):
    from pydantic import SecretStr

    settings = settings.model_copy(
        update={
            "cloudflare_account_id": "test",
            "cloudflare_api_token": SecretStr("test"),
            "cloudflare_model": model,
        }
    )

    def handler(request):
        payload = json.loads(request.content)
        assert payload[field] == settings.cloudflare_max_tokens
        assert payload.get("reasoning_effort") == reasoning
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"finish_reason": "stop", "message": {"role": "assistant", "content": "{}"}}
                ]
            },
        )

    client = CloudflareClient(settings, httpx.MockTransport(handler))
    try:
        client.complete([{"role": "user", "content": "test"}], 10)
    finally:
        client.close()


def test_backend_spans_preserve_unicode_and_exact_source():
    from document_rag.providers.cloudflare import evidence_spans

    text = "### Phí\nGiá là 99.000 đồng. Phòng A dành cho 6 người.\n"
    context = [
        {"id": "one", "title": "Nguồn", "page": 1, "text": text},
        {"id": "two", "title": "Nguồn", "page": 1, "text": "Giá là 99.000 đồng."},
    ]
    sources, known = evidence_spans(context)
    assert len(known) == 2
    assert all(item["quote"] in text for item in known.values())
    assert all(item["chunk_id"] == "one" for item in known.values())
    assert sources[1]["spans"] == []
