"""Số học dùng trong lab: không thay tokenizer/embedding model thật."""
import numpy as np

def stable_softmax(values):
    values=np.asarray(values,dtype=float)
    shifted=values-values.max(axis=-1,keepdims=True)
    exponential=np.exp(shifted)
    return exponential/exponential.sum(axis=-1,keepdims=True)

def scaled_attention(query,key,value,causal=False):
    query,key,value=map(lambda item:np.asarray(item,dtype=float),(query,key,value))
    if query.ndim!=2 or key.ndim!=2 or value.ndim!=2 or query.shape[1]!=key.shape[1] or key.shape[0]!=value.shape[0]:
        raise ValueError('Shape Q/K/V không tương thích.')
    scores=query@key.T/np.sqrt(query.shape[1])
    if causal:
        if query.shape[0]!=key.shape[0]: raise ValueError('Lab causal yêu cầu Q/K cùng số vị trí.')
        scores=np.where(np.triu(np.ones_like(scores,dtype=bool),k=1),-np.inf,scores)
    weights=stable_softmax(scores)
    return weights@value,weights
