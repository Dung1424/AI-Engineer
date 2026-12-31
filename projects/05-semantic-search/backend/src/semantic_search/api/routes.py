"""Routes API của Mây Search: workspace cục bộ toàn quyền, Offline Batch/Enrichment và Online Visual Search 3 tầng."""

from typing import Optional

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from semantic_search.domain.errors import AppError
from semantic_search.domain.schemas import (
    FeedbackInput,
    ImageUrlSearchInput,
    Kind,
    RevisionInput,
    SearchInput,
    TextInput,
)

router = APIRouter(prefix="/api")
WORKSPACE_ID = "local-workspace"


def _parse_csv_tags(raw: str) -> list:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _parse_optional_float(raw: Optional[str], field_name: str, lo: float, hi: float):
    if raw is None or raw.strip() == "":
        return None
    try:
        val = float(raw)
    except ValueError:
        raise AppError(f"invalid_{field_name}", f"{field_name} phải là số trong đoạn [{lo}, {hi}].", 422)
    if not (lo <= val <= hi):
        raise AppError(f"invalid_{field_name}", f"{field_name} phải nằm trong đoạn [{lo}, {hi}].", 422)
    return val


def _parse_bool(raw: Optional[str]) -> bool:
    return (raw or "").strip().lower() in {"1", "true", "yes", "on"}


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.search.workspace(WORKSPACE_ID)


@router.post("/assets/text", status_code=201)
async def add_text(data: TextInput, request: Request):
    return await run_in_threadpool(request.app.state.search.add_text, WORKSPACE_ID, data)


@router.post("/images/upload", status_code=201)
async def add_image(
    request: Request,
    title: str = Form(..., min_length=1, max_length=120),
    tags: str = Form(default=""),
    category: str = Form(default=""),
    auto_enrich: str = Form(default="false"),
    file: UploadFile = File(...),
):
    raw = await file.read(5 * 1024 * 1024 + 1)
    await file.close()
    return await run_in_threadpool(
        request.app.state.search.add_image,
        WORKSPACE_ID,
        title,
        raw,
        _parse_csv_tags(tags),
        category,
        _parse_bool(auto_enrich),
    )


@router.post("/images/upload-batch", status_code=201)
async def add_images_batch(
    request: Request,
    files: list[UploadFile] = File(...),
    tags: str = Form(default=""),
    category: str = Form(default=""),
    auto_enrich: str = Form(default="false"),
):
    items = []
    for upload in files[:20]:
        raw = await upload.read(5 * 1024 * 1024 + 1)
        await upload.close()
        filename = (upload.filename or "anh-tai-len").rsplit("/", 1)[-1]
        clean_title = filename.rsplit(".", 1)[0].strip()[:120] or "Ảnh tải lên"
        items.append((clean_title, raw))
    return await run_in_threadpool(
        request.app.state.search.add_images_batch,
        WORKSPACE_ID,
        items,
        _parse_csv_tags(tags),
        category,
        _parse_bool(auto_enrich),
    )


@router.get("/assets/{asset_id}/image")
def preview(asset_id: str, request: Request):
    item = request.app.state.repository.get(WORKSPACE_ID, asset_id)
    if item["kind"] != "image":
        raise AppError("not_an_image", "Tài nguyên này không phải ảnh.", 404)
    return Response(item["image"], media_type="image/jpeg")


@router.delete("/assets/{asset_id}", status_code=204)
def remove(asset_id: str, data: RevisionInput, request: Request):
    request.app.state.search.remove(WORKSPACE_ID, asset_id, data.revision)


@router.post("/seed")
async def seed(request: Request):
    return await run_in_threadpool(request.app.state.search.seed, WORKSPACE_ID)


@router.post("/index/{kind}")
async def index(kind: Kind, data: RevisionInput, request: Request):
    return await run_in_threadpool(
        request.app.state.search.index, WORKSPACE_ID, kind, data.revision
    )


@router.post("/search")
async def search(data: SearchInput, request: Request):
    return await run_in_threadpool(request.app.state.search.search, WORKSPACE_ID, data)


@router.post("/visual/detect-regions")
async def detect_regions(request: Request, file: UploadFile = File(...)):
    raw = await file.read(5 * 1024 * 1024 + 1)
    await file.close()
    return await run_in_threadpool(request.app.state.search.detect_query_regions, raw)


@router.post("/search/by-image")
async def search_by_image(
    request: Request,
    file: UploadFile = File(...),
    top_k: int = Form(default=6, ge=1, le=20),
    min_score: Optional[str] = Form(default=None),
    tags: Optional[str] = Form(default=""),
    category: Optional[str] = Form(default=""),
    color: Optional[str] = Form(default=""),
    refine_text: Optional[str] = Form(default=""),
    text_weight: Optional[str] = Form(default="0.35"),
    crop_x: Optional[str] = Form(default=None),
    crop_y: Optional[str] = Form(default=None),
    crop_w: Optional[str] = Form(default=None),
    crop_h: Optional[str] = Form(default=None),
    use_rerank: Optional[str] = Form(default="false"),
):
    parsed_min = _parse_optional_float(min_score, "min_score", -1.0, 1.0)
    parsed_weight = _parse_optional_float(text_weight, "text_weight", 0.0, 0.75)
    if parsed_weight is None:
        parsed_weight = 0.35

    cx = _parse_optional_float(crop_x, "crop_x", 0.0, 1.0)
    cy = _parse_optional_float(crop_y, "crop_y", 0.0, 1.0)
    cw = _parse_optional_float(crop_w, "crop_w", 0.05, 1.0)
    ch = _parse_optional_float(crop_h, "crop_h", 0.05, 1.0)
    crop_box = [cx, cy, cw, ch] if None not in (cx, cy, cw, ch) else None

    raw = await file.read(5 * 1024 * 1024 + 1)
    await file.close()
    return await run_in_threadpool(
        request.app.state.search.search_by_image,
        WORKSPACE_ID,
        raw,
        top_k,
        parsed_min,
        _parse_csv_tags(tags or ""),
        crop_box=crop_box,
        refine_text=refine_text or "",
        text_weight=parsed_weight,
        category=(category or "").strip(),
        color=(color or "").strip(),
        use_rerank=_parse_bool(use_rerank),
    )


@router.post("/search/by-image-url")
async def search_by_image_url(data: ImageUrlSearchInput, request: Request):
    return await run_in_threadpool(
        request.app.state.search.search_by_image_url,
        WORKSPACE_ID,
        data.url,
        top_k=data.top_k,
        min_score=data.min_score,
        tags=data.tags,
        refine_text=data.refine_text,
        text_weight=data.text_weight,
        category=(data.category or "").strip(),
        color=(data.color or "").strip(),
        use_rerank=data.use_rerank,
    )


@router.post("/feedback", status_code=201)
def record_feedback(data: FeedbackInput, request: Request):
    return request.app.state.search.record_feedback(
        WORKSPACE_ID, data.query_signature, data.asset_id, data.verdict
    )
