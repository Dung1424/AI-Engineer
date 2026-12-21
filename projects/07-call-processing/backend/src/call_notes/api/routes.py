from typing import Literal

from fastapi import APIRouter, File, Form, Query, Request, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse

from call_notes.api.middleware import LOCAL_WORKSPACE
from call_notes.domain.pii import redact_snapshot, render_markdown, render_qa_csv
from call_notes.domain.rubrics import list_presets
from call_notes.domain.schemas import (
    JobInput,
    ReviewInput,
    RevisionInput,
    RubricInput,
    TranscriptEdit,
)
from call_notes.providers.audio import MAX_BYTES, audio_response

router = APIRouter(prefix="/api")
LOCAL_REVIEWER = {"email": "local@may.vn", "role": "reviewer"}


def workspace_owner(request: Request) -> str:
    return getattr(request.state, "owner_id", LOCAL_WORKSPACE)


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.calls.workspace(workspace_owner(request))


@router.get("/rubric")
def get_rubric(request: Request):
    owner = workspace_owner(request)
    return {
        "rubric": request.app.state.repository.get_rubric(owner),
        "presets": list_presets(),
    }


@router.put("/rubric")
def update_rubric(data: RubricInput, request: Request):
    owner = workspace_owner(request)
    saved = request.app.state.repository.save_rubric(owner, data)
    return {"rubric": saved, "presets": list_presets()}


@router.get("/calls/export/csv")
def export_qa_csv(
    request: Request,
    mask_pii: bool = Query(default=False),
):
    rows = request.app.state.repository.export_rows(workspace_owner(request))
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
):
    owner = workspace_owner(request)
    service = request.app.state.calls
    result = service.upload(
        owner,
        title,
        file.file.read(MAX_BYTES + 1),
        agent_name=agent_name.strip(),
    )
    if not result["duplicate"]:
        result.update(service.auto_process(owner, result["call"]["id"], language))
    return result


@router.post("/samples/{sample_id}", status_code=201)
def sample(
    sample_id: str,
    request: Request,
):
    owner = workspace_owner(request)
    service = request.app.state.calls
    result = service.sample(owner, sample_id)
    if not result["duplicate"]:
        result.update(service.auto_process(owner, result["call"]["id"], "vi"))
    return result


@router.get("/calls/{call_id}")
def detail(call_id: str, request: Request):
    return request.app.state.repository.detail(workspace_owner(request), call_id)


@router.get("/calls/{call_id}/audio")
def audio(call_id: str, request: Request):
    return audio_response(
        request.app.state.repository.audio(workspace_owner(request), call_id),
        request.headers.get("range"),
    )


@router.post("/calls/{call_id}/jobs", status_code=202)
def start_job(
    call_id: str,
    data: JobInput,
    request: Request,
):
    return request.app.state.calls.start_job(workspace_owner(request), call_id, data)


@router.put("/calls/{call_id}/transcript")
def edit(
    call_id: str,
    data: TranscriptEdit,
    request: Request,
):
    owner = workspace_owner(request)
    service = request.app.state.calls
    service.edit(owner, call_id, data)
    updated = request.app.state.repository.detail(owner, call_id)
    language = (updated.get("transcript") or {}).get("language", "vi")
    if language not in {"auto", "vi", "en"}:
        language = "vi"
    service.auto_process(owner, call_id, language)
    return request.app.state.repository.detail(owner, call_id)


@router.get("/calls/{call_id}/transcripts/{version}")
def transcript(call_id: str, version: int, request: Request):
    return request.app.state.repository.snapshot(workspace_owner(request), call_id, version=version)


@router.get("/calls/{call_id}/reports/{report_id}")
def report(call_id: str, report_id: str, request: Request):
    return request.app.state.repository.snapshot(
        workspace_owner(request), call_id, report_id=report_id
    )


@router.put("/calls/{call_id}/reports/{report_id}/review")
def review(
    call_id: str,
    report_id: str,
    data: ReviewInput,
    request: Request,
):
    owner = workspace_owner(request)
    request.app.state.repository.review(owner, call_id, report_id, data, actor=LOCAL_REVIEWER)
    return request.app.state.repository.detail(owner, call_id)


@router.get("/calls/{call_id}/reports/{report_id}/export")
def export(
    call_id: str,
    report_id: str,
    request: Request,
    format: Literal["json", "markdown"] = Query(default="json"),
    mask_pii: bool = Query(default=False),
):
    snapshot = request.app.state.repository.snapshot(
        workspace_owner(request), call_id, report_id=report_id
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
):
    request.app.state.repository.remove(workspace_owner(request), call_id, data.revision)
