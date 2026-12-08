"""Một lần index là snapshot corpus → encode → publish với kiểm revision."""

import time

from document_rag.domain.errors import InputError


class IndexingService:
    def __init__(self, library, indexes, embedders):
        self.library, self.indexes, self.embedders = library, indexes, embedders

    def build(self, owner_id, backend):
        started = time.perf_counter()
        revision, previous_id, chunks = self.library.corpus(owner_id)
        if not chunks:
            raise InputError("empty_corpus", "Thêm tài liệu có văn bản trước khi lập chỉ mục.")
        encoded = self.embedders[backend].build([chunk["text"] for chunk in chunks])
        index = self.indexes.publish(owner_id, revision, previous_id, chunks, encoded)
        return {"index": index, "duration_ms": round((time.perf_counter() - started) * 1000, 2)}
