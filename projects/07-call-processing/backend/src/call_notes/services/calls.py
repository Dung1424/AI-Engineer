import json

from call_notes.config import BACKEND_ROOT
from call_notes.domain.errors import AppError
from call_notes.domain.validation import validate_segments
from call_notes.providers.audio import normalize_audio


class CallService:
    def __init__(self, repository, pipeline, manager, settings):
        self.repository, self.pipeline, self.manager, self.settings = (
            repository,
            pipeline,
            manager,
            settings,
        )

    def workspace(self, owner):
        return {
            "calls": self.repository.list(owner),
            "capabilities": self.pipeline.status(),
            "samples": [
                {
                    "id": name,
                    "title": json.loads(
                        (BACKEND_ROOT / "data/samples" / f"{name}.json").read_text()
                    )["title"],
                }
                for name in ("vietnamese", "english")
            ],
        }

    def upload(self, owner, title, data):
        title = title.strip()
        if not title or len(title) > 120:
            raise AppError("invalid_title", "Tiêu đề cần từ 1 đến 120 ký tự.", 422)
        audio, duration = normalize_audio(data, self.settings)
        return self.repository.add(owner, title, audio, duration)

    def sample(self, owner, name):
        if name not in {"vietnamese", "english"}:
            raise AppError("not_found", "Không có bản ghi mẫu này.", 404)
        directory = BACKEND_ROOT / "data/samples"
        data = json.loads((directory / f"{name}.json").read_text())
        audio, duration = normalize_audio((directory / f"{name}.wav").read_bytes(), self.settings)
        validate_segments(data["reference"]["segments"], duration)
        return self.repository.add(owner, data["title"], audio, duration, data["reference"])

    def edit(self, owner, call_id, data):
        current = self.repository.detail(owner, call_id)
        if not current["transcript"]:
            raise AppError("transcript_missing", "Cần có bản chép trước khi hiệu chỉnh.", 422)
        original = current["transcript"]["segments"]
        if [segment.id for segment in data.segments] != [segment["id"] for segment in original]:
            raise AppError(
                "segment_mismatch", "Giữ nguyên số đoạn và thứ tự; chỉ sửa câu chữ.", 422
            )
        updated = [{**segment, "text": edit.text} for segment, edit in zip(original, data.segments)]
        validate_segments(updated, current["duration_ms"] / 1000)
        self.repository.edit(owner, call_id, data.revision, updated)

    def start_job(self, owner, call_id, data):
        prior = self.repository.existing_job(owner, call_id, data)
        if prior:
            return {"job_id": prior, "duplicate": True}
        if (data.kind == "transcribe") != (data.provider == "whisper"):
            raise AppError(
                "invalid_provider", "Whisper chép lời; extractive/Ollama chỉ tóm tắt.", 422
            )
        capabilities = self.pipeline.status()
        if data.provider == "whisper" and not capabilities["whisper"]["ready"]:
            raise AppError(
                "whisper_unavailable", "Cần chuẩn bị model Whisper trước khi chép lời.", 503
            )
        if data.provider == "ollama" and not capabilities["ollama"]["ready"]:
            raise AppError(
                "ollama_unavailable",
                "Ollama/model chưa sẵn sàng. Baseline trích đoạn vẫn dùng được.",
                503,
            )
        job_id, created = self.repository.reserve_job(owner, call_id, data)
        if created:
            self.manager.submit(job_id)
        return {"job_id": job_id, "duplicate": not created}
