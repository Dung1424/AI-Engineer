"""Đáp án tham khảo schema; semantics kiểm tra ở service riêng."""
from library_rag.schemas import GenerationDraft

def parse_draft(raw):
    """Chuỗi JSON đúng schema GenerationDraft (strict,không khóa thừa); trả dict. Sai báo ValueError."""
    if not isinstance(raw,str): raise ValueError("Cần chuỗi JSON.")
    return GenerationDraft.model_validate_json(raw).model_dump()
