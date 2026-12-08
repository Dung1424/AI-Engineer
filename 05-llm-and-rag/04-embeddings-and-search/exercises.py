"""Bài tự làm; thử tính ví dụ nhỏ trước khi viết hàm."""
import numpy as np

def cosine_similarity_vectors(left, right):
    """Hai vector 1D cùng chiều>0,hữu hạn,norm>0. Trả float cosine; sai ValueError."""
    raise NotImplementedError('Tự viết cosine_similarity_vectors theo docstring và ví dụ.')

def recall_at_k(ranked_documents, relevant_documents, k):
    """List ID chuỗi; relevant không rỗng,k int>0. Khử trùng rank giữ thứ tự rồi lấy k unique; trả recall. Sai ValueError."""
    raise NotImplementedError('Tự viết recall_at_k theo docstring và ví dụ.')
