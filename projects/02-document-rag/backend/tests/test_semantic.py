"""Kiểm recipe và cách gọi adapter bằng model giả, không đo chất lượng embedding thật."""

import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from document_rag.domain.errors import ConflictError
from document_rag.providers.semantic import SemanticEmbedder, directory_fingerprint


def test_semantic_adapter_uses_prefixes_local_bundle_and_fingerprint(settings, monkeypatch):
    settings.model_directory.mkdir()
    (settings.model_directory / "model.safetensors").write_bytes(b"fixture-only-not-a-real-model")
    fingerprint = directory_fingerprint(settings.model_directory)
    (settings.model_directory / "rag-model-manifest.json").write_text(
        json.dumps({"model": settings.embedding_model, "fingerprint": fingerprint})
    )
    seen = []

    class FakeModel:
        def __init__(self, path, **options):
            assert options["local_files_only"] is True and options["trust_remote_code"] is False

        def encode(self, texts, **options):
            seen.extend(texts)
            assert options["normalize_embeddings"] is True
            return np.array([[1.0, 0.0] for text in texts])

    monkeypatch.setitem(
        sys.modules, "sentence_transformers", SimpleNamespace(SentenceTransformer=FakeModel)
    )
    embedder = SemanticEmbedder(settings)
    monkeypatch.setattr(embedder, "status", lambda: {"state": "prepared"})
    encoded = embedder.build(["Tài liệu tiếng Việt"])
    query = embedder.query("Câu hỏi", encoded.recipe)
    assert seen == ["passage: Tài liệu tiếng Việt", "query: Câu hỏi"]
    assert query.shape == (2,) and encoded.recipe["model_fingerprint"] == fingerprint
    with pytest.raises(ConflictError):
        embedder.query("Câu hỏi", {**encoded.recipe, "model_fingerprint": "different"})
