"""Đáp án tham khảo budget và citation membership,không chứng minh faithfulness."""

def pack_evidence(items,max_chars):
    """List dict có id/text str không rỗng;budget int>=0. Chi phí len(id)+len(text)+32,greedy giữ thứ tự/bỏ item quá chỗ. Trả list,không mutate; sai ValueError."""
    if type(max_chars) is not int or max_chars<0 or any(not isinstance(item,dict) or not isinstance(item.get('id'),str) or not item['id'] or not isinstance(item.get('text'),str) or not item['text'] for item in items):
        raise ValueError("Evidence/budget không hợp lệ.")
    selected=[]
    remaining=max_chars
    for item in items:
        cost=len(item['id'])+len(item['text'])+32
        if cost<=remaining:
            selected.append(item)
            remaining-=cost
    return selected

def validate_citations(citation_ids,allowed_ids):
    """List citation ID str không rỗng,trong tập allowed,không lặp; list rỗng được phép cho abstain. Trả True; sai ValueError."""
    if any(not isinstance(item,str) or not item for item in citation_ids) or len(set(citation_ids))!=len(citation_ids) or not set(citation_ids)<=set(allowed_ids):
        raise ValueError("Citation lặp hoặc ngoài context.")
    return True
