"""Đo hồi quy trên cẩm nang tổng hợp dài trong DB tạm, không sửa kho người dùng."""

import argparse
import hashlib
import json
import logging
import math
import re
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from document_rag.cli import initialize_database
from document_rag.config import BACKEND_ROOT, Settings
from document_rag.providers.cloudflare import PROMPT_VERSION
from document_rag.services.chunking import section_path


def legacy_split(document_id, title, sha256, pages, size=800, overlap=120):
    chunks = []
    for page_number, text in enumerate(pages, 1):
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                boundary = text.rfind("\n", start + size // 2, end)
                if boundary > start + overlap:
                    end = boundary + 1
            piece = text[start:end]
            ordinal = len(chunks)
            suffix = hashlib.sha256(piece.encode()).hexdigest()[:12]
            if piece.strip():
                chunks.append(
                    {
                        "id": f"{document_id}:{ordinal:04d}:{suffix}",
                        "document_id": document_id,
                        "title": title,
                        "document_sha256": sha256,
                        "page": page_number,
                        "ordinal": ordinal,
                        "start": start,
                        "end": end,
                        "text": piece,
                        "section_path": section_path(text, start, end),
                    }
                )
            if end == len(text):
                break
            start = end - overlap
    return chunks


def contains(text, phrase):
    normalized = text.casefold().replace(" ", "")
    wanted = phrase.casefold().replace(" ", "")
    if re.fullmatch(r"\d+%", wanted):
        return re.search(r"(?<!\d)" + re.escape(wanted), normalized) is not None
    return wanted in normalized


def evaluate(layout="structured", only=None):
    logging.basicConfig(level=logging.ERROR, force=True)
    # Import sau logging để không phát log HTTP nội dung kiểm thử.
    import document_rag.services.library as library_module
    from document_rag.main import create_app

    fixture = BACKEND_ROOT / "data/benchmarks/coworking.md"
    cases = json.loads((fixture.parent / "coworking-cases.json").read_text())
    cases = [case for case in cases if not only or case["id"] in only]
    if not cases:
        raise ValueError("Không có ca phù hợp.")
    report = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "layout": layout,
        "prompt_version": PROMPT_VERSION,
        "fixture_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
        "code_sha256": {
            name: hashlib.sha256(
                (BACKEND_ROOT / "src/document_rag" / name).read_bytes()
            ).hexdigest()
            for name in [
                "services/chunking.py",
                "services/ranking.py",
                "services/retrieval.py",
                "providers/cloudflare.py",
            ]
        },
        "results": [],
        "limitations": "Bộ hồi quy tổng hợp đã biết, kiểm từ khóa chỉ là proxy; cần đọc câu trả lời và nguồn để đánh giá ngữ nghĩa. Không phải holdout độc lập.",
    }
    original_split = library_module.split_pages
    if layout == "legacy":
        library_module.split_pages = legacy_split
    try:
        with TemporaryDirectory() as directory:
            settings = Settings(database_path=Path(directory) / "long.sqlite3", log_level="ERROR")
            initialize_database(settings)
            app = create_app(settings)
            capture = {}
            original_complete = app.state.cloudflare.complete

            def capture_complete(*args, **kwargs):
                message = original_complete(*args, **kwargs)
                capture["content"] = message.get("content")
                return message

            app.state.cloudflare.complete = capture_complete
            with TestClient(app, base_url="http://localhost") as client:
                client.headers["Origin"] = "http://localhost:5175"
                client.headers["X-CSRF-Token"] = client.get("/api/v1/auth/me").json()["csrf_token"]
                auth = client.post(
                    "/api/v1/auth/register",
                    json={
                        "email": "long-eval@example.test",
                        "name": "Đánh giá dài",
                        "password": "LongEvalPass123",
                    },
                )
                auth.raise_for_status()
                client.headers["X-CSRF-Token"] = auth.json()["csrf_token"]
                upload = client.post(
                    "/api/v1/documents/upload",
                    files={"file": (fixture.name, fixture.read_bytes(), "text/markdown")},
                )
                upload.raise_for_status()
                report["chunk_count"] = upload.json()["document"]["chunk_count"]
                step = time.perf_counter()
                indexed = client.post("/api/v1/indexes", json={})
                indexed.raise_for_status()
                report["index_ms"] = round((time.perf_counter() - step) * 1000, 2)
                report["configuration"] = {
                    "embedding": settings.cloudflare_embedding_model,
                    "generation": settings.cloudflare_model,
                    "top_k": 3,
                    "min_score": 0.18,
                    "context_chars": settings.context_chars,
                }
                for case in cases:
                    capture.clear()
                    step = time.perf_counter()
                    response = client.post(
                        "/api/v1/questions",
                        json={
                            "question": case["question"],
                            "request_id": "benchmark-" + layout + "-" + case["id"],
                        },
                    )
                    row = {
                        "id": case["id"],
                        "question": case["question"],
                        "elapsed_ms": round((time.perf_counter() - step) * 1000, 2),
                    }
                    if response.status_code != 200:
                        row.update(
                            passed=False,
                            error=response.json().get("error"),
                            synthetic_debug_output=capture.get("content"),
                        )
                    else:
                        result = response.json()
                        passed = (
                            result["abstained"]
                            if not case["answerable"]
                            else (result["abstained"] and case.get("allow_abstain", False))
                            or (
                                not result["abstained"]
                                and all(
                                    any(contains(result["answer"], term) for term in group)
                                    for group in case["expected_any"]
                                )
                            )
                        )
                        if any(
                            contains(result["answer"], term)
                            for term in case.get("forbidden_patterns", [])
                        ):
                            passed = False
                        selected_text = "\n".join(
                            hit["quote"]
                            for hit in result["retrieved"]
                            if hit["chunk_id"] in result["context_ids"]
                        )
                        row.update(
                            passed=bool(passed),
                            gold_evidence_present=all(
                                phrase in selected_text for phrase in case["gold_phrases"]
                            ),
                            expected_any=case["expected_any"],
                            response=result,
                        )
                    report["results"].append(row)
                    progress = BACKEND_ROOT / "runtime" / f"evaluation-long-{layout}-progress.json"
                    progress.write_text(
                        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                    print(
                        case["id"]
                        + ": "
                        + ("pass" if row["passed"] else "CHECK")
                        + f" ({row['elapsed_ms'] / 1000:.2f}s)",
                        flush=True,
                    )
    finally:
        library_module.split_pages = original_split
    durations = sorted(row["elapsed_ms"] for row in report["results"])
    report.update(
        completed_at=datetime.now(timezone.utc).isoformat(),
        question_count=len(cases),
        passed_count=sum(row["passed"] for row in report["results"]),
        error_count=sum("error" in row for row in report["results"]),
        latency_median_ms=statistics.median(durations),
        latency_p95_ms=durations[math.ceil(0.95 * len(durations)) - 1],
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", choices=["legacy", "structured"], default="structured")
    parser.add_argument("--only", nargs="+")
    args = parser.parse_args()
    report = evaluate(args.layout, args.only)
    suffix = "-focused" if args.only else ""
    output = BACKEND_ROOT / "runtime" / f"evaluation-long-{args.layout}{suffix}.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    archive = output.with_name(
        output.stem + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".json"
    )
    archive.write_text(output.read_text(), encoding="utf-8")
    print(
        f"Kết quả proxy: {report['passed_count']}/{report['question_count']}; lỗi API: {report['error_count']}",
        flush=True,
    )
    print("Báo cáo:", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
