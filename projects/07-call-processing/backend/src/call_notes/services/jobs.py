import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from call_notes.domain.errors import AppError
from call_notes.domain.validation import validate_report, validate_segments


class JobManager:
    def __init__(self, repository, pipeline):
        self.repository, self.pipeline = repository, pipeline
        self.stop = threading.Event()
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

    def shutdown(self):
        self.stop.set()
        self.executor.shutdown(wait=True)
        self.repository.interrupt_pending()
