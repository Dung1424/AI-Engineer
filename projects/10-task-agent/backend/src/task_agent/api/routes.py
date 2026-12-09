from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from task_agent.domain.schemas import DecisionInput, StartInput

router = APIRouter(prefix="/api")


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.store.workspace(request.state.owner_id)


@router.get("/provider")
def provider(request: Request):
    return request.app.state.workspace.provider()


@router.post("/runs", status_code=202)
def start(data: StartInput, request: Request):
    return request.app.state.workspace.start(request.state.owner_id, data)


@router.get("/runs/{run_id}")
def detail(run_id: str, request: Request):
    return request.app.state.store.detail(request.state.owner_id, run_id)


@router.post("/runs/{run_id}/decision", status_code=202)
def decide(run_id: str, data: DecisionInput, request: Request):
    return request.app.state.workspace.decide(request.state.owner_id, run_id, data)


@router.post("/runs/{run_id}/retry", status_code=202)
def retry(run_id: str, request: Request):
    return request.app.state.workspace.retry(request.state.owner_id, run_id)


@router.get("/runs/{run_id}/export")
def export(run_id: str, request: Request):
    return JSONResponse(
        request.app.state.store.detail(request.state.owner_id, run_id),
        headers={"Content-Disposition": f'attachment; filename="agent-run-{run_id}.json"'},
    )
