from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse

from call_notes.api.dependencies import current_actor, require_roles
from call_notes.domain.pii import redact_snapshot, render_markdown, render_qa_csv
from call_notes.domain.schemas import JobInput, ReviewInput, RevisionInput, TranscriptEdit
from call_notes.providers.audio import MAX_BYTES, audio_response

router = APIRouter(prefix="/api")


@router.get("/workspace")
def workspace(request: Request, actor: dict = Depends(current_actor)):
    safe_user = {k: v for k, v in actor.items() if k != "csrf_token"}
    return request.app.state.calls.workspace(actor["workspace_id"], user=safe_user)


@router.get("/calls/export/csv")
def export_qa_csv(
    request: Request,
    mask_pii: bool = Query(default=False),
    actor: dict = Depends(current_actor),
):
    rows = request.app.state.repository.export_rows(actor["workspace_id"])
    csv_body = "\ufeff" + render_qa_csv(rows, mask_pii=mask_pii)
    return PlainTextResponse(
        csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="call-qa-report.csv"'},
    )


@router.post("/calls/upload", status_code=201)
def upload(
    request: Request,
    title: str = Form(..., min_length=1, max_length=120),
    agent_name: str = Form(default="", max_length=80),
    language: Literal["auto", "vi", "en"] = Form(default="vi"),
    file: UploadFile = File(...),
    actor: dict = Depends(require_roles("admin", "reviewer", "agent")),
):
    effective_agent = agent_name.strip() or (actor["name"] if actor.get("role") == "agent" else "")
    service = request.app.state.calls
    result = service.upload(
        actor["workspace_id"],
        title,
        file.file.read(MAX_BYTES + 1),
        agent_name=effective_agent,
    )
    if not result["duplicate"]:
        result.update(service.auto_process(actor["workspace_id"], result["call"]["id"], language))
    return result


@router.post("/samples/{sample_id}", status_code=201)
def sample(
    sample_id: str,
    request: Request,
    actor: dict = Depends(require_roles("admin", "reviewer", "agent")),
):
    service = request.app.state.calls
    result = service.sample(actor["workspace_id"], sample_id)
    if not result["duplicate"]:
        result.update(service.auto_process(actor["workspace_id"], result["call"]["id"], "vi"))
    return result


@router.get("/calls/{call_id}")
def detail(call_id: str, request: Request, actor: dict = Depends(current_actor)):
    return request.app.state.repository.detail(actor["workspace_id"], call_id)


@router.get("/calls/{call_id}/audio")
def audio(call_id: str, request: Request, actor: dict = Depends(current_actor)):
    return audio_response(
        request.app.state.repository.audio(actor["workspace_id"], call_id),
        request.headers.get("range"),
    )


@router.post("/calls/{call_id}/jobs", status_code=202)
def start_job(
    call_id: str,
    data: JobInput,
    request: Request,
    actor: dict = Depends(require_roles("admin", "reviewer", "agent")),
):
    return request.app.state.calls.start_job(actor["workspace_id"], call_id, data)


@router.put("/calls/{call_id}/transcript")
def edit(
    call_id: str,
    data: TranscriptEdit,
    request: Request,
    actor: dict = Depends(require_roles("admin", "reviewer", "agent")),
):
    service = request.app.state.calls
    service.edit(actor["workspace_id"], call_id, data)
    updated = request.app.state.repository.detail(actor["workspace_id"], call_id)
    language = (updated.get("transcript") or {}).get("language", "vi")
    if language not in {"auto", "vi", "en"}:
        language = "vi"
    service.auto_process(actor["workspace_id"], call_id, language)
    return request.app.state.repository.detail(actor["workspace_id"], call_id)


@router.get("/calls/{call_id}/transcripts/{version}")
def transcript(call_id: str, version: int, request: Request, actor: dict = Depends(current_actor)):
    return request.app.state.repository.snapshot(actor["workspace_id"], call_id, version=version)


@router.get("/calls/{call_id}/reports/{report_id}")
def report(call_id: str, report_id: str, request: Request, actor: dict = Depends(current_actor)):
    return request.app.state.repository.snapshot(
        actor["workspace_id"], call_id, report_id=report_id
    )


@router.put("/calls/{call_id}/reports/{report_id}/review")
def review(
    call_id: str,
    report_id: str,
    data: ReviewInput,
    request: Request,
    actor: dict = Depends(require_roles("admin", "reviewer")),
):
    request.app.state.repository.review(
        actor["workspace_id"], call_id, report_id, data, actor=actor
    )
    return request.app.state.repository.detail(actor["workspace_id"], call_id)


@router.get("/calls/{call_id}/reports/{report_id}/export")
def export(
    call_id: str,
    report_id: str,
    request: Request,
    format: Literal["json", "markdown"] = Query(default="json"),
    mask_pii: bool = Query(default=False),
    actor: dict = Depends(current_actor),
):
    snapshot = request.app.state.repository.snapshot(
        actor["workspace_id"], call_id, report_id=report_id
    )
    if mask_pii:
        snapshot = redact_snapshot(snapshot)
    if format == "markdown":
        return PlainTextResponse(
            render_markdown(snapshot),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="call-report-{report_id}.md"'},
        )
    return JSONResponse(
        snapshot,
        headers={"Content-Disposition": f'attachment; filename="call-report-{report_id}.json"'},
    )


@router.delete("/calls/{call_id}", status_code=204)
def remove(
    call_id: str,
    data: RevisionInput,
    request: Request,
    actor: dict = Depends(require_roles("admin", "reviewer")),
):
    request.app.state.repository.remove(actor["workspace_id"], call_id, data.revision)
