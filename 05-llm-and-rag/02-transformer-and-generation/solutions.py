"""Đáp án tham khảo softmax và attention số nhỏ."""
import numpy as np

def stable_softmax(scores, temperature=1.):
    """Vector 1D hữu hạn không rỗng,T hữu hạn>0; trả list xác suất. Sai ValueError."""
    values=np.asarray(scores,dtype=float)
    if values.ndim!=1 or not values.size or not np.isfinite(values).all() or not np.isfinite(temperature) or temperature<=0:
        raise ValueError("Cần logits hữu hạn và temperature dương.")
    scaled=values/temperature
    exponential=np.exp(scaled-scaled.max())
    return (exponential/exponential.sum()).tolist()

def causal_attention(query,key,value):
    """Q/K [L,D],V[L,Dv],các chiều>0 và hữu hạn. Trả tuple(output,weights) là numpy arrays;mask chặn key tương lai. Sai ValueError."""
    query,key,value=map(lambda item:np.asarray(item,dtype=float),(query,key,value))
    if any(item.ndim!=2 or 0 in item.shape or not np.isfinite(item).all() for item in [query,key,value]) or query.shape!=key.shape or key.shape[0]!=value.shape[0]:
        raise ValueError("Sai shape hoặc giá trị Q/K/V.")
    scores=query@key.T/np.sqrt(query.shape[1])
    scores=np.where(np.triu(np.ones_like(scores,dtype=bool),1),-np.inf,scores)
    exponential=np.exp(scores-scores.max(axis=1,keepdims=True))
    weights=exponential/exponential.sum(axis=1,keepdims=True)
    return weights@value,weights
