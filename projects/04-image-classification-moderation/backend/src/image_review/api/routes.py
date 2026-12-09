import json

from fastapi import APIRouter, File, Request, Response, UploadFile

from image_review.domain.schemas import ImageDetail, ReviewRequest, RevisionRequest
from image_review.services.analysis import MAX_UPLOAD
from image_review.services.images import SAMPLES

router = APIRouter(prefix="/api/v1")


@router.get("/workspace")
def workspace(request: Request):
    from image_review.providers.classifier import MODEL_NAME, weight_status

    settings = request.app.state.settings
    return {
        "images": request.app.state.repository.list(request.state.owner_id),
        "classifier": {
            "model": MODEL_NAME,
            "weights_present": bool(weight_status(settings.model_directory)),
        },
        "safety_enabled": settings.safety_enabled,
        "max_images": settings.max_images,
        "samples": [
            {"id": key, **{k: v for k, v in value.items() if k != "filename"}}
            for key, value in SAMPLES.items()
        ],
    }


@router.post("/images/upload", response_model=ImageDetail)
async def upload(request: Request, response: Response, file: UploadFile = File(...)):
    from starlette.concurrency import run_in_threadpool

    data = await file.read(MAX_UPLOAD + 1)
    name = file.filename
    await file.close()
    image, created = await run_in_threadpool(
        request.app.state.images.upload, request.state.owner_id, name, data
    )
    response.status_code = 201 if created else 200
    return image


@router.get("/samples/{sample_id}/preview")
def sample_preview(request: Request, sample_id: str):
    path = request.app.state.images.sample_path(sample_id)
    return Response(path.read_bytes(), media_type="image/jpeg")


@router.post("/samples/{sample_id}", response_model=ImageDetail)
def sample(request: Request, response: Response, sample_id: str):
    image, created = request.app.state.images.sample(request.state.owner_id, sample_id)
    response.status_code = 201 if created else 200
    return image


@router.get("/images/{image_id}", response_model=ImageDetail)
def detail(request: Request, image_id: str):
    return request.app.state.repository.get(request.state.owner_id, image_id)


@router.get("/images/{image_id}/preview")
def preview(request: Request, image_id: str):
    return Response(
        request.app.state.repository.content(request.state.owner_id, image_id),
        media_type="image/jpeg",
    )


@router.put("/images/{image_id}/review", response_model=ImageDetail)
def review(request: Request, image_id: str, body: ReviewRequest):
    return request.app.state.images.review(request.state.owner_id, image_id, body)


@router.post("/images/{image_id}/reanalyze", response_model=ImageDetail)
def reanalyze(request: Request, image_id: str, body: RevisionRequest):
    return request.app.state.images.reanalyze(request.state.owner_id, image_id, body.revision)


@router.get("/images/{image_id}/analyses/{analysis_id}")
def snapshot(request: Request, image_id: str, analysis_id: int):
    return request.app.state.repository.snapshot(request.state.owner_id, image_id, analysis_id)


@router.get("/images/{image_id}/export")
def export(request: Request, image_id: str):
    data = request.app.state.images.export(request.state.owner_id, image_id)
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="image-review-{image_id}.json"'},
    )


@router.delete("/images/{image_id}", status_code=204)
def delete(request: Request, image_id: str, revision: int):
    request.app.state.repository.delete(request.state.owner_id, image_id, revision)
    return Response(status_code=204)
