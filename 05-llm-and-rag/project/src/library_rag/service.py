"""Điều phối retrieval, context, generation và citation validation."""
import time
from library_rag.config import ABSTENTION_TEXT,MIN_SCORE,MAX_CONTEXT_CHARS
from library_rag.prompting import pack_context
from library_rag.providers import ProviderError
from library_rag.schemas import AskResponse,Citation

class RagService:
    def __init__(self,retriever,generator,min_score=MIN_SCORE,max_context_chars=MAX_CONTEXT_CHARS):
        if not 0<=min_score<=1: raise ValueError('Ngưỡng phải trong [0,1].')
        self.retriever,self.generator=retriever,generator
        self.min_score,self.max_context_chars=min_score,max_context_chars

    def ask(self,question,top_k=3):
        started=time.perf_counter()
        hits=self.retriever.search(question,top_k)
        context=pack_context([hit for hit in hits if hit.score>=self.min_score],self.max_context_chars)
        answer,citations,abstained=ABSTENTION_TEXT,[],True
        if context:
            draft=self.generator.generate(question,context)
            known={hit.chunk.chunk_id:hit.chunk for hit in context}
            if draft.abstained:
                if draft.citation_ids: raise ProviderError('Response abstained không được đính citation.')
            else:
                if not draft.answer.strip() or not draft.citation_ids or len(set(draft.citation_ids))!=len(draft.citation_ids) or not set(draft.citation_ids)<=set(known):
                    raise ProviderError('Model trả citation/answer không hợp lệ; không tự gắn nguồn thay.')
                answer,abstained=draft.answer,False
                citations=[Citation(chunk_id=key,document_id=known[key].document_id,quote=known[key].text) for key in draft.citation_ids]
        return AskResponse(answer=answer,abstained=abstained,citations=citations,mode=self.generator.mode,
                           retrieval_backend=self.retriever.backend,index_fingerprint=self.retriever.index_fingerprint,
                           retrieved_ids=[hit.chunk.chunk_id for hit in hits],latency_ms=(time.perf_counter()-started)*1000)
