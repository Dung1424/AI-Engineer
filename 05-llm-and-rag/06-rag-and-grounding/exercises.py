"""Bài tự làm; thử tính ví dụ nhỏ trước khi viết hàm."""

def pack_evidence(items, max_chars):
    """List dict có id/text str không rỗng;budget int>=0. Chi phí len(id)+len(text)+32,greedy giữ thứ tự/bỏ item quá chỗ. Trả list,không mutate; sai ValueError."""
    raise NotImplementedError('Tự viết pack_evidence theo docstring và ví dụ.')

def validate_citations(citation_ids, allowed_ids):
    """List citation ID str không rỗng,trong tập allowed,không lặp; list rỗng được phép cho abstain. Trả True; sai ValueError."""
    raise NotImplementedError('Tự viết validate_citations theo docstring và ví dụ.')
