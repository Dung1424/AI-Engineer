"""Cosine kết hợp từ khóa, reranker tùy chọn và đoạn liền kề; lọc quyền trước xếp hạng."""

import json
import math
import time

import numpy as np

from document_rag.domain.errors import ConflictError, ProviderError
from document_rag.services.ranking import fused_ranking, lexical_match_flags, lexical_scores


class RetrievalService:
    def __init__(self, embedders, context_chars, reranker=None):
        self.embedders, self.context_chars = embedders, context_chars
        self.reranker = reranker

    def search(self, snapshot, question, top_k, min_score, observation=None):
        observation = observation if observation is not None else {}
        backend = snapshot.recipe.get("backend")
        if backend not in self.embedders:
            raise ConflictError("invalid_index", "Backend chỉ mục không được hỗ trợ.")
        step = time.perf_counter()
        embedder = self.embedders[backend]
        if hasattr(embedder, "query_observed"):
            raw = embedder.query_observed(question, snapshot.recipe, observation)
        else:
            raw = embedder.query(question, snapshot.recipe)
        observation["query_embedding_ms"] = round((time.perf_counter() - step) * 1000, 2)
        vector = np.asarray(raw, dtype=float)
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
        step = time.perf_counter()
        row_norms = np.linalg.norm(snapshot.matrix, axis=1)
        scores = np.divide(
            snapshot.matrix @ vector,
            row_norms * query_norm,
            out=np.zeros(len(row_norms)),
            where=row_norms > 0,
        )
        identifiers = [chunk["id"] for chunk in snapshot.chunks]
        hybrid = backend in {"cloudflare", "sentence_transformers"}
        lexical = lexical_scores(question, snapshot.chunks) if hybrid else np.zeros(len(scores))
        lexical_strong = (
            lexical_match_flags(question, snapshot.chunks, lexical)
            if hybrid
            else [False] * len(scores)
        )
        positions = (
            fused_ranking(scores, lexical, identifiers)
            if hybrid
            else sorted(range(len(scores)), key=lambda i: (-scores[i], identifiers[i]))
        )
        candidates = [
            position
            for position in positions
            if scores[position] > 0
            or (hybrid and lexical_strong[position] and scores[position] >= 0)
        ]

        rerank_scores = {}
        method = "hybrid_rrf_neighbors_v2" if hybrid else "cosine"
        if hybrid and self.reranker is not None and len(candidates) > 1:
            pool = candidates[: max(top_k * 3, 12)]
            passages = [
                (
                    snapshot.chunks[pos].get("section_path", "")
                    + "\n"
                    + snapshot.chunks[pos]["text"]
                ).strip()
                for pos in pool
            ]
            rerank_started = time.perf_counter()
            try:
                scored = self.reranker.rerank(question, passages, observation=observation)
                rerank_scores = {pool[index]: float(score) for index, score in scored}
                candidates = (
                    sorted(
                        pool,
                        key=lambda pos: (
                            -rerank_scores.get(pos, float("-inf")),
                            -scores[pos],
                            identifiers[pos],
                        ),
                    )
                    + candidates[len(pool) :]
                )
                method = "hybrid_rrf_rerank_neighbors_v2"
                observation["reranker_status"] = "applied"
                observation["reranked_count"] = len(pool)
            except ProviderError as exc:
                if exc.code in {"provider_auth_error", "model_not_configured"}:
                    raise
                # Giữ thứ tự RRF khi reranker gặp lỗi tạm thời, đồng thời ghi rõ vào diagnostics.
                observation["reranker_status"] = "fallback"
                observation["reranker_error_code"] = exc.code
            finally:
                observation["reranker_ms"] = round((time.perf_counter() - rerank_started) * 1000, 2)

        anchors = candidates[:top_k]
        observation.update(
            method=method,
            candidate_count=len(candidates) if hybrid else min(top_k, len(positions)),
            corpus_chunks=len(snapshot.chunks),
            anchor_count=len(anchors),
        )

        def hit(position, kind="ranked"):
            return {
                **snapshot.chunks[position],
                "score": round(float(np.clip(scores[position], -1, 1)), 6),
                "source_type": kind,
            }

        hits = [hit(position) for position in anchors]
        context, used, chosen = [], 0, set()

        def add(position, kind):
            nonlocal used
            item = hit(position, kind)
            size = len(
                json.dumps(
                    {
                        "chunk_id": item["id"],
                        "text": item["text"],
                        "title": item["title"],
                        "page": item["page"],
                        "section_path": item.get("section_path", ""),
                    },
                    ensure_ascii=False,
                )
            )
            if position in chosen or len(context) >= 8 or used + size > self.context_chars:
                return False
            chosen.add(position)
            used += size
            context.append(item)
            if kind == "adjacent":
                hits.append(item)
            return True

        rerank_is_probability = bool(rerank_scores) and all(
            0.0 <= value <= 1.0 for value in rerank_scores.values()
        )

        def is_qualified(position):
            if scores[position] >= min_score:
                return True
            if not hybrid or min_score >= 0.9 or scores[position] < 0:
                return False
            if position in rerank_scores:
                raw_score = rerank_scores[position]
                if rerank_is_probability:
                    probability = raw_score
                else:
                    logit = max(-60.0, min(60.0, raw_score))
                    probability = 1.0 / (1.0 + math.exp(-logit))
                if probability >= 0.5:
                    return True
                if probability < 0.05:
                    return False
            return lexical_strong[position]

        qualified = [position for position in anchors if is_qualified(position)]
        lexical_rescued = sum(
            1
            for position in qualified
            if bool(scores[position] < min_score) and lexical_strong[position]
        )
        for position in qualified:
            add(position, "ranked")
        if hybrid:
            by_key = {
                (chunk["document_id"], chunk["page"], chunk["ordinal"]): position
                for position, chunk in enumerate(snapshot.chunks)
            }
            neighbors = set()
            for position in qualified:
                chunk = snapshot.chunks[position]
                for offset in [-1, 1]:
                    adjacent = by_key.get(
                        (chunk["document_id"], chunk["page"], chunk["ordinal"] + offset)
                    )
                    if adjacent is not None and adjacent not in anchors:
                        neighbors.add(adjacent)
            ordered = sorted(neighbors, key=lambda i: (-lexical[i], -scores[i], identifiers[i]))
            added = 0
            for position in ordered:
                if added >= 2:
                    break
                if (scores[position] > 0 or lexical_strong[position]) and (
                    scores[position] >= min_score or lexical[position] > 0
                ):
                    added += add(position, "adjacent")
        observation.update(
            context_count=len(context),
            adjacent_count=sum(item["source_type"] == "adjacent" for item in context),
            lexical_rescued_count=lexical_rescued,
            context_chars=used,
            ranking_ms=round((time.perf_counter() - step) * 1000, 2),
        )
        return hits, context
