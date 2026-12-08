import json
import httpx
import numpy as np
import pytest
from library_rag.providers import OllamaClient,ProviderError
from library_rag.indexing import build_index
from library_rag.retrieval import Retriever
from library_rag.config import DOCUMENTS_DIR

def test_chat_payload_and_valid_response():
    def handler(request):
        payload=json.loads(request.content)
        assert request.url.path=='/api/chat' and payload['stream'] is False
        assert payload['format']['type']=='object'
        assert payload['options']['temperature']==0
        return httpx.Response(200,json={'done':True,'message':{'content':json.dumps({'answer':'Có nguồn','citation_ids':['a'],'abstained':False})}})
    client=OllamaClient(chat_model='test-model',transport=httpx.MockTransport(handler))
    assert client.generate([{'role':'user','content':'abc'}]).answer=='Có nguồn'

@pytest.mark.parametrize('response',[
    {'done':False,'message':{'content':'{}'}},
    {'done':True,'message':{'content':'not-json'}},
    {'done':True,'message':{'content':'{"answer":"x"}'}},
    {'done':True,'done_reason':'length','message':{'content':'{}'}},
])
def test_bad_chat_response(response):
    client=OllamaClient(chat_model='test-model',transport=httpx.MockTransport(lambda request:httpx.Response(200,json=response)))
    with pytest.raises(ProviderError): client.generate([])

def test_timeout_is_reported():
    def handler(request): raise httpx.ReadTimeout('timeout',request=request)
    client=OllamaClient(chat_model='test-model',transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderError): client.generate([])

@pytest.mark.parametrize('vectors',[[[1,2]],[[0,0],[0,0]],[[1,2],[3]],[[1,float('inf')],[2,3]]])
def test_embedding_shape_and_finite(vectors):
    # JSON không biểu diễn inf chuẩn, nên tách tình huống đó bằng response text có parser hỗ trợ rồi kiểm tra finite.
    client=OllamaClient(embedding_model='test-embed',transport=httpx.MockTransport(lambda request:httpx.Response(200,text=json.dumps({'embeddings':vectors}))))
    with pytest.raises(ProviderError): client.embed(['a','b'])

def test_semantic_index_and_query_use_same_model(tmp_path):
    def handler(request):
        payload=json.loads(request.content)
        assert payload['truncate'] is False and payload['model']=='test-embed'
        return httpx.Response(200,json={'embeddings':[[1.,float(index+1)] for index,_ in enumerate(payload['input'])]})
    client=OllamaClient(embedding_model='test-embed',transport=httpx.MockTransport(handler))
    path=tmp_path/'semantic.json'
    build_index(DOCUMENTS_DIR,path,backend='ollama',client=client)
    assert Retriever(path,client).search('query')
    wrong=OllamaClient(embedding_model='different')
    with pytest.raises(ValueError): Retriever(path,wrong)

def test_changed_embedding_dimension_is_provider_error(tmp_path):
    class Client:
        embedding_model='same-name'
        def __init__(self): self.dimension=2
        def embed(self,texts): return np.ones((len(texts),self.dimension))
    client=Client()
    path=tmp_path/'index.json'
    build_index(DOCUMENTS_DIR,path,backend='ollama',client=client)
    retriever=Retriever(path,client)
    client.dimension=3
    with pytest.raises(ProviderError): retriever.search('query')
