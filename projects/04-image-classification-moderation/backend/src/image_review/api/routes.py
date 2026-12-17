import json
from typing import Literal

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile

from image_review.api.dependencies import current_actor, require_roles
from image_review.domain.schemas import (
    ImageDetail,
    Policy,
    PolicyUpdateRequest,
    ReviewRequest,
    RevisionRequest,
)
from image_review.services.analysis import MAX_UPLOAD
from image_review.services.images import SAMPLES

router = APIRouter(prefix="/api/v1")


@router.get("/system")
def system_info(request: Request):
    settings = request.app.state.settings
    return {
        "app_name": "Mây Lens",
        "version": "0.3.0",
        "scope": "authenticated_workspace_rbac",
        "local_checks": {"dhash_enabled": True, "qr_enabled": True},
        "safety_enabled": settings.safety_enabled,
        "vision": request.app.state.vision.status(),
        "limits": {
            "max_upload_mib": MAX_UPLOAD // (1024 * 1024),
            "max_images": settings.max_images,
        },
    }


@router.get("/workspace")
def workspace(
    request: Request,
    sort: Literal["priority", "recent"] = Query(default="priority"),
    actor=Depends(current_actor),
):
    settings = request.app.state.settings
    ws_id = actor["workspace_id"]
    return {
        "user": actor,
        "images": request.app.state.repository.list(ws_id, sort_by=sort),
        "queue_stats": request.app.state.images.queue_stats(ws_id),
        "policy": request.app.state.images.get_policy(ws_id).model_dump(),
        "local_checks": {"dhash_enabled": True, "qr_enabled": True},
        "safety_enabled": settings.safety_enabled,
        "vision": request.app.state.vision.status(),
        "async_worker_enabled": settings.async_worker_enabled,
        "max_images": settings.max_images,
        "samples": [
            {"id": key, **{k: v for k, v in value.items() if k != "filename"}}
            for key, value in SAMPLES.items()
        ],
    }


@router.get("/policy", response_model=Policy)
def get_policy(request: Request, actor=Depends(current_actor)):
    return request.app.state.images.get_policy(actor["workspace_id"])


@router.put("/policy", response_model=Policy)
def update_policy(
    request: Request,
    body: PolicyUpdateRequest,
    actor=Depends(require_roles("admin")),
):
    return request.app.state.images.update_policy(actor["workspace_id"], body, actor)


@router.post("/images/upload", response_model=ImageDetail)
async def upload(
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    actor=Depends(current_actor),
):
    from starlette.concurrency import run_in_threadpool

    data = await file.read(MAX_UPLOAD + 1)
    name = file.filename
    await file.close()
    image, created = await run_in_threadpool(
        request.app.state.images.upload, actor["workspace_id"], name, data, actor
    )
    if not created:
        response.status_code = 200
    else:
        response.status_code = 202 if request.app.state.settings.async_worker_enabled else 201
    return image


@router.get("/images/export/batch")
def export_batch(
    request: Request,
    format: Literal["json", "csv"] = Query(default="csv"),
    status: Literal["all", "pending", "approved", "rejected"] = Query(default="all"),
    actor=Depends(require_roles("moderator", "admin")),
):
    payload, details = request.app.state.images.export_batch(
        actor["workspace_id"], status_filter=status
    )
    if format == "csv":
        content = request.app.state.images.export_csv(details)
        return Response(
            content.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="may-lens-export-{status}.csv"'},
        )
    return Response(
        json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="may-lens-export-{status}.json"'},
    )


@router.get("/samples/{sample_id}/preview")
def sample_preview(request: Request, sample_id: str, _actor=Depends(current_actor)):
    path = request.app.state.images.sample_path(sample_id)
    return Response(path.read_bytes(), media_type="image/jpeg")


@router.post("/samples/{sample_id}", response_model=ImageDetail)
def sample(
    request: Request,
    response: Response,
    sample_id: str,
    actor=Depends(current_actor),
):
    image, created = request.app.state.images.sample(actor["workspace_id"], sample_id, actor=actor)
    if not created:
        response.status_code = 200
    else:
        response.status_code = 202 if request.app.state.settings.async_worker_enabled else 201
    return image


@router.get("/images/{image_id}", response_model=ImageDetail)
def detail(request: Request, image_id: str, actor=Depends(current_actor)):
    return request.app.state.repository.get(actor["workspace_id"], image_id)


@router.get("/images/{image_id}/preview")
def preview(request: Request, image_id: str, actor=Depends(current_actor)):
    return Response(
        request.app.state.repository.content(actor["workspace_id"], image_id),
        media_type="image/jpeg",
    )


@router.put("/images/{image_id}/review", response_model=ImageDetail)
def review(
    request: Request,
    image_id: str,
    body: ReviewRequest,
    actor=Depends(require_roles("moderator", "admin")),
):
    return request.app.state.images.review(actor["workspace_id"], image_id, body, actor=actor)


@router.post("/images/{image_id}/reanalyze", response_model=ImageDetail)
def reanalyze(
    request: Request,
    response: Response,
    image_id: str,
    body: RevisionRequest,
    actor=Depends(require_roles("moderator", "admin")),
):
    result = request.app.state.images.reanalyze(
        actor["workspace_id"], image_id, body.revision, actor=actor
    )
    if request.app.state.settings.async_worker_enabled:
        response.status_code = 202
    return result


@router.post("/images/{image_id}/escalate-vision", response_model=ImageDetail)
def escalate_vision(
    request: Request,
    response: Response,
    image_id: str,
    body: RevisionRequest,
    actor=Depends(require_roles("moderator", "admin")),
):
    result = request.app.state.images.escalate_vision(
        actor["workspace_id"], image_id, body.revision, actor=actor
    )
    if request.app.state.settings.async_worker_enabled:
        response.status_code = 202
    return result


@router.post("/images/{image_id}/retry", response_model=ImageDetail)
def retry_job(
    request: Request,
    response: Response,
    image_id: str,
    actor=Depends(require_roles("moderator", "admin")),
):
    result = request.app.state.images.retry_job(actor["workspace_id"], image_id, actor=actor)
    if request.app.state.settings.async_worker_enabled:
        response.status_code = 202
    return result


@router.get("/images/{image_id}/analyses/{analysis_id}")
def snapshot(request: Request, image_id: str, analysis_id: int, actor=Depends(current_actor)):
    return request.app.state.repository.snapshot(actor["workspace_id"], image_id, analysis_id)


@router.get("/images/{image_id}/export")
def export(
    request: Request,
    image_id: str,
    format: Literal["json", "csv"] = Query(default="json"),
    actor=Depends(current_actor),
):
    if format == "csv":
        image = request.app.state.repository.get(actor["workspace_id"], image_id)
        content = request.app.state.images.export_csv([image])
        return Response(
            content.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="image-review-{image_id}.csv"'},
        )
    data = request.app.state.images.export(actor["workspace_id"], image_id)
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="image-review-{image_id}.json"'},
    )


@router.delete("/images/{image_id}", status_code=204)
def delete(request: Request, image_id: str, revision: int, actor=Depends(current_actor)):
    request.app.state.repository.delete(actor["workspace_id"], image_id, revision, actor=actor)
    return Response(status_code=204)
