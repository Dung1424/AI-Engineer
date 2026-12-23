import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from task_agent.domain.errors import AppError
from task_agent.domain.schemas import ENGINE
from task_agent.providers.planner import CloudflarePlanner, DemoPlanner
from task_agent.services.graph import TicketGraph


class JobManager:
    def __init__(self, store, settings, planner_factory=None):
        self.store, self.settings = store, settings
        self.stop = threading.Event()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ticket-agent")
        self.planner_factory = planner_factory or (
            lambda job: DemoPlanner() if job["mode"] == "demo" else CloudflarePlanner(settings)
        )

    def submit(self, run_id):
        if self.stop.is_set():
            raise AppError("server_stopping", "Server đang dừng.", 503)
        try:
            self.executor.submit(self.execute, run_id)
        except RuntimeError:
            raise AppError("server_stopping", "Server đang dừng.", 503) from None

    def execute(self, run_id):
        job = self.store.claim(run_id)
        if job is None:
            return
        try:
            if job["engine"] != ENGINE:
                raise AppError("engine_changed", "Graph đã đổi phiên bản; tạo lần chạy mới.", 409)
            self.settings.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
            with SqliteSaver.from_conn_string(str(self.settings.checkpoint_path)) as saver:
                graph = TicketGraph(self.store, self.planner_factory(job), job, self.stop).compile(
                    saver
                )
                config = {"configurable": {"thread_id": run_id}, "recursion_limit": 35}
                snapshot = graph.get_state(config)
                paused = any(task.interrupts for task in snapshot.tasks)
                if paused and not job["decision"]:
                    self.store.settle(
                        run_id,
                        "awaiting_review",
                        {"next": list(snapshot.next), "steps": snapshot.values.get("steps", 0)},
                    )
                    return
                if not snapshot.values:
                    command = {
                        "ticket_id": job["ticket_id"],
                        "goal": job["goal"],
                        "messages": [
                            {
                                "role": "user",
                                "content": f"Ticket đã chọn: {job['ticket_id']}. Mục tiêu: {job['goal']}",
                            }
                        ],
                        "steps": 0,
                        "observations": {},
                    }
                elif paused:
                    command = Command(resume=job["decision"])
                elif snapshot.next:
                    command = None
                else:
                    outcome = snapshot.values.get("outcome", {})
                    self.store.settle(run_id, outcome.get("status", "blocked"), outcome)
                    return
                graph.invoke(command, config)
                snapshot = graph.get_state(config)
                if any(task.interrupts for task in snapshot.tasks):
                    self.store.settle(
                        run_id,
                        "awaiting_review",
                        {"next": list(snapshot.next), "steps": snapshot.values.get("steps", 0)},
                    )
                else:
                    outcome = snapshot.values.get("outcome", {})
                    self.store.settle(run_id, outcome.get("status", "blocked"), outcome)
        except AppError as error:
            self.store.event(
                run_id,
                f"error:{self.store.detail(job['owner'], run_id)['updated_at']}",
                "error",
                {"code": error.code, "message": error.message},
            )
            self.store.settle(
                run_id, "failed" if error.status >= 500 else "blocked", error=error.message
            )
        except Exception as error:
            logging.getLogger("task_agent.jobs").error("run_failed type=%s", type(error).__name__)
            self.store.settle(
                run_id,
                "failed",
                error="Tác vụ bị lỗi; có thể tiếp tục từ checkpoint. Không tự tạo lần chạy khác.",
            )

    def close(self, interrupt=True):
        self.stop.set()
        self.executor.shutdown(wait=True)
        if interrupt:
            self.store.interrupt()
