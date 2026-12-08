"""API cục bộ: nạp index một lần; model/địa chỉ do cấu hình server chọn."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
from fastapi import FastAPI,HTTPException
from library_rag.config import INDEX_PATH,MIN_SCORE
from library_rag.factory import create_service
from library_rag.providers import ProviderError
from library_rag.schemas import AskRequest,AskResponse

def create_app(index_path=None,generator_name=None):
    path=Path(index_path or os.environ.get('RAG_INDEX_PATH',INDEX_PATH))
    name=generator_name or os.environ.get('RAG_GENERATOR','offline')
    threshold=float(os.environ.get('RAG_MIN_SCORE',MIN_SCORE))
    @asynccontextmanager
    async def lifespan(application):
        application.state.service=create_service(path,name,threshold) if path.is_file() else None
        yield
    application=FastAPI(title='Hỏi đáp thư viện giả lập có nguồn',lifespan=lifespan)
    def service():
        if application.state.service is None: raise HTTPException(503,'Chưa có chỉ mục; chạy library-rag-index rồi khởi động lại API.')
        return application.state.service
    @application.get('/health')
    def health():
        current=service()
        return {'status':'index_ready','mode':current.generator.mode,'retrieval_backend':current.retriever.backend,
                'min_score':current.min_score,
                'provider_connectivity':'not_checked','index_fingerprint':current.retriever.index_fingerprint}
    @application.post('/search')
    def search(request:AskRequest):
        try: return service().retriever.search(request.question,request.top_k)
        except ProviderError as exc: raise HTTPException(502,str(exc)) from exc
    @application.post('/ask',response_model=AskResponse)
    def ask(request:AskRequest):
        try: return service().ask(request.question,request.top_k)
        except ProviderError as exc: raise HTTPException(502,str(exc)) from exc
    return application

app=create_app()
