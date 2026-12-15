"""Lập chỉ mục tăng dần: snapshot corpus → tái dùng vector chưa đổi → encode phần mới → publish."""

import time

import numpy as np

from document_rag.domain.entities import EncodedCorpus
from document_rag.domain.errors import InputError

DOCUMENT_INPUT_VERSION = "section_path_and_text_v2"


class IndexingService:
    def __init__(self, library, indexes, embedders):
        self.library, self.indexes, self.embedders = library, indexes, embedders

    def build(self, owner_id, backend):
        started = time.perf_counter()
        revision, previous_id, chunks = self.library.corpus(owner_id)
        if not chunks:
            raise InputError("empty_corpus", "Thêm tài liệu có văn bản trước khi lập chỉ mục.")
        texts = [
            (chunk.get("section_path", "") + "\n" + chunk["text"]).strip()
            if backend != "tfidf"
            else chunk["text"]
            for chunk in chunks
        ]
        embedder = self.embedders[backend]
        reused_chunks = 0
        embedded_chunks = len(chunks)
        encoded = None

        if (
            backend != "tfidf"
            and previous_id
            and hasattr(self.indexes, "previous_vectors")
            and hasattr(embedder, "can_reuse")
        ):
            previous = self.indexes.previous_vectors(owner_id, previous_id)
            if previous is not None:
                prev_recipe, vector_map = previous
                if prev_recipe.get(
                    "document_input"
                ) == DOCUMENT_INPUT_VERSION and embedder.can_reuse(prev_recipe):
                    missing_positions = [
                        pos for pos, chunk in enumerate(chunks) if chunk["id"] not in vector_map
                    ]
                    if not missing_positions:
                        matrix = np.vstack([vector_map[chunk["id"]] for chunk in chunks]).astype(
                            "<f4", copy=False
                        )
                        encoded = EncodedCorpus(matrix, dict(prev_recipe))
                        reused_chunks = len(chunks)
                        embedded_chunks = 0
                    elif len(missing_positions) < len(chunks):
                        missing_texts = [texts[pos] for pos in missing_positions]
                        fresh = embedder.build(missing_texts)
                        fresh_matrix = np.asarray(fresh.matrix, dtype="<f4")
                        prev_dim = int(prev_recipe.get("dimension", 0))
                        if fresh_matrix.ndim == 2 and fresh_matrix.shape[1] == prev_dim:
                            merged = np.empty((len(chunks), prev_dim), dtype="<f4")
                            fresh_iter = iter(fresh_matrix)
                            for pos, chunk in enumerate(chunks):
                                cached = vector_map.get(chunk["id"])
                                merged[pos] = cached if cached is not None else next(fresh_iter)
                            encoded = EncodedCorpus(merged, dict(fresh.recipe))
                            reused_chunks = len(chunks) - len(missing_positions)
                            embedded_chunks = len(missing_positions)

        if encoded is None:
            encoded = embedder.build(texts)
            reused_chunks = 0
            embedded_chunks = len(chunks)

        encoded.recipe["document_input"] = DOCUMENT_INPUT_VERSION if backend != "tfidf" else "text"
        index = self.indexes.publish(owner_id, revision, previous_id, chunks, encoded)
        return {
            "index": index,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            "reused_chunks": reused_chunks,
            "embedded_chunks": embedded_chunks,
        }
