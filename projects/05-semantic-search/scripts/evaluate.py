"""Đánh giá chuẩn IR (Recall@1, Recall@3, MRR@5, nDCG@5): so sánh Dense-only vs Hybrid RRF, tìm ảnh tiếng Việt và tốc độ Warm Worker."""

import json
import math
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from semantic_search.cli import initialize_database
from semantic_search.config import Settings
from semantic_search.main import create_app

ROOT = Path(__file__).resolve().parents[1]

TEXT_CASES = [
    ("Mua rồi có trả lại được không?", "Đổi trả sản phẩm"),
    ("Tôi không nhớ mật khẩu đăng nhập", "Khôi phục tài khoản"),
    ("Bao lâu thì nhận được hàng?", "Phí và thời gian giao hàng"),
    ("Đơn từ 500.000 đồng có được miễn phí ship không?", "Phí và thời gian giao hàng"),
    ("Máy bị hỏng thì được sửa miễn phí bao lâu?", "Bảo hành thiết bị"),
    ("Cách tách thư viện giữa các dự án lập trình", "Chọn môi trường Python"),
    ("python3 -m venv .venv", "Chọn môi trường Python"),
    ("Làm thế nào để cây trồng trong chậu không bị úng?", "Chăm sóc hoa trong chậu"),
]

IMAGE_CASES = [
    ("a pink flower in a garden", "Hoa giữa khu vườn"),
    ("a traditional Chinese building with red columns", "Sân và kiến trúc truyền thống"),
    ("a portrait of a female astronaut in an orange spacesuit", "Chân dung phi hành gia"),
    ("bông hoa màu hồng trong vườn", "Hoa giữa khu vườn"),
    ("phi hành gia mặc đồ màu cam", "Chân dung phi hành gia"),
]

NEGATIVE_CASES = [
    ("text", "asdfghjkl zxcvbnm"),
    ("text", "công thức nấu phở bò Hà Nội"),
    ("text", "giá vàng SJC hôm nay bao nhiêu"),
    ("description", "a black cat sleeping on a sofa"),
    ("description", "a red sports car on a highway"),
]


def require(response):
    if not response.is_success:
        raise RuntimeError(f"API {response.status_code}: {response.text}")
    return response.json()


def authenticate(client):
    me = require(client.get("/api/auth/me"))
    client.headers["X-CSRF-Token"] = me["csrf_token"]
    reg = require(
        client.post(
            "/api/auth/register",
            json={
                "email": "eval@may.vn",
                "name": "Evaluator",
                "password": "EvalPassword123!",
            },
        )
    )
    client.headers["X-CSRF-Token"] = reg["csrf_token"]


def ir_metrics(rows):
    total = max(1, len(rows))
    r1 = sum(1 for r in rows if r["rank"] == 1) / total
    r3 = sum(1 for r in rows if r["rank"] is not None and r["rank"] <= 3) / total
    mrr = sum((1.0 / r["rank"]) if r["rank"] is not None else 0.0 for r in rows) / total
    ndcg = (
        sum((1.0 / math.log2(r["rank"] + 1)) if r["rank"] is not None else 0.0 for r in rows)
        / total
    )
    avg_ms = round(sum(r["duration_ms"] for r in rows) / total, 1)
    return {
        "total": len(rows),
        "recall_at_1": round(r1, 4),
        "recall_at_3": round(r3, 4),
        "mrr_at_5": round(mrr, 4),
        "ndcg_at_5": round(ndcg, 4),
        "avg_latency_ms": avg_ms,
    }


def eval_rank(results, expected_title):
    for idx, item in enumerate(results, start=1):
        if item["title"] == expected_title:
            return idx
    return None


