"""Tạo một service từ cấu hình; không tự fallback sang chế độ khác."""
from library_rag.config import INDEX_PATH,MIN_SCORE,provider_config
from library_rag.generation import ExtractiveGenerator,OllamaGenerator
from library_rag.providers import OllamaClient
from library_rag.retrieval import Retriever
from library_rag.service import RagService

def create_service(index_path=INDEX_PATH,generator_name='offline',min_score=MIN_SCORE,client=None):
    client=client or OllamaClient(**provider_config())
    retriever=Retriever(index_path,client=client)
    if generator_name=='offline': generator=ExtractiveGenerator()
    elif generator_name=='ollama': generator=OllamaGenerator(client)
    else: raise ValueError('Generator phải là offline hoặc ollama.')
    return RagService(retriever,generator,min_score=min_score)
