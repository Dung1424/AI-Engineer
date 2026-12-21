"""Route HTTP của Mây Documents trên một workspace local dùng chung toàn quyền."""

import json
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, File, Form, Query, Request, Response, UploadFile

from document_intake.domain.schemas import (
    DocumentDetail,
    RejectRequest,
    ReviewRequest,
    RevisionRequest,
    UploadKind,
)
from document_intake.providers.cloudflare_extractor import PROMPT_VERSION
from document_intake.services.parsing import MAX_UPLOAD

router = APIRouter(prefix="/api/v1")

LOCAL_WORKSPACE = "local-workspace"
LOCAL_ACTOR = {"email": "local", "role": "reviewer"}


def _owner_id(request: Request) -> str:
    return getattr(request.state, "owner_id", LOCAL_WORKSPACE)


@router.get("/system")
def system(request: Request):
    settings = request.app.state.settings
    return {
        "app_name": "Mây Documents",
        "version": "0.2.0",
        "extraction_mode": settings.extraction_mode,
        "ai": request.app.state.cloudflare.status(),
        "prompt_version": PROMPT_VERSION,
        "ocr_enabled": settings.ocr_enabled,
        "supported_formats": ["pdf", "docx", "txt", "md", "png", "jpg", "jpeg"],
        "limits": {"max_file_mib": 4, "max_pdf_pages": 10, "max_documents": settings.max_documents},
        "scope": "local_workspace",
    }


@router.get("/workspace")
def workspace(request: Request):
    settings = request.app.state.settings
    return {
        "documents": request.app.state.repository.list(_owner_id(request)),
        "ocr_enabled": settings.ocr_enabled,
        "extraction_mode": settings.extraction_mode,
        "ai": request.app.state.cloudflare.status(),
        "limits": {"max_file_mib": 4, "max_pdf_pages": 10},
        "scope": "local_workspace",
    }


@router.post("/documents/upload", response_model=DocumentDetail)
async def upload(
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    kind: UploadKind = Form("auto"),
):
    data = await file.read(MAX_UPLOAD + 1)
    name = file.filename
    await file.close()
    # Parser/OCR và LLM là tác vụ blocking, không giữ event loop của API.
    from starlette.concurrency import run_in_threadpool

    document, created = await run_in_threadpool(
        request.app.state.documents.upload,
        _owner_id(request),
        name,
        kind,
        data,
        LOCAL_ACTOR,
    )
    response.status_code = 201 if created else 200
    return document


@router.post("/samples/{sample_id}", response_model=DocumentDetail)
def sample(
    request: Request,
    response: Response,
    sample_id: Literal["invoice", "invoice-error", "contract"],
):
    document, created = request.app.state.documents.sample(
        _owner_id(request), sample_id, actor=LOCAL_ACTOR
    )
    response.status_code = 201 if created else 200
    return document


@router.get("/documents/export/batch")
def export_batch(
    request: Request,
    format: Literal["csv", "json"] = Query("csv"),
):
    result = request.app.state.documents.export_batch(_owner_id(request), format)
    if format == "json":
        return Response(
            json.dumps(result, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="approved-documents.json"'},
        )
    return Response(
        result.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="approved-documents.csv"'},
    )


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(request: Request, document_id: str):
    return request.app.state.repository.get(_owner_id(request), document_id)


@router.put("/documents/{document_id}/review", response_model=DocumentDetail)
def review(
    request: Request,
    document_id: str,
    body: ReviewRequest,
):
    return request.app.state.documents.review(
        _owner_id(request), document_id, body, actor=LOCAL_ACTOR
    )


@router.post("/documents/{document_id}/approve", response_model=DocumentDetail)
def approve(
    request: Request,
    document_id: str,
    body: RevisionRequest,
):
    return request.app.state.documents.approve(
        _owner_id(request), document_id, body.revision, actor=LOCAL_ACTOR
    )


@router.post("/documents/{document_id}/reject", response_model=DocumentDetail)
def reject(
    request: Request,
    document_id: str,
    body: RejectRequest,
):
    return request.app.state.documents.reject(
        _owner_id(request), document_id, body.revision, body.reason, actor=LOCAL_ACTOR
    )


@router.get("/documents/{document_id}/export")
def export(
    request: Request,
    document_id: str,
    format: Literal["json", "csv"] = Query("json"),
):
    if format == "csv":
        data = request.app.state.documents.export_csv(_owner_id(request), document_id)
        return Response(
            data.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="document-{document_id}.csv"'},
        )
    data = request.app.state.documents.export(_owner_id(request), document_id)
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="document-{document_id}.json"'},
    )


@router.get("/documents/{document_id}/original")
def original(request: Request, document_id: str):
    name, data = request.app.state.repository.original(_owner_id(request), document_id)
    return Response(
        data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(name)},
    )


@router.get("/documents/{document_id}/preview/{page}")
def preview_page(request: Request, document_id: str, page: int):
    media_type, content = request.app.state.repository.preview_image(
        _owner_id(request), document_id, page
    )
    return Response(content, media_type=media_type)


@router.delete("/documents/{document_id}", status_code=204)
def delete(request: Request, document_id: str, revision: int):
    request.app.state.repository.delete(_owner_id(request), document_id, revision)
    return Response(status_code=204)
