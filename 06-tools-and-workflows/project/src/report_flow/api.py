"""API lab local: không auth,không dùng như dịch vụ phê duyệt production."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from report_flow.config import DATABASE_PATH
from report_flow.engine import WorkflowEngine
from report_flow.errors import ConflictError, NotFoundError, PermanentToolError
from report_flow.repository import Repository
from report_flow.schemas import StartRequest, VersionRequest, ReviewRequest


def create_app(database_path=None):
    path = Path(database_path or os.environ.get("REPORT_FLOW_DB", DATABASE_PATH))

    @asynccontextmanager
    async def lifespan(application):
        application.state.repository = Repository(path)
        application.state.engine = WorkflowEngine(application.state.repository)
        yield

    application = FastAPI(title="Workflow báo cáo CSV cục bộ", lifespan=lifespan)

    def invoke(action):
        try:
            return action()
        except NotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        except ConflictError as exc:
            raise HTTPException(409, str(exc)) from exc
        except PermanentToolError as exc:
            raise HTTPException(422, str(exc)) from exc

    @application.get("/health")
    def health():
        return {
            "status": "ready",
            "mode": "deterministic_workflow",
            "publication_scope": "local_sqlite_only",
        }

    @application.post("/runs")
    def start(request: StartRequest):
        return invoke(lambda: application.state.engine.start(request))

    @application.get("/runs/{run_id}")
    def get(run_id: str):
        return invoke(lambda: application.state.repository.get(run_id))

    @application.get("/runs/{run_id}/events")
    def events(run_id: str):
        return invoke(lambda: application.state.repository.events(run_id))

    @application.post("/runs/{run_id}/advance")
    def advance(run_id: str, request: VersionRequest):
        return invoke(
            lambda: application.state.engine.advance(run_id, request.expected_version)
        )

    @application.post("/runs/{run_id}/review")
    def review(run_id: str, request: ReviewRequest):
        return invoke(
            lambda: application.state.engine.review(
                run_id,
                request.expected_version,
                request.decision,
                request.report_sha256,
            )
        )

    @application.post("/runs/{run_id}/resume")
    def resume(run_id: str, request: VersionRequest):
        return invoke(
            lambda: application.state.engine.resume(run_id, request.expected_version)
        )

    @application.post("/runs/{run_id}/cancel")
    def cancel(run_id: str, request: VersionRequest):
        return invoke(
            lambda: application.state.engine.cancel(run_id, request.expected_version)
        )

    @application.get("/publications/{report_id}")
    def publication(report_id: str):
        return invoke(lambda: application.state.repository.publication(report_id))

    return application


app = create_app()
