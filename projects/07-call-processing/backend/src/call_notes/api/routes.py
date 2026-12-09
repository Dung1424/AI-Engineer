from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from call_notes.domain.schemas import JobInput, ReviewInput, RevisionInput, TranscriptEdit
from call_notes.providers.audio import MAX_BYTES, audio_response

router = APIRouter(prefix="/api")


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.calls.workspace(request.state.owner_id)


@router.post("/calls/upload", status_code=201)
def upload(
    request: Request,
    title: str = Form(..., min_length=1, max_length=120),
    file: UploadFile = File(...),
):
    return request.app.state.calls.upload(
        request.state.owner_id, title, file.file.read(MAX_BYTES + 1)
    )


@router.post("/samples/{sample_id}", status_code=201)
def sample(sample_id: str, request: Request):
    return request.app.state.calls.sample(request.state.owner_id, sample_id)


@router.get("/calls/{call_id}")
def detail(call_id: str, request: Request):
    return request.app.state.repository.detail(request.state.owner_id, call_id)


@router.get("/calls/{call_id}/audio")
def audio(call_id: str, request: Request):
    return audio_response(
        request.app.state.repository.audio(request.state.owner_id, call_id),
        request.headers.get("range"),
    )


@router.post("/calls/{call_id}/jobs", status_code=202)
def start_job(call_id: str, data: JobInput, request: Request):
    return request.app.state.calls.start_job(request.state.owner_id, call_id, data)


@router.put("/calls/{call_id}/transcript")
def edit(call_id: str, data: TranscriptEdit, request: Request):
    request.app.state.calls.edit(request.state.owner_id, call_id, data)
    return request.app.state.repository.detail(request.state.owner_id, call_id)


@router.get("/calls/{call_id}/transcripts/{version}")
def transcript(call_id: str, version: int, request: Request):
    return request.app.state.repository.snapshot(request.state.owner_id, call_id, version=version)


@router.get("/calls/{call_id}/reports/{report_id}")
def report(call_id: str, report_id: str, request: Request):
    return request.app.state.repository.snapshot(
        request.state.owner_id, call_id, report_id=report_id
    )


@router.put("/calls/{call_id}/reports/{report_id}/review")
def review(call_id: str, report_id: str, data: ReviewInput, request: Request):
    request.app.state.repository.review(request.state.owner_id, call_id, report_id, data)
    return request.app.state.repository.detail(request.state.owner_id, call_id)


@router.get("/calls/{call_id}/reports/{report_id}/export")
def export(call_id: str, report_id: str, request: Request):
    snapshot = request.app.state.repository.snapshot(
        request.state.owner_id, call_id, report_id=report_id
    )
    return JSONResponse(
        snapshot,
        headers={"Content-Disposition": f'attachment; filename="call-report-{report_id}.json"'},
    )


@router.delete("/calls/{call_id}", status_code=204)
def remove(call_id: str, data: RevisionInput, request: Request):
    request.app.state.repository.remove(request.state.owner_id, call_id, data.revision)
