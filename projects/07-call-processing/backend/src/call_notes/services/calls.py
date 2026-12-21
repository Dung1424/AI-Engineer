import json
import uuid

from call_notes.config import BACKEND_ROOT
from call_notes.domain.errors import AppError
from call_notes.domain.rubrics import list_presets
from call_notes.domain.schemas import JobInput
from call_notes.domain.validation import validate_segments
from call_notes.providers.audio import normalize_audio

SAMPLE_IDS = ("vietnamese", "vietnamese_escalation", "english")
ASR_PROVIDERS = {"cloudflare_whisper"}
SUMMARY_PROVIDERS = {"cloudflare_llm"}


class CallService:
    def __init__(self, repository, pipeline, manager, settings):
        self.repository, self.pipeline, self.manager, self.settings = (
            repository,
            pipeline,
            manager,
            settings,
        )

    def _sample_catalog(self):
        samples = []
        directory = BACKEND_ROOT / "data/samples"
        for name in SAMPLE_IDS:
            path = directory / f"{name}.json"
            if not path.is_file():
                continue
            payload = json.loads(path.read_text())
            samples.append(
                {
                    "id": name,
                    "title": payload["title"],
                    "agent_name": payload.get("agent_name", ""),
                    "description": payload.get("description", ""),
                }
            )
        return samples

    def workspace(self, owner):
        return {
            "calls": self.repository.list(owner),
            "capabilities": self.pipeline.status(),
            "qa_summary": self.repository.qa_summary(owner),
            "samples": self._sample_catalog(),
            "rubric": self.repository.get_rubric(owner),
            "rubric_presets": list_presets(),
        }

    def upload(self, owner, title, data, agent_name=""):
        title = title.strip()
        if not title or len(title) > 120:
            raise AppError("invalid_title", "Tiêu đề cần từ 1 đến 120 ký tự.", 422)
        agent_name = (agent_name or "").strip()
        if len(agent_name) > 80:
            raise AppError("invalid_agent_name", "Tên nhân viên tối đa 80 ký tự.", 422)
        audio, duration = normalize_audio(data, self.settings)
        return self.repository.add(owner, title, audio, duration, agent_name=agent_name)

    def sample(self, owner, name):
        if name not in SAMPLE_IDS:
            raise AppError("not_found", "Không có bản ghi mẫu này.", 404)
        directory = BACKEND_ROOT / "data/samples"
        json_path = directory / f"{name}.json"
        wav_path = directory / f"{name}.wav"
        if not json_path.is_file() or not wav_path.is_file():
            raise AppError("not_found", "Không tìm thấy dữ liệu bản ghi mẫu.", 404)
        data = json.loads(json_path.read_text())
        audio, duration = normalize_audio(wav_path.read_bytes(), self.settings)
        validate_segments(data["reference"]["segments"], duration)
        return self.repository.add(
            owner,
            data["title"],
            audio,
            duration,
            data["reference"],
            agent_name=data.get("agent_name", ""),
        )

    def edit(self, owner, call_id, data):
        current = self.repository.detail(owner, call_id)
        if not current["transcript"]:
            raise AppError("transcript_missing", "Cần có bản chép trước khi hiệu chỉnh.", 422)
        original = current["transcript"]["segments"]
        if [segment.id for segment in data.segments] != [segment["id"] for segment in original]:
            raise AppError(
                "segment_mismatch", "Giữ nguyên số đoạn và thứ tự; chỉ sửa câu chữ.", 422
            )
        updated = []
        for segment, edit_item in zip(original, data.segments):
            merged = {**segment, "text": edit_item.text}
            if edit_item.speaker is not None:
                merged["speaker"] = edit_item.speaker
            updated.append(merged)
        validate_segments(updated, current["duration_ms"] / 1000)
        self.repository.edit(owner, call_id, data.revision, updated)

    def start_job(self, owner, call_id, data):
        prior = self.repository.existing_job(owner, call_id, data)
        if prior:
            return {"job_id": prior, "duplicate": True}
        if data.kind == "transcribe" and data.provider not in ASR_PROVIDERS:
            raise AppError(
                "invalid_provider",
                "Bước chép lời chỉ hỗ trợ cloudflare_whisper.",
                422,
            )
        if data.kind == "summarize" and data.provider not in SUMMARY_PROVIDERS:
            raise AppError(
                "invalid_provider",
                "Bước phân tích chỉ hỗ trợ cloudflare_llm.",
                422,
            )
        capabilities = self.pipeline.status()
        if data.provider == "cloudflare_whisper" and not capabilities.get("cloudflare", {}).get(
            "asr_ready"
        ):
            raise AppError(
                "cloudflare_unavailable",
                "Cloudflare Whisper chưa được cấu hình.",
                503,
            )
        if data.provider == "cloudflare_llm" and not capabilities.get("cloudflare", {}).get(
            "llm_ready"
        ):
            raise AppError(
                "cloudflare_unavailable",
                "Cloudflare LLM chưa được cấu hình.",
                503,
            )
        if (
            data.kind == "transcribe"
            and data.auto_summarize
            and not capabilities.get("cloudflare", {}).get("llm_ready")
        ):
            raise AppError(
                "cloudflare_unavailable",
                "Cloudflare LLM chưa được cấu hình nên chưa thể tự phân tích sau khi chép lời.",
                503,
            )
        job_id, created = self.repository.reserve_job(owner, call_id, data)
        if created:
            if data.kind == "transcribe" and data.auto_summarize:
                self.manager.chain[job_id] = data.language
            self.manager.submit(job_id)
        return {"job_id": job_id, "duplicate": not created}

    def auto_process(self, owner, call_id, language="vi"):
        """Tự chép lời (nếu chưa có) rồi phân tích QA & cảm xúc bằng Cloudflare, không cần chọn engine."""
        if not self.settings.auto_process_uploads:
            return {"auto_started": False, "reason": "disabled"}
        capabilities = self.pipeline.status().get("cloudflare", {})
        if not capabilities.get("asr_ready") or not capabilities.get("llm_ready"):
            return {"auto_started": False, "reason": "cloudflare_unavailable"}
        detail = self.repository.detail(owner, call_id)
        if detail["jobs"] and detail["jobs"][0]["status"] in {"queued", "running"}:
            return {"auto_started": False, "reason": "job_active"}
        has_transcript = bool(detail["transcript"] and detail["transcript"]["segments"])
        if has_transcript and detail["report"]:
            return {"auto_started": False, "reason": "already_analyzed"}
        data = JobInput(
            revision=detail["revision"],
            request_id=uuid.uuid4().hex,
            kind="summarize" if has_transcript else "transcribe",
            provider="cloudflare_llm" if has_transcript else "cloudflare_whisper",
            language=language,
            auto_summarize=not has_transcript,
        )
        result = self.start_job(owner, call_id, data)
        return {"auto_started": True, "job_id": result["job_id"]}
