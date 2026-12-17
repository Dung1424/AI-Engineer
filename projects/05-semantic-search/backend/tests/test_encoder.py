import subprocess

import pytest

from semantic_search.config import Settings
from semantic_search.domain.errors import AppError
from semantic_search.providers.bundles import verify_bundle
from semantic_search.providers.encoder import LocalEncoder
from semantic_search.providers.worker import text_segments


def test_model_missing_and_worker_busy(tmp_path):
    encoder = LocalEncoder(Settings(model_directory=tmp_path))
    assert not encoder.status()["text"]["ready"]
    assert not verify_bundle(tmp_path, "image", full=True)
    assert encoder.lock.acquire(blocking=False)
    try:
        with pytest.raises(AppError) as error:
            encoder.query("text", "hi")
        assert error.value.code == "worker_busy"
    finally:
        encoder.lock.release()


def test_worker_timeout_and_release_slot(tmp_path, monkeypatch):
    encoder = LocalEncoder(
        Settings(_env_file=None, model_directory=tmp_path, persistent_worker_enabled=False)
    )

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 120)

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(AppError) as error:
        encoder.query("text", "hi")
    assert error.value.status == 504
    assert encoder.lock.acquire(blocking=False)
    encoder.lock.release()


def test_retokenized_boundaries_fit_without_losing_tail():
    class BoundaryTokenizer:
        """Mô phỏng tokenizer tách thêm một token khi chuỗi được cắt ra khỏi ngữ cảnh."""

        def __call__(self, text, **kwargs):
            return {"offset_mapping": [(position, position + 1) for position in range(len(text))]}

        def num_special_tokens_to_add(self):
            return 2

        def encode(self, text):
            return [0] * (len(text) + 3)

    class Model:
        tokenizer = BoundaryTokenizer()
        max_seq_length = 32

    text = "Nội dung ghi chú " * 15 + "PHẦN CUỐI CẦN GIỮ"
    segments = text_segments(Model(), text)
    assert len(segments) > 1
    assert text.startswith(segments[0]) and text.endswith(segments[-1])
    assert "PHẦN CUỐI CẦN GIỮ" in segments[-1]
    assert all(len(Model.tokenizer.encode(segment)) <= Model.max_seq_length for segment in segments)
