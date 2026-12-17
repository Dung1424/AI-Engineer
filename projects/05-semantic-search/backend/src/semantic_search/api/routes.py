"""Routes API của Mây Search: có RBAC 3 vai trò, Tags, Visual Search kéo thả ảnh và Hybrid RRF."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from semantic_search.api.dependencies import current_actor, require_roles
from semantic_search.domain.errors import AppError
from semantic_search.domain.schemas import Kind, RevisionInput, SearchInput, TextInput

router = APIRouter(prefix="/api")


def _parse_csv_tags(raw: str) -> list:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


@router.get("/workspace")
def workspace(request: Request, actor: dict = Depends(current_actor)):
    return request.app.state.search.workspace(actor["workspace_id"], actor=actor)


@router.post("/assets/text", status_code=201)
async def add_text(
    data: TextInput,
    request: Request,
    actor: dict = Depends(require_roles("admin", "editor")),
):
    return await run_in_threadpool(request.app.state.search.add_text, actor["workspace_id"], data)


@router.post("/images/upload", status_code=201)
async def add_image(
    request: Request,
    title: str = Form(..., min_length=1, max_length=120),
    tags: str = Form(default=""),
    file: UploadFile = File(...),
    actor: dict = Depends(require_roles("admin", "editor")),
):
    raw = await file.read(5 * 1024 * 1024 + 1)
    await file.close()
    return await run_in_threadpool(
        request.app.state.search.add_image,
        actor["workspace_id"],
        title,
        raw,
        _parse_csv_tags(tags),
    )


@router.get("/assets/{asset_id}/image")
def preview(asset_id: str, request: Request, actor: dict = Depends(current_actor)):
    from semantic_search.domain.errors import AppError

    item = request.app.state.repository.get(actor["workspace_id"], asset_id)
    if item["kind"] != "image":
        raise AppError("not_an_image", "Tài nguyên này không phải ảnh.", 404)
    return Response(item["image"], media_type="image/jpeg")


@router.delete("/assets/{asset_id}", status_code=204)
def remove(
    asset_id: str,
    data: RevisionInput,
    request: Request,
    actor: dict = Depends(require_roles("admin", "editor")),
):
    request.app.state.search.remove(actor["workspace_id"], asset_id, data.revision)


@router.post("/seed")
async def seed(
    request: Request,
    actor: dict = Depends(require_roles("admin", "editor")),
):
    return await run_in_threadpool(request.app.state.search.seed, actor["workspace_id"])


@router.post("/index/{kind}")
async def index(
    kind: Kind,
    data: RevisionInput,
    request: Request,
    actor: dict = Depends(require_roles("admin", "editor")),
):
    return await run_in_threadpool(
        request.app.state.search.index, actor["workspace_id"], kind, data.revision
    )


@router.post("/search")
async def search(
    data: SearchInput,
    request: Request,
    actor: dict = Depends(current_actor),
):
    return await run_in_threadpool(request.app.state.search.search, actor["workspace_id"], data)


@router.post("/search/by-image")
async def search_by_image(
    request: Request,
    file: UploadFile = File(...),
    top_k: int = Form(default=6, ge=1, le=20),
    min_score: Optional[str] = Form(default=None),
    tags: Optional[str] = Form(default=""),
    actor: dict = Depends(current_actor),
):
    parsed_min = None
    if min_score is not None and min_score.strip() != "":
        try:
            parsed_min = float(min_score)
        except ValueError:
            raise AppError("invalid_min_score", "Ngưỡng lọc phải là số trong đoạn [-1, 1].", 422)
        if not (-1.0 <= parsed_min <= 1.0):
            raise AppError("invalid_min_score", "Ngưỡng lọc phải nằm trong đoạn [-1, 1].", 422)
    raw = await file.read(5 * 1024 * 1024 + 1)
    await file.close()
    return await run_in_threadpool(
        request.app.state.search.search_by_image,
        actor["workspace_id"],
        raw,
        top_k,
        parsed_min,
        _parse_csv_tags(tags or ""),
    )
