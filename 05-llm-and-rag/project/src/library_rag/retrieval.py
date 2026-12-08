"""Khôi phục chỉ mục; score cosine không phải xác suất câu trả lời đúng."""
import hashlib
import json
from pathlib import Path
import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from library_rag.config import INDEX_VERSION
from library_rag.providers import ProviderError
from library_rag.schemas import Chunk,SearchHit

class Retriever:
    def __init__(self,index_path,client=None):
        content=Path(index_path).read_bytes()
        self.index_fingerprint=hashlib.sha256(content).hexdigest()
        payload=json.loads(content)
        if payload.get('format_version')!=INDEX_VERSION or payload.get('backend') not in {'tfidf','ollama'}:
            raise ValueError('Chỉ mục sai format/backend.')
        self.chunks=[Chunk.model_validate(item) for item in payload['chunks']]
        if not self.chunks or len({item.chunk_id for item in self.chunks})!=len(self.chunks): raise ValueError('Chunks rỗng hoặc ID lặp.')
        self.backend=payload['backend']
        self.client=client
        if self.backend=='tfidf':
            if payload.get('sklearn_version')!=sklearn.__version__: raise ValueError('Phiên bản sklearn khác lúc lập chỉ mục.')
            self.vectorizer=TfidfVectorizer(ngram_range=(1,2),lowercase=True,strip_accents='unicode',vocabulary=payload['vocabulary'])
            self.vectorizer.idf_=np.asarray(payload['idf'],dtype=float)
            if not np.isfinite(self.vectorizer.idf_).all(): raise ValueError('IDF không hữu hạn.')
            self.matrix=self.vectorizer.transform([chunk.text for chunk in self.chunks])
        else:
            if client is None or client.embedding_model!=payload.get('embedding_model'): raise ValueError('Query phải dùng cùng embedding model với index.')
            self.matrix=np.asarray(payload['vectors'],dtype=float)
            if self.matrix.ndim!=2 or self.matrix.shape[0]!=len(self.chunks) or not np.isfinite(self.matrix).all() or np.any(np.linalg.norm(self.matrix,axis=1)==0): raise ValueError('Vector index không hợp lệ.')

    def search(self,question,top_k=3):
        if not isinstance(question,str) or not question.strip() or not 1<=top_k<=5: raise ValueError('Cần câu hỏi và top_k trong 1–5.')
        if self.backend=='tfidf': query=self.vectorizer.transform([question])
        else:
            query=self.client.embed([question])
            if query.shape[1]!=self.matrix.shape[1]: raise ProviderError('Chiều embedding query/index không khớp; kiểm tra model và lập lại index khi cần.')
        scores=cosine_similarity(query,self.matrix)[0]
        indices=sorted(range(len(scores)),key=lambda index:(-scores[index],self.chunks[index].chunk_id))
        return [SearchHit(chunk=self.chunks[index],score=float(scores[index])) for index in indices[:top_k] if scores[index]>0]
