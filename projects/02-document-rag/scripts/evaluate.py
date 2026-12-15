"""Đánh giá fixture tổng hợp trong DB tạm; --engine cloudflare gọi model thật."""

import argparse
import hashlib
import json
import logging
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from document_rag.cli import initialize_database
from document_rag.config import BACKEND_ROOT, Settings
from document_rag.main import create_app
from document_rag.providers.cloudflare import PROMPT_VERSION


def evaluate(split, engine="baseline", only=None):
    logging.basicConfig(level=logging.ERROR, force=True)
    cases = json.loads((BACKEND_ROOT / "data/evaluation-cases.json").read_text())
    cases = [
        case
        for case in cases
        if case["split"] == split and (not only or case["question_id"] in only)
    ]
    if not cases:
        raise ValueError("Không có câu hỏi khớp bộ lọc.")
    source_files = sorted((BACKEND_ROOT / "data/documents").glob("*.md"))
    if len(source_files) != 8:
        raise ValueError("Runner chỉ nhận đúng tám fixture tổng hợp đã xác định.")
    source_manifest = {
        file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in source_files
    }
    started_at = datetime.now(timezone.utc).isoformat()
    rows = []
    with TemporaryDirectory() as directory:
        settings = Settings(
            database_path=Path(directory) / "evaluation.sqlite3",
            allow_offline_modes=engine == "baseline",
            default_generation="extractive" if engine == "baseline" else "cloudflare",
            default_retrieval="tfidf" if engine == "baseline" else "cloudflare",
            log_level="ERROR",
        )
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            client.headers["Origin"] = "http://localhost:5175"
            client.headers["X-CSRF-Token"] = client.get("/api/v1/auth/me").json()["csrf_token"]
            auth = client.post(
                "/api/v1/auth/register",
                json={
                    "email": "evaluation@example.test",
                    "name": "Đánh giá",
                    "password": "EvaluationPass123",
                },
            )
            auth.raise_for_status()
            client.headers["X-CSRF-Token"] = auth.json()["csrf_token"]
            for file in source_files:
                client.post(
                    "/api/v1/documents/upload",
                    files={"file": (file.name, file.read_bytes(), "text/plain")},
                ).raise_for_status()
            indexing_started = time.perf_counter()
            indexed = client.post("/api/v1/indexes", json={})
            indexing_duration_ms = round((time.perf_counter() - indexing_started) * 1000, 2)
            if not indexed.is_success:
                raise RuntimeError(indexed.json()["error"]["message"])

            files = {
                row["id"]: row["filename"]
                for row in client.get("/api/v1/documents").json()["items"]
            }
            for case in cases:
                question_started = time.perf_counter()
                response = client.post(
                    "/api/v1/questions",
                    json={
                        "question": case["question"],
                        "request_id": "evaluation-" + case["question_id"],
                        "mode": settings.default_generation,
                    },
                )
                request_duration_ms = round((time.perf_counter() - question_started) * 1000, 2)
                if not response.is_success:
                    rows.append(
                        {
                            "question_id": case["question_id"],
                            "question": case["question"],
                            "answerable": case["answerable"],
                            "error": response.json().get("error"),
                            "request_duration_ms": request_duration_ms,
                        }
                    )
                    print(
                        case["question_id"]
                        + ": error "
                        + response.json().get("error", {}).get("code", str(response.status_code)),
                        flush=True,
                    )
                    continue
                answer = response.json()
                print(
                    case["question_id"]
                    + ": "
                    + ("abstained" if answer["abstained"] else "answered"),
                    flush=True,
                )
                ranked = list(
                    dict.fromkeys(files[hit["document_id"]] for hit in answer["retrieved"])
                )
                relevant = set(case["relevant_documents"])
                terms = case["expected_terms"]
                rows.append(
                    {
                        "question_id": case["question_id"],
                        "question": case["question"],
                        "answerable": case["answerable"],
                        "document_recall_at_3": len(relevant.intersection(ranked)) / len(relevant)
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
                            term.casefold() in answer["answer"].casefold() for term in terms
                        )
                        / len(terms)
                        if terms
                        else None,
                        "abstention_correct": answer["abstained"] == (not case["answerable"]),
                        "citation_membership_valid": all(
                            source["chunk_id"] in answer["context_ids"]
                            for source in answer["citations"]
                        ),
                        "claim_quotes_exact": all(
                            item["chunk_id"] in answer["context_ids"]
                            and any(
                                source["chunk_id"] == item["chunk_id"]
                                and item["quote"] in source["quote"]
                                for source in answer["citations"]
                            )
                            for claim in answer.get("claims", [])
                            for item in claim["evidence"]
                        ),
                        "request_duration_ms": request_duration_ms,
                        "response": answer,
                    }
                )
    successful = [row for row in rows if "response" in row]
    positives = [row for row in successful if row["answerable"]]
    durations = sorted(row["request_duration_ms"] for row in rows)
    report = {
        "started_at": started_at,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "prompt_version": PROMPT_VERSION,
        "fixture_sha256": source_manifest,
        "code_sha256": {
            name: hashlib.sha256(
                (BACKEND_ROOT / "src/document_rag" / name).read_bytes()
            ).hexdigest()
            for name in [
                "providers/cloudflare.py",
                "providers/cloudflare_client.py",
                "services/retrieval.py",
            ]
        },
        "configuration": {
            "embedding_model": settings.cloudflare_embedding_model
            if engine == "cloudflare"
            else "tfidf",
            "generation_model": settings.cloudflare_model
            if engine == "cloudflare"
            else "extractive",
            "top_k": 3,
            "min_score": 0.18,
            "context_chars": settings.context_chars,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "timeout_seconds": settings.reply_timeout_seconds,
        },
        "indexing_duration_ms": indexing_duration_ms,
        "request_latency_median_ms": statistics.median(durations),
        "request_latency_p95_ms": durations[max(0, math.ceil(len(durations) * 0.95) - 1)],
        "answered_count": sum(not row["response"]["abstained"] for row in successful),
        "abstained_count": sum(row["response"]["abstained"] for row in successful),
        "answerable_count": sum(row["answerable"] for row in rows),
        "successful_count": len(successful),
        "split": split,
        "engine": engine,
        "mode": settings.default_generation,
        "retrieval_backend": settings.default_retrieval,
        "failed_count": len(rows) - len(successful),
        "question_count": len(rows),
        "document_recall_at_3": sum(row["document_recall_at_3"] for row in positives)
        / max(1, len(positives)),
        "document_mrr_at_3": sum(row["mrr_at_3"] for row in positives) / max(1, len(positives)),
        "mean_fact_term_coverage_proxy": sum(row["fact_term_coverage_proxy"] for row in positives)
        / max(1, len(positives)),
        "abstention_accuracy": sum(row["abstention_correct"] for row in successful) / len(rows),
        "citation_membership_rate": sum(row["citation_membership_valid"] for row in successful)
        / len(rows),
        "limitations": "Fixture tổng hợp nhỏ; coverage từ khóa và citation membership không chứng minh đúng ngữ nghĩa. Tập test cũ đã tồn tại trong repo, không phải holdout độc lập mới. Không dùng kết quả này để khẳng định production ready.",
        "results": rows,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--engine", choices=["baseline", "cloudflare"], default="baseline")
    parser.add_argument(
        "--only",
        nargs="+",
        help="Chạy riêng ID để kiểm lại; không thay kết quả toàn bộ tập.",
    )
    args = parser.parse_args()
    report = evaluate(args.split, args.engine, args.only)
    suffix = "-focused" if args.only else ""
    output = BACKEND_ROOT / "runtime" / f"evaluation-{args.engine}-{args.split}{suffix}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    archive = output.with_name(
        output.stem + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".json"
    )
    archive.write_text(output.read_text(), encoding="utf-8")
    print(
        "Đã đánh giá",
        report["question_count"],
        "câu;",
        report["retrieval_backend"],
        "+",
        report["mode"],
    )
    print("Recall tài liệu@3:", report["document_recall_at_3"])
    print("Đúng quyết định trả lời/từ chối:", report["abstention_accuracy"])
    print("Báo cáo:", output)
    print(report["limitations"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
