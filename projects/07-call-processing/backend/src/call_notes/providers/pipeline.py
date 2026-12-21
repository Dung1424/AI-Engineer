import shutil

from call_notes.domain.errors import AppError
from call_notes.providers.cloudflare import (
    cloudflare_status,
    summarize_cloudflare,
    transcribe_cloudflare,
)


class CloudflarePipeline:
    """Chép lời và phân tích cuộc gọi hoàn toàn bằng Cloudflare Workers AI.

    Chạy trong worker thread của JobManager; token chỉ nằm trong bộ nhớ tiến trình.
    """

    def __init__(self, settings):
        self.settings = settings

    def status(self):
        return {
            "ffmpeg": bool(
                shutil.which(self.settings.ffmpeg_path) and shutil.which(self.settings.ffprobe_path)
            ),
            "cloudflare": cloudflare_status(self.settings),
        }

    def run(self, job, stop):
        if stop.is_set():
            raise AppError("job_interrupted", "Server đang dừng; có thể chạy lại tác vụ.", 503)
        if job["provider"] == "cloudflare_whisper":
            return transcribe_cloudflare(
                job["audio"], job["duration"], self.settings, language=job["language"]
            )
        if job["provider"] == "cloudflare_llm":
            segments = job["transcript"]["segments"] if job["transcript"] else []
            return summarize_cloudflare(segments, self.settings, rubric=job.get("rubric"))
        raise AppError("invalid_provider", "Chỉ hỗ trợ Cloudflare Whisper và Cloudflare LLM.", 422)
