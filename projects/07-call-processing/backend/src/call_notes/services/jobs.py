import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

from call_notes.domain.errors import AppError
from call_notes.domain.schemas import JobInput
from call_notes.domain.validation import validate_report, validate_segments


class JobManager:
    def __init__(self, repository, pipeline):
        self.repository, self.pipeline = repository, pipeline
        self.stop = threading.Event()
        # job_id chép lời -> ngôn ngữ; khi chép xong sẽ tự đặt tiếp job phân tích.
        self.chain = {}
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="call-job")

    def submit(self, job_id):
        try:
            if self.stop.is_set():
                raise RuntimeError("Server đang dừng.")
            self.executor.submit(self.execute, job_id)
        except RuntimeError:
            self.repository.fail_job(
                job_id, "job_interrupted", "Server đang dừng; có thể chạy lại."
            )
            raise AppError(
                "server_stopping", "Server đang dừng, chưa nhận tác vụ mới.", 503
            ) from None

    def execute(self, job_id):
        started = time.perf_counter()
        chain_language = self.chain.pop(job_id, None)
        try:
            if self.stop.is_set():
                return
            job = self.repository.claim_job(job_id)
            if job is None:
                return
            result = self.pipeline.run(job, self.stop)
            if job["kind"] == "transcribe":
                validate_segments(result["segments"], job["duration"])
            else:
                result["content"] = validate_report(
                    result["content"], job["transcript"]["segments"]
                )
            self.repository.complete_job(
                job_id, result, round((time.perf_counter() - started) * 1000)
            )
            if chain_language and job["kind"] == "transcribe" and result["segments"]:
                self._chain_summary(job, chain_language)
        except AppError as error:
            self.repository.fail_job(
                job_id, error.code, error.message, round((time.perf_counter() - started) * 1000)
            )
        except Exception as error:
            logging.getLogger("call_notes.jobs").error("job_failed type=%s", type(error).__name__)
            self.repository.fail_job(
                job_id,
                "processing_failed",
                "Tác vụ gặp lỗi. Dữ liệu đã lưu trước đó vẫn giữ nguyên.",
            )

    def _chain_summary(self, job, language):
        """Đặt tiếp job phân tích QA bằng Cloudflare LLM ngay sau khi chép lời thành công."""
        try:
            detail = self.repository.detail(job["owner"], job["call_id"])
            data = JobInput(
                revision=detail["revision"],
                request_id=uuid.uuid4().hex,
                kind="summarize",
                provider="cloudflare_llm",
                language=language,
            )
            next_id, created = self.repository.reserve_job(job["owner"], job["call_id"], data)
            if created:
                self.submit(next_id)
        except Exception as error:
            logging.getLogger("call_notes.jobs").error(
                "auto_chain_failed type=%s", type(error).__name__
            )

    def shutdown(self):
        self.stop.set()
        self.executor.shutdown(wait=True)
        self.repository.interrupt_pending()
