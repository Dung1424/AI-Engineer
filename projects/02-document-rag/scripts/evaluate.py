"""Đánh giá baseline trên fixture cố định trong DB tạm; không gọi model hoặc sửa kho người dùng."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from document_rag.cli import initialize_database
from document_rag.config import BACKEND_ROOT, Settings
from document_rag.main import create_app
from fastapi.testclient import TestClient


def evaluate(split):
    cases = json.loads((BACKEND_ROOT / "data/evaluation-cases.json").read_text())
    cases = [case for case in cases if case["split"] == split]
    rows = []
    with TemporaryDirectory() as directory:
        settings = Settings(
            _env_file=None,
            database_path=Path(directory) / "evaluation.sqlite3",
            ollama_model="",
            log_level="ERROR",
        )
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            client.post("/api/v1/samples", json={}).raise_for_status()
            client.post("/api/v1/indexes", json={"backend": "tfidf"}).raise_for_status()
            files = {
                row["id"]: row["filename"]
                for row in client.get("/api/v1/documents").json()["items"]
            }
            for case in cases:
                response = client.post(
                    "/api/v1/questions",
                    json={
                        "question": case["question"],
                        "request_id": "evaluation-" + case["question_id"],
                        "mode": "extractive",
                    },
                )
                response.raise_for_status()
                answer = response.json()
                ranked = list(
                    dict.fromkeys(
                        files[hit["document_id"]] for hit in answer["retrieved"]
                    )
                )
                relevant = set(case["relevant_documents"])
                terms = case["expected_terms"]
                rows.append(
                    {
                        "question_id": case["question_id"],
                        "question": case["question"],
                        "answerable": case["answerable"],
                        "document_recall_at_3": len(relevant.intersection(ranked))
                        / len(relevant)
                        if relevant
                        else None,
                        "mrr_at_3": next(
                            (
                                1 / (index + 1)
                                for index, name in enumerate(ranked)
                                if name in relevant
                            ),
                            0,
                        )
                        if relevant
                        else None,
                        "fact_term_coverage_proxy": sum(
                            term.casefold() in answer["answer"].casefold()
                            for term in terms
                        )
                        / len(terms)
                        if terms
                        else None,
                        "abstention_correct": answer["abstained"]
                        == (not case["answerable"]),
                        "citation_membership_valid": all(
                            source["chunk_id"] in answer["context_ids"]
                            for source in answer["citations"]
                        ),
                        "response": answer,
                    }
                )
    positives = [row for row in rows if row["answerable"]]
    report = {
        "split": split,
        "mode": "extractive",
        "retrieval_backend": "tfidf",
        "question_count": len(rows),
        "document_recall_at_3": sum(row["document_recall_at_3"] for row in positives)
        / len(positives),
        "document_mrr_at_3": sum(row["mrr_at_3"] for row in positives) / len(positives),
        "mean_fact_term_coverage_proxy": sum(
            row["fact_term_coverage_proxy"] for row in positives
        )
        / len(positives),
        "abstention_accuracy": sum(row["abstention_correct"] for row in rows)
        / len(rows),
        "citation_membership_rate": sum(
            row["citation_membership_valid"] for row in rows
        )
        / len(rows),
        "limitations": "Bộ giả lập nhỏ. Proxy từ khóa và membership không chứng minh mọi claim; trích đoạn không tự hiểu câu hỏi nào có đáp án. Chưa đo LLM hay embedding neural thật.",
        "results": rows,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    args = parser.parse_args()
    report = evaluate(args.split)
    output = BACKEND_ROOT / "runtime" / f"evaluation-{args.split}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Đã đánh giá", report["question_count"], "câu; chế độ TF-IDF + trích đoạn.")
    print("Recall tài liệu@3:", report["document_recall_at_3"])
    print("Đúng quyết định trả lời/từ chối:", report["abstention_accuracy"])
    print("Báo cáo:", output)
    print(report["limitations"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
