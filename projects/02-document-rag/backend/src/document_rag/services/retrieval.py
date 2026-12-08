"""Xếp hạng cosine, lọc ngưỡng và đóng context; không gọi LLM khi chỉ tìm kiếm."""

import json

import numpy as np

from document_rag.domain.errors import ConflictError


class RetrievalService:
    def __init__(self, embedders, context_chars):
        self.embedders, self.context_chars = embedders, context_chars

    def search(self, snapshot, question, top_k, min_score):
        backend = snapshot.recipe.get("backend")
        if backend not in self.embedders:
            raise ConflictError("invalid_index", "Backend chỉ mục không được hỗ trợ.")
        vector = np.asarray(self.embedders[backend].query(question, snapshot.recipe), dtype=float)
        if (
            vector.ndim != 1
            or vector.shape[0] != snapshot.matrix.shape[1]
            or not np.isfinite(vector).all()
        ):
            raise ConflictError(
                "embedding_dimension_changed",
                "Vector câu hỏi không khớp chỉ mục. Hãy kiểm tra model và lập lại.",
            )
        query_norm = np.linalg.norm(vector)
        if query_norm == 0:
            return [], []
        row_norms = np.linalg.norm(snapshot.matrix, axis=1)
        scores = np.divide(
            snapshot.matrix @ vector,
            row_norms * query_norm,
            out=np.zeros(len(row_norms)),
            where=row_norms > 0,
        )
        positions = sorted(range(len(scores)), key=lambda i: (-scores[i], snapshot.chunks[i]["id"]))
        hits = [
            {**snapshot.chunks[i], "score": round(float(np.clip(scores[i], -1, 1)), 6)}
            for i in positions[:top_k]
            if scores[i] > 0
        ]
        context, used = [], 0
        for hit in hits:
            size = len(
                json.dumps(
                    {
                        "id": hit["id"],
                        "text": hit["text"],
                        "title": hit["title"],
                        "page": hit["page"],
                    },
                    ensure_ascii=False,
                )
            )
            if hit["score"] >= min_score and used + size <= self.context_chars:
                context.append(hit)
                used += size
        return hits, context
