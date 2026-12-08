"""Đáp án tham khảo reciprocal rank theo document unique."""

def reciprocal_rank(ranked_documents,relevant_documents,k):
    """ID là str không rỗng,relevant không rỗng,k int>0. Unique rank giữ thứ tự,trong k tài liệu đầu:1/rank relevant đầu hoặc0. Sai ValueError."""
    if type(k) is not int or k<1 or not relevant_documents or any(not isinstance(item,str) or not item for item in [*ranked_documents,*relevant_documents]):
        raise ValueError("ID/k không hợp lệ.")
    relevant=set(relevant_documents)
    for rank,document in enumerate(list(dict.fromkeys(ranked_documents))[:k],1):
        if document in relevant: return 1/rank
    return 0.
