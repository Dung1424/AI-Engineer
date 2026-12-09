import copy
import json

import httpx
import pytest

from call_notes.config import Settings
from call_notes.domain.errors import AppError
from call_notes.providers import ollama


def install_transport(monkeypatch, content, mode="valid"):
    real_client = httpx.Client
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path == "/api/tags":
            models = (
                [] if mode == "missing" else [{"name": "qwen2.5:1.5b", "digest": "sha256:test"}]
            )
            return httpx.Response(200, json={"models": models})
        payload = json.loads(request.content)
        assert payload["stream"] is False
        assert payload["format"]["additionalProperties"] is False
        assert payload["keep_alive"] == 0
        assert "citations" in json.dumps(payload["format"])
        if mode == "timeout":
            raise httpx.ReadTimeout("Mô phỏng timeout")
        return httpx.Response(
            200,
            json={
                "done": True,
                "done_reason": "length" if mode == "length" else "stop",
                "response": "không phải JSON" if mode == "malformed" else json.dumps(content),
            },
        )

    monkeypatch.setattr(
        ollama.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    return requests


def test_structured_report_is_validated_and_fingerprinted(monkeypatch):
    source = [{"id": 0, "text": "Tôi sẽ gửi email."}]
    content = {
        "key_points": [
            {
                "text": "Tôi sẽ gửi email.",
                "citations": [{"segment_id": 0, "quote": "Tôi sẽ gửi email."}],
            }
        ],
        "actions": [],
        "decisions": [],
        "warnings": [],
    }
    requests = install_transport(monkeypatch, content)
    result = ollama.summarize(source, Settings())
    assert result["content"] == content
    assert result["fingerprint"].endswith("sha256:test")
    assert len(requests) == 3


@pytest.mark.parametrize(
    "mode,code",
    [
        ("missing", "ollama_unavailable"),
        ("timeout", "ollama_timeout"),
        ("length", "model_incomplete"),
        ("malformed", "ollama_failed"),
        ("invalid_citation", "invalid_citation"),
    ],
)
def test_invalid_model_outputs_are_not_accepted(monkeypatch, mode, code):
    content = {
        "key_points": [
            {
                "text": "Đã thực hiện công việc.",
                "citations": [{"segment_id": 0, "quote": "Nội dung không có trong nguồn."}],
            }
        ],
        "actions": [],
        "decisions": [],
        "warnings": [],
    }
    install_transport(monkeypatch, copy.deepcopy(content), mode)
    with pytest.raises(AppError) as caught:
        ollama.summarize([{"id": 0, "text": "Tôi sẽ gửi email."}], Settings())
    assert caught.value.code == code


def test_context_budget_rejects_source_without_truncating(monkeypatch):
    requests = install_transport(monkeypatch, {})
    with pytest.raises(AppError) as caught:
        ollama.summarize([{"id": 0, "text": "Nội dung nguồn. " * 3000}], Settings())
    assert caught.value.code == "context_too_long"
    assert all(request.method == "GET" for request in requests)
