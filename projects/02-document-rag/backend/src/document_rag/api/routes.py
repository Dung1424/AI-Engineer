"""Route HTTP mỏng; file, index, retrieval và câu trả lời có service riêng."""

from fastapi import APIRouter, File, Query, Request, Response, UploadFile

from document_rag.config import LOCAL_WORKSPACE_ID
from document_rag.domain.errors import AppError
from document_rag.domain.schemas import (
    AnswerResponse,
    AskRequest,
    DocumentDetailResponse,
    IndexRequest,
    RetrievalRequest,
    UploadResponse,
)
from document_rag.providers.cloudflare import PROMPT_VERSION
from document_rag.services.answering import evidence
from document_rag.services.parsing import MAX_FILE_BYTES

router = APIRouter(prefix="/api/v1")


def workspace_owner(request: Request) -> str:
    return getattr(request.state, "owner_id", LOCAL_WORKSPACE_ID)


@router.get("/system")
def system(request: Request):
    settings = request.app.state.settings
    return {
        "app_name": "Mây Knowledge",
        "version": "0.2.0",
        "generation": request.app.state.cloudflare.status(),
        "model": settings.cloudflare_model,
        "prompt_version": PROMPT_VERSION,
        "retrieval_recipe": (
            "hybrid_rrf_rerank_neighbors_v2"
            if settings.reranker_enabled
            else "hybrid_rrf_neighbors_v2"
        ),
        "chunking_recipe": "structure_v3_md_txt_pdf",
        "embedding_model": settings.cloudflare_embedding_model,
        "reranker_enabled": settings.reranker_enabled,
        "reranker_model": settings.cloudflare_reranker_model if settings.reranker_enabled else None,
        "default_retrieval": settings.default_retrieval,
        "default_generation": settings.default_generation,
        "session_scope": "local_workspace",
        "limits": {
            "file_bytes": MAX_FILE_BYTES,
            "documents": settings.max_documents,
            "chunk_size": settings.chunk_size,
            "overlap": settings.chunk_overlap,
        },
    }


@router.get("/workspace")
def workspace(request: Request):
    return request.app.state.library_repository.status(workspace_owner(request))


@router.get("/documents")
def documents(request: Request):
    return {"items": request.app.state.library_repository.list(workspace_owner(request))}


@router.post("/documents/upload", status_code=201, response_model=UploadResponse)
def upload_document(request: Request, file: UploadFile = File(...)):
    try:
        content = file.file.read(MAX_FILE_BYTES + 1)
        return request.app.state.library.upload(
            workspace_owner(request), file.filename or "", content
        )
    finally:
        file.file.close()


@router.get("/documents/{document_id}", response_model=DocumentDetailResponse)
def document(document_id: str, request: Request):
    return request.app.state.library_repository.detail(workspace_owner(request), document_id)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, request: Request):
    request.app.state.library_repository.delete(workspace_owner(request), document_id)
    return Response(status_code=204)


@router.post("/documents/{document_id}/versions", status_code=201, response_model=UploadResponse)
def replace_document(document_id: str, request: Request, file: UploadFile = File(...)):
    try:
        return request.app.state.library.upload(
            workspace_owner(request),
            file.filename or "",
            file.file.read(MAX_FILE_BYTES + 1),
            replace_id=document_id,
        )
    finally:
        file.file.close()


def resolve_mode(settings, requested, default):
    selected = requested or default
    if selected != "cloudflare" and not settings.allow_offline_modes:
        raise AppError(
            "mode_disabled", "Các chế độ thử nghiệm không được bật trên ứng dụng này.", 422
        )
    return selected


@router.post("/indexes")
def build_index(payload: IndexRequest, request: Request):
    settings = request.app.state.settings
    backend = resolve_mode(settings, payload.backend, settings.default_retrieval)
    return request.app.state.indexing.build(workspace_owner(request), backend)


@router.post("/search")
def search(payload: RetrievalRequest, request: Request):
    snapshot = request.app.state.indexes.query_snapshot(
        workspace_owner(request), payload.document_ids
    )
    hits, context = request.app.state.retrieval.search(
        snapshot, payload.question, payload.top_k, payload.min_score
    )
    return {
        "index_id": snapshot.index_id,
        "corpus_revision": snapshot.corpus_revision,
        "retrieved": [evidence(hit) for hit in hits],
        "context_ids": [hit["id"] for hit in context],
    }


@router.post("/questions", response_model=AnswerResponse)
def ask(payload: AskRequest, request: Request):
    settings = request.app.state.settings
    mode = resolve_mode(settings, payload.mode, settings.default_generation)
    return request.app.state.answering.ask(
        workspace_owner(request),
        payload.model_copy(update={"mode": mode}),
    )


@router.get("/questions")
def history(
    request: Request,
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
):
    return request.app.state.questions.list(workspace_owner(request), offset, limit)


@router.get("/questions/{question_id}")
def question(question_id: str, request: Request):
    return request.app.state.questions.detail(workspace_owner(request), question_id)


@router.delete("/questions/{question_id}", status_code=204)
def delete_question(question_id: str, request: Request):
    request.app.state.questions.delete(workspace_owner(request), question_id)
    return Response(status_code=204)
