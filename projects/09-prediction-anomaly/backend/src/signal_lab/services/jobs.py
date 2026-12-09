import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from signal_lab.domain.errors import AppError


class JobManager:
    def __init__(self, store, pipeline):
        self.store, self.pipeline = store, pipeline
        self.stop = threading.Event()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="signal-fit")

    def submit(self, run_id):
        try:
            if self.stop.is_set():
                raise RuntimeError()
            self.executor.submit(self.execute, run_id)
        except RuntimeError:
            self.store.fail(run_id, "Server đang dừng; có thể huấn luyện lại.", interrupted=True)
            raise AppError("server_stopping", "Server đang dừng.", 503) from None

    def execute(self, run_id):
        started = time.perf_counter()
        try:
            if self.stop.is_set():
                return
            job = self.store.claim(run_id)
            if job is None:
                return
            result, artifact = self.pipeline.run(job, self.stop)
            if self.stop.is_set():
                raise AppError("training_interrupted", "Server đang dừng.", 503)
            self.store.finish(
                run_id, result, artifact, round((time.perf_counter() - started) * 1000)
            )
        except AppError as error:
            self.store.fail(
                run_id,
                error.message,
                interrupted=self.stop.is_set() or error.code == "training_interrupted",
            )
        except Exception as error:
            logging.getLogger("signal_lab.fit").error("fit_failed type=%s", type(error).__name__)
            self.store.fail(
                run_id, "Huấn luyện gặp lỗi; các model đã hoàn tất trước đó vẫn giữ nguyên."
            )

    def close(self, interrupt=True):
        self.stop.set()
        self.executor.shutdown(wait=True)
        if interrupt:
            self.store.interrupt()
