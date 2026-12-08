import json
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, File, Form, Request, Response, UploadFile

from document_intake.domain.schemas import (
    DocumentDetail,
    DocumentKind,
    ReviewRequest,
    RevisionRequest,
)
from document_intake.services.parsing import MAX_UPLOAD

router = APIRouter(prefix="/api/v1")


@router.get("/workspace")
def workspace(request: Request):
    return {
        "documents": request.app.state.repository.list(request.state.owner_id),
        "ocr_enabled": request.app.state.settings.ocr_enabled,
        "limits": {"max_file_mib": 4, "max_pdf_pages": 10},
        "scope": "anonymous_local_session",
    }


@router.post("/documents/upload", response_model=DocumentDetail)
async def upload(
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    kind: DocumentKind = Form(...),
):
    data = await file.read(MAX_UPLOAD + 1)
    name = file.filename
    await file.close()
    # Parser/OCR là tác vụ blocking, không giữ event loop của API.
    from starlette.concurrency import run_in_threadpool

    document, created = await run_in_threadpool(
        request.app.state.documents.upload, request.state.owner_id, name, kind, data
    )
    response.status_code = 201 if created else 200
    return document


@router.post("/samples/{sample_id}", response_model=DocumentDetail)
def sample(
    request: Request, response: Response, sample_id: Literal["invoice", "invoice-error", "contract"]
):
    document, created = request.app.state.documents.sample(request.state.owner_id, sample_id)
    response.status_code = 201 if created else 200
    return document


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(request: Request, document_id: str):
    return request.app.state.repository.get(request.state.owner_id, document_id)


@router.put("/documents/{document_id}/review", response_model=DocumentDetail)
def review(request: Request, document_id: str, body: ReviewRequest):
    return request.app.state.documents.review(request.state.owner_id, document_id, body)


@router.post("/documents/{document_id}/approve", response_model=DocumentDetail)
def approve(request: Request, document_id: str, body: RevisionRequest):
    return request.app.state.documents.approve(request.state.owner_id, document_id, body.revision)


@router.get("/documents/{document_id}/export")
def export(request: Request, document_id: str):
    data = request.app.state.documents.export(request.state.owner_id, document_id)
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="document-{document_id}.json"'},
    )


@router.get("/documents/{document_id}/original")
def original(request: Request, document_id: str):
    name, data = request.app.state.repository.original(request.state.owner_id, document_id)
    return Response(
        data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(name)},
    )


@router.delete("/documents/{document_id}", status_code=204)
def delete(request: Request, document_id: str, revision: int):
    request.app.state.repository.delete(request.state.owner_id, document_id, revision)
    return Response(status_code=204)
