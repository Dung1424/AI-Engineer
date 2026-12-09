from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import Response

from semantic_search.domain.schemas import Kind, RevisionInput, SearchInput, TextInput

router = APIRouter(prefix="/api")


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.search.workspace(request.state.owner_id)


@router.post("/assets/text", status_code=201)
def add_text(data: TextInput, request: Request):
    return request.app.state.search.add_text(request.state.owner_id, data)


@router.post("/images/upload", status_code=201)
def add_image(
    request: Request,
    title: str = Form(..., min_length=1, max_length=120),
    file: UploadFile = File(...),
):
    return request.app.state.search.add_image(
        request.state.owner_id, title, file.file.read(5 * 1024 * 1024 + 1)
    )


@router.get("/assets/{asset_id}/image")
def preview(asset_id: str, request: Request):
    from semantic_search.domain.errors import AppError

    item = request.app.state.repository.get(request.state.owner_id, asset_id)
    if item["kind"] != "image":
        raise AppError("not_an_image", "Tài nguyên này không phải ảnh.", 404)
    return Response(item["image"], media_type="image/jpeg")


@router.delete("/assets/{asset_id}", status_code=204)
def remove(asset_id: str, data: RevisionInput, request: Request):
    request.app.state.repository.remove(request.state.owner_id, asset_id, data.revision)


@router.post("/seed")
def seed(request: Request):
    return request.app.state.search.seed(request.state.owner_id)


@router.post("/index/{kind}")
def index(kind: Kind, data: RevisionInput, request: Request):
    return request.app.state.search.index(request.state.owner_id, kind, data.revision)


@router.post("/search")
def search(data: SearchInput, request: Request):
    return request.app.state.search.search(request.state.owner_id, data)
