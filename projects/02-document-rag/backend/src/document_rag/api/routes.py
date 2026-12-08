"""Route HTTP mỏng; file, index, retrieval và câu trả lời có service riêng."""

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile

from document_rag.api.dependencies import current_owner
from document_rag.config import BACKEND_ROOT
from document_rag.domain.schemas import (
    AnswerResponse,
    AskRequest,
    DocumentDetailResponse,
    IndexRequest,
    RetrievalRequest,
    UploadResponse,
)
from document_rag.services.answering import evidence
from document_rag.services.parsing import MAX_FILE_BYTES

router = APIRouter(prefix="/api/v1")


@router.get("/system")
def system(request: Request):
    return {
        "app_name": "Mây Knowledge",
        "version": "0.1.0",
        "ollama": request.app.state.ollama.status(),
        "model": request.app.state.settings.ollama_model or None,
        "semantic": request.app.state.semantic.status(),
        "default_retrieval": "tfidf",
        "default_generation": "extractive",
        "session_scope": "anonymous_browser",
        "limits": {
            "file_bytes": MAX_FILE_BYTES,
            "documents": request.app.state.settings.max_documents,
            "chunk_size": request.app.state.settings.chunk_size,
            "overlap": request.app.state.settings.chunk_overlap,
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


@router.post("/samples")
def samples(request: Request, owner=Depends(current_owner)):
    imported = []
    for file in sorted((BACKEND_ROOT / "data" / "documents").glob("*.md")):
        result = request.app.state.library.upload(owner, file.name, file.read_bytes())
        imported.append({"id": result["document"]["id"], "duplicate": result["duplicate"]})
    return {
        "documents": imported,
        "message": "Đã nạp tài liệu Thư viện Mây giả lập; cần lập chỉ mục trước khi hỏi.",
    }


@router.post("/indexes")
def build_index(payload: IndexRequest, request: Request, owner=Depends(current_owner)):
    return request.app.state.indexing.build(owner, payload.backend)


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
    return request.app.state.answering.ask(owner, payload)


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
