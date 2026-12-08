"""Đáp án tham khảo hình học và recall theo document unique."""
import numpy as np

def cosine_similarity_vectors(left,right):
    """Hai vector 1D cùng chiều>0,hữu hạn,norm>0. Trả float cosine; sai ValueError."""
    left,right=map(lambda item:np.asarray(item,dtype=float),(left,right))
    if left.ndim!=1 or right.shape!=left.shape or not left.size or not np.isfinite(left).all() or not np.isfinite(right).all() or np.linalg.norm(left)==0 or np.linalg.norm(right)==0:
        raise ValueError("Cần hai vector hợp lệ khác zero.")
    return float(left@right/(np.linalg.norm(left)*np.linalg.norm(right)))

def recall_at_k(ranked_documents,relevant_documents,k):
    """List ID chuỗi; relevant không rỗng,k int>0. Khử trùng rank giữ thứ tự rồi lấy k unique; trả recall. Sai ValueError."""
    if type(k) is not int or k<1 or not relevant_documents or any(not isinstance(item,str) or not item for item in [*ranked_documents,*relevant_documents]):
        raise ValueError("ID và k không hợp lệ.")
    selected=list(dict.fromkeys(ranked_documents))[:k]
    relevant=set(relevant_documents)
    return len(set(selected)&relevant)/len(relevant)
