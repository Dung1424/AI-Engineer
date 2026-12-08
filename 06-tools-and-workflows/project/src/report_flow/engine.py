"""Workflow cố định; model không được thay graph hoặc tự duyệt publication."""

import hashlib
import json
import uuid
from report_flow.config import MAX_STEPS, WORKFLOW_VERSION
from report_flow.datasets import snapshot_dataset
from report_flow.errors import ConflictError, PermanentToolError, TransientToolError
from report_flow.executor import ToolExecutor
from report_flow.tools import ToolContext

TRANSITIONS = {
    "created": ("validate_sales", "validated"),
    "validated": ("aggregate_sales", "aggregated"),
    "aggregated": ("render_report", "awaiting_review"),
}
TERMINAL = {"completed", "failed", "rejected", "cancelled"}


class WorkflowEngine:
    def __init__(self, repository, executor=None):
        self.repository = repository
        self.executor = executor or ToolExecutor()

    def start(self, request):
        snapshot = snapshot_dataset(request.dataset_id)
        request_hash = hashlib.sha256(
            json.dumps(
                {
                    "dataset_id": request.dataset_id,
                    "snapshot_sha256": snapshot["sha256"],
                    "workflow_version": WORKFLOW_VERSION,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()
        with self.repository.transaction() as connection:
            existing = connection.execute(
                "SELECT run_id,request_hash FROM runs WHERE request_key=?",
                (request.request_key,),
            ).fetchone()
            if existing:
                if existing["request_hash"] != request_hash:
                    raise ConflictError(
                        "Request key đã dùng cho dữ liệu/phiên bản khác."
                    )
                return self.repository.load(connection, existing["run_id"])
            state = {
                "run_id": uuid.uuid4().hex,
                "request_key": request.request_key,
                "workflow_version": WORKFLOW_VERSION,
                "version": 0,
                "status": "created",
                "step_count": 0,
                "snapshot": snapshot,
                "validated": None,
                "aggregate": None,
                "draft": None,
                "approval": None,
                "error": None,
                "publication_id": None,
            }
            connection.execute(
                "INSERT INTO runs VALUES(?,?,?,?,?)",
                (
                    state["run_id"],
                    request.request_key,
                    request_hash,
                    0,
                    json.dumps(state, ensure_ascii=False),
                ),
            )
            self.repository.event(
                connection,
                state["run_id"],
                "run_created",
                {
                    "dataset_id": request.dataset_id,
                    "snapshot_sha256": snapshot["sha256"],
                },
            )
            return state

    def check_version(self, state, expected):
        if state["workflow_version"] != WORKFLOW_VERSION:
            raise ConflictError("Workflow version khác lúc tạo run.")
        if state["version"] != expected:
            raise ConflictError("Version cũ; đọc run mới trước khi đổi trạng thái.")

    def advance(self, run_id, expected_version):
        with self.repository.transaction() as connection:
            state = self.repository.load(connection, run_id)
            self.check_version(state, expected_version)
            if state["status"] == "completed":
                return state
            if state["status"] not in {*TRANSITIONS, "approved"}:
                raise ConflictError("Trạng thái này không cho advance.")
            emit = lambda kind, payload: self.repository.event(
                connection, run_id, kind, payload
            )
            if state["step_count"] >= MAX_STEPS:
                state["status"] = "failed"
                state["error"] = {
                    "type": "budget_exhausted",
                    "message": "Vượt ngân sách bước.",
                }
                emit("run_failed", {"error_type": "budget_exhausted"})
            elif state["status"] == "approved":
                draft = state["draft"]
                if (
                    hashlib.sha256(draft["markdown"].encode("utf-8")).hexdigest()
                    != draft["report_sha256"]
                ):
                    raise ConflictError("Nội dung bản nháp không còn khớp hash.")
                if (
                    not state["approval"]
                    or state["approval"]["report_sha256"] != draft["report_sha256"]
                ):
                    raise ConflictError("Chưa duyệt đúng bản nháp.")
                report_id = state["run_id"]
                connection.execute(
                    "INSERT INTO publications VALUES(?,?,?,?)",
                    (report_id, run_id, draft["report_sha256"], draft["markdown"]),
                )
                state["publication_id"] = report_id
                state["status"] = "completed"
                state["step_count"] += 1
                emit(
                    "published_local",
                    {"report_id": report_id, "report_sha256": draft["report_sha256"]},
                )
            else:
                previous = state["status"]
                name, next_status = TRANSITIONS[previous]
                state["step_count"] += 1
                context = ToolContext(
                    csv_text=state["snapshot"]["csv_text"],
                    validated=state["validated"],
                    aggregate=state["aggregate"],
                )
                try:
                    output = self.executor.execute(
                        name, {}, context, allowed={name}, emit=emit
                    )
                    target = {
                        "validate_sales": "validated",
                        "aggregate_sales": "aggregate",
                        "render_report": "draft",
                    }[name]
                    state[target] = output
                    state["status"] = next_status
                    state["error"] = None
                    emit("step_committed", {"tool": name, "status": next_status})
                except TransientToolError as exc:
                    state["status"] = "blocked"
                    state["blocked_from"] = previous
                    state["error"] = {"type": type(exc).__name__, "message": str(exc)}
                    emit(
                        "run_blocked", {"tool": name, "error_type": type(exc).__name__}
                    )
                except PermanentToolError as exc:
                    state["status"] = "failed"
                    state["error"] = {"type": type(exc).__name__, "message": str(exc)}
                    emit("run_failed", {"tool": name, "error_type": type(exc).__name__})
            state["version"] += 1
            self.repository.save(connection, state)
            return state

    def review(self, run_id, expected_version, decision, report_sha256):
        with self.repository.transaction() as connection:
            state = self.repository.load(connection, run_id)
            self.check_version(state, expected_version)
            if (
                state["status"] != "awaiting_review"
                or state["draft"]["report_sha256"] != report_sha256
            ):
                raise ConflictError("Phải xem/duyệt đúng hash bản nháp đang chờ.")
            if decision not in {"approve", "reject"}:
                raise ValueError("Decision không hợp lệ.")
            state["status"] = "approved" if decision == "approve" else "rejected"
            state["approval"] = {"decision": decision, "report_sha256": report_sha256}
            state["version"] += 1
            self.repository.event(
                connection, run_id, "review_recorded", state["approval"]
            )
            self.repository.save(connection, state)
            return state

    def resume(self, run_id, expected_version):
        with self.repository.transaction() as connection:
            state = self.repository.load(connection, run_id)
            self.check_version(state, expected_version)
            if state["status"] != "blocked":
                raise ConflictError("Chỉ resume run blocked sau khi xử lý nguyên nhân.")
            state["status"] = state.pop("blocked_from")
            state["error"] = None
            state["version"] += 1
            self.repository.event(
                connection, run_id, "resumed", {"status": state["status"]}
            )
            self.repository.save(connection, state)
            return state

    def cancel(self, run_id, expected_version):
        with self.repository.transaction() as connection:
            state = self.repository.load(connection, run_id)
            self.check_version(state, expected_version)
            if state["status"] in TERMINAL:
                raise ConflictError("Run đã kết thúc,không hủy lại.")
            state["status"] = "cancelled"
            state["version"] += 1
            self.repository.event(connection, run_id, "cancelled", {})
            self.repository.save(connection, state)
            return state
