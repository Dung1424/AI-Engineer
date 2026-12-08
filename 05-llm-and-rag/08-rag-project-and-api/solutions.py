"""Đáp án tham khảo kiểm tra quyết định trả lời/từ chối."""

def validate_answer_state(answer,citation_ids,abstained):
    """answer str không trắng,abstained bool đúng kiểu,citation list ID str không rỗng/không trùng. Abstain cần citation rỗng;answered cần ít nhất1. Trả True; sai ValueError."""
    if not isinstance(answer,str) or not answer.strip() or type(abstained) is not bool or not isinstance(citation_ids,list) or any(not isinstance(item,str) or not item for item in citation_ids) or len(set(citation_ids))!=len(citation_ids):
        raise ValueError("Sai cấu trúc trạng thái trả lời.")
    if (abstained and citation_ids) or (not abstained and not citation_ids):
        raise ValueError("Quyết định/citation không nhất quán.")
    return True
