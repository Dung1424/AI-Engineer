"""Chunk theo từng trang, giữ offset chính xác trên văn bản canonical."""

import hashlib

from document_rag.domain.schemas import ChunkData


def split_pages(document_id, title, sha256, pages, size=800, overlap=120):
    if not 200 <= size <= 1500 or not 0 <= overlap < size:
        raise ValueError("Kích thước chunk hoặc overlap không hợp lệ.")
    chunks = []
    for page_number, text in enumerate(pages, 1):
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            # Ưu tiên ranh giới dòng, nhưng không để chunk quá ngắn hoặc không tiến lên.
            if end < len(text):
                boundary = text.rfind("\n", start + size // 2, end)
                if boundary > start + overlap:
                    end = boundary + 1
            piece = text[start:end]
            if piece.strip():
                ordinal = len(chunks)
                suffix = hashlib.sha256(piece.encode()).hexdigest()[:12]
                chunks.append(
                    ChunkData(
                        id=f"{document_id}:{ordinal:04d}:{suffix}",
                        document_id=document_id,
                        title=title,
                        document_sha256=sha256,
                        page=page_number,
                        ordinal=ordinal,
                        start=start,
                        end=end,
                        text=piece,
                    ).model_dump()
                )
            if end == len(text):
                break
            start = end - overlap
    return chunks