def main():
    with tempfile.TemporaryDirectory(prefix="search-evaluation-") as directory:
        settings = Settings(
            _env_file=None,
            database_path=Path(directory) / "evaluation.sqlite3",
            persistent_worker_enabled=True,
            auto_index_on_write=True,
            translator_enabled=True,
        )
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            authenticate(client)
            seed_res = require(client.post("/api/seed", json={}))
            workspace = require(client.get("/api/workspace"))

            dense_rows = []
            hybrid_rows = []
            for query, expected in TEXT_CASES:
                d_res = require(
                    client.post(
                        "/api/search",
                        json={"mode": "text", "strategy": "dense", "query": query, "top_k": 5},
                    )
                )
                h_res = require(
                    client.post(
                        "/api/search",
                        json={"mode": "text", "strategy": "hybrid", "query": query, "top_k": 5},
                    )
                )
                dense_rows.append(
                    {
                        "query": query,
                        "expected": expected,
                        "top1": d_res["results"][0]["title"] if d_res["results"] else "—",
                        "rank": eval_rank(d_res["results"], expected),
                        "duration_ms": d_res["duration_ms"],
                    }
                )
                hybrid_rows.append(
                    {
                        "query": query,
                        "expected": expected,
                        "top1": h_res["results"][0]["title"] if h_res["results"] else "—",
                        "rank": eval_rank(h_res["results"], expected),
                        "duration_ms": h_res["duration_ms"],
                    }
                )

            image_rows = []
            for query, expected in IMAGE_CASES:
                res = require(
                    client.post(
                        "/api/search",
                        json={
                            "mode": "description",
                            "strategy": "hybrid",
                            "query": query,
                            "top_k": 5,
                        },
                    )
                )
                image_rows.append(
                    {
                        "query": query,
                        "expected": expected,
                        "top1": res["results"][0]["title"] if res["results"] else "—",
                        "rank": eval_rank(res["results"], expected),
                        "translation": res.get("translation"),
                        "duration_ms": res["duration_ms"],
                    }
                )

            # Kiểm Visual Search trực tiếp bằng upload ảnh hoa (không lưu vào thư viện).
            flower_bytes = (ROOT / "backend/data/samples/flower.jpg").read_bytes()
            vis = require(
                client.post(
                    "/api/search/by-image",
                    data={"top_k": "5"},
                    files={"file": ("query.jpg", flower_bytes, "image/jpeg")},
                )
            )
            image_rows.append(
                {
                    "query": "[visual upload: flower.jpg]",
                    "expected": "Hoa giữa khu vườn",
                    "top1": vis["results"][0]["title"] if vis["results"] else "—",
                    "rank": eval_rank(vis["results"], "Hoa giữa khu vườn"),
                    "duration_ms": vis["duration_ms"],
                }
            )

            # Kiểm từ chối truy vấn không liên quan (Adaptive Relevance Cutoff mặc định).
            negative_rows = []
            for neg_mode, neg_query in NEGATIVE_CASES:
                neg_res = require(
                    client.post(
                        "/api/search",
                        json={
                            "mode": neg_mode,
                            "strategy": "hybrid",
                            "query": neg_query,
                            "top_k": 5,
                        },
                    )
                )
                negative_rows.append(
                    {
                        "mode": neg_mode,
                        "query": neg_query,
                        "returned": len(neg_res["results"]),
                        "rejected": len(neg_res["results"]) == 0,
                        "applied_min_score": neg_res.get("applied_min_score"),
                    }
                )

            dense_metrics = ir_metrics(dense_rows)
            hybrid_metrics = ir_metrics(hybrid_rows)
            image_metrics = ir_metrics(image_rows)
            neg_pass = sum(1 for r in negative_rows if r["rejected"])
            neg_rate = round(neg_pass / max(1, len(negative_rows)), 4)

            report = {
                "scope": "IR benchmark (Dense vs Hybrid RRF, Vietnamese CLIP image search, Visual Upload, Negative Rejection, Warm Worker)",
                "models": workspace["models"],
                "auto_indexed": seed_res.get("auto_indexed"),
                "text_dense": {"metrics": dense_metrics, "cases": dense_rows},
                "text_hybrid_rrf": {"metrics": hybrid_metrics, "cases": hybrid_rows},
                "image_multimodal": {"metrics": image_metrics, "cases": image_rows},
                "irrelevant_rejection": {
                    "rejected_rate": neg_rate,
                    "passed": neg_pass,
                    "total": len(negative_rows),
                    "cases": negative_rows,
                },
            }

    target = ROOT / "backend/runtime/evaluation_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2))

    print("=== SO SÁNH VĂN BẢN: DENSE-ONLY vs HYBRID BM25+RRF ===")
    print(
        f"  Dense-only : Recall@1={dense_metrics['recall_at_1']:.2f} | Recall@3={dense_metrics['recall_at_3']:.2f} | MRR@5={dense_metrics['mrr_at_5']:.3f} | nDCG@5={dense_metrics['ndcg_at_5']:.3f} | avg={dense_metrics['avg_latency_ms']} ms"
    )
    print(
        f"  Hybrid RRF : Recall@1={hybrid_metrics['recall_at_1']:.2f} | Recall@3={hybrid_metrics['recall_at_3']:.2f} | MRR@5={hybrid_metrics['mrr_at_5']:.3f} | nDCG@5={hybrid_metrics['ndcg_at_5']:.3f} | avg={hybrid_metrics['avg_latency_ms']} ms"
    )
    for row in hybrid_rows:
        status = "PASS" if row["rank"] == 1 else f"TOP-{row['rank']}"
        print(f"    [{status}] {row['query']} → {row['top1']} ({row['duration_ms']} ms)")
    print("=== TÌM ẢNH ĐA PHƯƠNG THỨC (ANH + VIỆT + VISUAL UPLOAD) ===")
    print(
        f"  Image      : Recall@1={image_metrics['recall_at_1']:.2f} | MRR@5={image_metrics['mrr_at_5']:.3f} | nDCG@5={image_metrics['ndcg_at_5']:.3f} | avg={image_metrics['avg_latency_ms']} ms"
    )
    for row in image_rows:
        print(
            f"    [{'PASS' if row['rank'] == 1 else 'MISS'}] {row['query']} → {row['top1']} ({row['duration_ms']} ms)"
        )
    print("=== TỪ CHỐI TRUY VẤN KHÔNG LIÊN QUAN (ADAPTIVE CUTOFF) ===")
    print(f"  Rejected   : {neg_pass}/{len(negative_rows)} ({neg_rate * 100:.0f}%)")
    for row in negative_rows:
        print(
            f"    [{'PASS' if row['rejected'] else 'LEAK'}] ({row['mode']}) {row['query']} → {row['returned']} kết quả (ngưỡng ≥ {row['applied_min_score']})"
        )

    all_pass = (
        hybrid_metrics["recall_at_3"] == 1.0
        and hybrid_metrics["recall_at_1"] >= dense_metrics["recall_at_1"]
        and image_metrics["recall_at_1"] == 1.0
        and neg_rate == 1.0
        and hybrid_metrics["avg_latency_ms"] < 200.0
    )
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
