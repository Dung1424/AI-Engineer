"""Bài tự làm; thử tính ví dụ nhỏ trước khi viết hàm."""
import numpy as np

def stable_softmax(scores, temperature=1.0):
    """Vector 1D hữu hạn không rỗng,T hữu hạn>0; trả list xác suất. Sai ValueError."""
    raise NotImplementedError('Tự viết stable_softmax theo docstring và ví dụ.')

def causal_attention(query, key, value):
    """Q/K [L,D],V[L,Dv],các chiều>0 và hữu hạn. Trả tuple(output,weights) là numpy arrays;mask chặn key tương lai. Sai ValueError."""
    raise NotImplementedError('Tự viết causal_attention theo docstring và ví dụ.')
