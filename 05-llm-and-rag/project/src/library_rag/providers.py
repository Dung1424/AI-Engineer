"""HTTP adapter Ollama; offline không gọi vào module này để giả làm LLM."""
import httpx
import numpy as np
from pydantic import ValidationError
from library_rag.schemas import GenerationDraft

class ProviderError(RuntimeError):
    pass

class OllamaClient:
    def __init__(self,base_url='http://127.0.0.1:11434',chat_model='',embedding_model='',transport=None):
        self.base_url=base_url.rstrip('/')
        self.chat_model=chat_model
        self.embedding_model=embedding_model
        self.transport=transport

    def post(self,endpoint,payload):
        try:
            with httpx.Client(base_url=self.base_url,timeout=httpx.Timeout(60.,connect=5.),transport=self.transport,follow_redirects=False) as client:
                response=client.post(endpoint,json=payload)
                response.raise_for_status()
                data=response.json()
            if not isinstance(data,dict): raise ValueError('Response không là object.')
            return data
        except (httpx.HTTPError,ValueError) as exc:
            raise ProviderError('Provider không sẵn sàng hoặc trả response không hợp lệ; kiểm tra model/địa chỉ. Không tự chuyển sang offline.') from exc

    def embed(self,texts):
        if not self.embedding_model: raise ProviderError('Chưa đặt OLLAMA_EMBED_MODEL.')
        data=self.post('/api/embed',{'model':self.embedding_model,'input':texts,'truncate':False})
        try:
            vectors=np.asarray(data['embeddings'],dtype=float)
            if vectors.ndim!=2 or vectors.shape[0]!=len(texts) or vectors.shape[1]<1 or not np.isfinite(vectors).all() or np.any(np.linalg.norm(vectors,axis=1)==0):
                raise ValueError('Embedding sai shape hoặc không hữu hạn.')
            return vectors
        except (KeyError,TypeError,ValueError) as exc:
            raise ProviderError('Provider trả embeddings không hợp lệ.') from exc

    def generate(self,messages):
        if not self.chat_model: raise ProviderError('Chưa đặt OLLAMA_CHAT_MODEL.')
        data=self.post('/api/chat',{'model':self.chat_model,'messages':messages,'stream':False,
            'format':GenerationDraft.model_json_schema(), 'options':{'temperature':0,'num_predict':384,'num_ctx':4096}})
        try:
            if data.get('done') is not True or data.get('done_reason')=='length':
                raise ValueError('Model chưa hoàn thành response.')
            return GenerationDraft.model_validate_json(data['message']['content'])
        except (KeyError,TypeError,ValueError,ValidationError) as exc:
            raise ProviderError('Model không trả JSON hoàn chỉnh đúng schema.') from exc
