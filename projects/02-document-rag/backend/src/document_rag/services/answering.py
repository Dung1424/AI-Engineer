"""RAG: snapshot → retrieval → context → generation → kiểm citations → commit."""

import logging
import time

from document_rag.domain.errors import AppError
from document_rag.providers.generation import ABSTENTION_TEXT

logger = logging.getLogger(__name__)


def evidence(hit):
    return {
        "chunk_id": hit["id"],
        "document_id": hit["document_id"],
        "document_title": hit["title"],
        "document_sha256": hit["document_sha256"],
        "page": hit["page"],
        "start": hit["start"],
        "end": hit["end"],
        "quote": hit["text"],
        "score": hit["score"],
        "section_path": hit.get("section_path", ""),
        "source_type": hit.get("source_type", "ranked"),
    }


class AnswerService:
    def __init__(self, indexes, questions, retrieval, generators):
        self.indexes, self.questions = indexes, questions
        self.retrieval, self.generators = retrieval, generators

    def ask(self, owner_id, request, session_guard=None):
        started = time.perf_counter()
        snapshot = self.indexes.query_snapshot(owner_id, request.document_ids)
        reservation = self.questions.reserve(owner_id, request, snapshot)
        if reservation.cached_result is not None:
            return reservation.cached_result
        trace = []
        claims = []
        retrieval_observation, generation_observation = {}, {}
        validation_ms = 0
        try:
            step = time.perf_counter()
            hits, context = self.retrieval.search(
                snapshot,
                request.question,
                request.top_k,
                request.min_score,
                observation=retrieval_observation,
            )
            trace.append(
                {
                    "stage": "retrieve",
                    "title": "Tìm đoạn liên quan",
                    "duration_ms": round((time.perf_counter() - step) * 1000, 2),
                    "detail": f"{retrieval_observation.get('candidate_count', len(hits))} ứng viên; "
                    f"{len(context)} đoạn vào ngữ cảnh, gồm {retrieval_observation.get('adjacent_count', 0)} đoạn liền kề.",
                }
            )
            self.questions.record_sources(
                owner_id, reservation, snapshot, [hit["document_id"] for hit in hits]
            )
            if not context:
                answer, abstained, citations = ABSTENTION_TEXT, True, []
                trace.append(
                    {
                        "stage": "generate",
                        "title": "Không gọi bộ sinh",
                        "duration_ms": 0,
                        "detail": "Không có đoạn đạt ngưỡng và budget; trả chưa đủ thông tin.",
                    }
                )
            else:
                step = time.perf_counter()
                draft = self.generators[request.mode].generate(request.question, context)
                trace.append(
                    {
                        "stage": "generate",
                        "title": "Tạo câu trả lời",
                        "duration_ms": round((time.perf_counter() - step) * 1000, 2),
                        "detail": "Trích nguyên đoạn, không gọi LLM."
                        if request.mode == "extractive"
                        else "Model trả JSON; từng ý có đoạn nguồn nguyên văn.",
                    }
                )
                validation_started = time.perf_counter()
                generation_observation = draft.observation
                claims = draft.claims
                known = {hit["id"]: hit for hit in context}
                if draft.abstained:
                    if draft.citation_ids:
                        raise AppError(
                            "invalid_citations",
                            "Model từ chối trả lời nhưng vẫn gắn citation.",
                            502,
                        )
                    answer, abstained, citations = ABSTENTION_TEXT, True, []
                else:
                    ids = draft.citation_ids
                    if (
                        not draft.answer.strip()
                        or not ids
                        or len(ids) != len(set(ids))
                        or not set(ids).issubset(known)
                    ):
                        raise AppError(
                            "invalid_citations",
                            "Citation phải thuộc đúng context đã gửi, không lặp hoặc tự bịa.",
                            502,
                        )
                    answer, abstained = draft.answer.strip(), False
                    citations = [evidence(known[key]) for key in ids]
                validation_ms = round((time.perf_counter() - validation_started) * 1000, 2)
            trace.append(
                {
                    "stage": "validate",
                    "title": "Kiểm tra và gắn nguồn",
                    "duration_ms": validation_ms,
                    "detail": f"{len(citations)} citation được ánh xạ từ chunk thật; chưa kiểm chứng tự động mọi claim.",
                }
            )
            result = {
                "question": request.question,
                "mode": request.mode,
                "retrieval_backend": snapshot.recipe["backend"],
                "index_id": snapshot.index_id,
                "corpus_revision": snapshot.corpus_revision,
                "answer": answer,
                "abstained": abstained,
                "claims": claims,
                "citations": citations,
                "retrieved": [evidence(hit) for hit in hits],
                "context_ids": [hit["id"] for hit in context],
                "parameters": request.model_dump(),
                "trace": trace,
                "diagnostics": {
                    "retrieval": retrieval_observation,
                    "generation": generation_observation,
                },
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
            return self.questions.complete(
                owner_id, reservation, snapshot, result, session_guard=session_guard
            )
        except AppError as error:
            self.questions.fail(owner_id, reservation, error)
            raise
        except Exception as exc:
            logger.error(
                "rag_failed type=%s question_id=%s", type(exc).__name__, reservation.question_id
            )
            error = AppError(
                "processing_error", "Lượt hỏi gặp lỗi xử lý. Yêu cầu đã lưu để thử lại.", 500
            )
            self.questions.fail(owner_id, reservation, error)
            raise error from exc
