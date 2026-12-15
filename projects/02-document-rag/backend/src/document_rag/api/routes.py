"""Route HTTP mỏng; file, index, retrieval và câu trả lời có service riêng."""

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile

from document_rag.api.dependencies import current_owner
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
        "session_scope": "private_account",
        "limits": {
            "file_bytes": MAX_FILE_BYTES,
            "documents": settings.max_documents,
            "chunk_size": settings.chunk_size,
            "overlap": settings.chunk_overlap,
        },
    }


@router.get("/workspace")
def workspace(request: Request, owner=Depends(current_owner)):
    return request.app.state.library_repository.status(owner)


@router.get("/documents")
def documents(request: Request, owner=Depends(current_owner)):
    return {"items": request.app.state.library_repository.list(owner)}


@router.post("/documents/upload", status_code=201, response_model=UploadResponse)
def upload_document(request: Request, file: UploadFile = File(...), owner=Depends(current_owner)):
    try:
        content = file.file.read(MAX_FILE_BYTES + 1)
        return request.app.state.library.upload(owner, file.filename or "", content)
    finally:
        file.file.close()


@router.get("/documents/{document_id}", response_model=DocumentDetailResponse)
def document(document_id: str, request: Request, owner=Depends(current_owner)):
    return request.app.state.library_repository.detail(owner, document_id)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, request: Request, owner=Depends(current_owner)):
    request.app.state.library_repository.delete(owner, document_id)
    return Response(status_code=204)


@router.post("/documents/{document_id}/versions", status_code=201, response_model=UploadResponse)
def replace_document(
    document_id: str, request: Request, file: UploadFile = File(...), owner=Depends(current_owner)
):
    try:
        return request.app.state.library.upload(
            owner, file.filename or "", file.file.read(MAX_FILE_BYTES + 1), replace_id=document_id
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
def build_index(payload: IndexRequest, request: Request, owner=Depends(current_owner)):
    settings = request.app.state.settings
    backend = resolve_mode(settings, payload.backend, settings.default_retrieval)
    return request.app.state.indexing.build(owner, backend)


@router.post("/search")
def search(payload: RetrievalRequest, request: Request, owner=Depends(current_owner)):
    snapshot = request.app.state.indexes.query_snapshot(owner, payload.document_ids)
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
def ask(payload: AskRequest, request: Request, owner=Depends(current_owner)):
    settings = request.app.state.settings
    mode = resolve_mode(settings, payload.mode, settings.default_generation)
    return request.app.state.answering.ask(
        owner,
        payload.model_copy(update={"mode": mode}),
        session_guard=request.app.state.auth.guard(request),
    )


@router.get("/questions")
def history(
    request: Request,
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    owner=Depends(current_owner),
):
    return request.app.state.questions.list(owner, offset, limit)


@router.get("/questions/{question_id}")
def question(question_id: str, request: Request, owner=Depends(current_owner)):
    return request.app.state.questions.detail(owner, question_id)


@router.delete("/questions/{question_id}", status_code=204)
def delete_question(question_id: str, request: Request, owner=Depends(current_owner)):
    request.app.state.questions.delete(owner, question_id)
    return Response(status_code=204)
