"""Seed bộ dữ liệu lớn 1.000 tài nguyên (10 chủ đề) + ~16.000 tương tác cộng đồng xuyên danh mục để thử RecSys ở quy mô lớn.

Chạy:
  backend/.venv/bin/python scripts/seed_large_catalog.py
Khôi phục về 24 bài gốc:
  backend/.venv/bin/python scripts/seed_large_catalog.py --reset
"""

import argparse
import csv
import json
import random
from datetime import datetime, timezone

from recommendation.cli import build_model, initialize_database
from recommendation.config import Settings
from recommendation.database import create_database, write_transaction
from recommendation.providers.dataset import load_dataset
from recommendation.repositories.models import CustomCatalogItem
from sqlalchemy import delete

DOMAINS = [
    (
        "python",
        "Python & Backend",
        [
            ("FastAPI bất đồng bộ", ["fastapi", "async", "api"]),
            ("Pydantic v2 validation", ["pydantic", "schema", "validation"]),
            ("SQLAlchemy 2.0 session", ["sqlalchemy", "orm", "sqlite"]),
            ("Quản lý dependency bằng uv", ["python", "venv", "packaging"]),
            ("Tối ưu NumPy vector hóa", ["numpy", "vectorization", "performance"]),
            ("Background task và Worker", ["worker", "queue", "async"]),
            ("Middleware xác thực JWT và Cookie", ["auth", "cookie", "csrf"]),
            ("Cấu trúc Clean Architecture Python", ["architecture", "clean-code", "service"]),
            ("Ghi log có cấu trúc JSON", ["logging", "observability", "python"]),
            ("Xử lý file lớn theo luồng streaming", ["streaming", "memory", "io"]),
            ("Typing nâng cao trong Python", ["typing", "mypy", "maintainability"]),
            ("Caching với LRU và Redis", ["cache", "redis", "latency"]),
            ("Rate limiting bảo vệ API", ["rate-limit", "security", "api"]),
            ("Đóng gói CLI bằng argparse", ["cli", "tooling", "python"]),
        ],
    ),
    (
        "math",
        "Toán & Thống kê",
        [
            ("Tích vô hướng và Cosine Similarity", ["cosine", "vector", "linear-algebra"]),
            ("Chuẩn hóa L2 và không gian khoảng cách", ["l2-norm", "geometry", "embedding"]),
            ("Phân rã giá trị kỳ dị SVD", ["svd", "matrix", "factorization"]),
            ("Xác suất Bayes trong phân loại", ["bayes", "probability", "statistics"]),
            ("Hàm mất mát Cross-Entropy", ["loss", "entropy", "optimization"]),
            ("Gradient Descent và AdamW", ["gradient", "optimizer", "calculus"]),
            ("Kiểm định giả thuyết A/B Testing", ["ab-test", "p-value", "statistics"]),
            ("Hiệu chỉnh thang điểm Min-Max và Z-score", ["calibration", "scaling", "math"]),
            ("Công thức Reciprocal Rank Fusion", ["rrf", "ranking", "ir"]),
            ("Đo độ đa dạng bằng Cosine và ILD", ["diversity", "ild", "metric"]),
            ("Phân phối đuôi dài Long-Tail", ["long-tail", "power-law", "statistics"]),
            ("Chính quy hóa L1/L2 chống quá khớp", ["regularization", "ridge", "lasso"]),
            ("Ma trận thưa Sparse Matrix", ["sparse", "csr", "linear-algebra"]),
            ("Hàm suy giảm theo thời gian Time-Decay", ["time-decay", "half-life", "math"]),
        ],
    ),
    (
        "machine-learning",
        "Machine Learning",
        [
            ("TF-IDF và N-gram cho tiếng Việt", ["tfidf", "nlp", "features"]),
            ("XGBoost và LightGBM cho dữ liệu bảng", ["xgboost", "lightgbm", "tabular"]),
            ("Chống rò rỉ dữ liệu thời gian", ["temporal-split", "leakage", "evaluation"]),
            ("Feature Engineering từ hành vi click", ["features", "clickstream", "ml"]),
            ("Đánh giá Precision, Recall và F1", ["precision", "recall", "metrics"]),
            ("Phân cụm K-Means khách hàng", ["clustering", "kmeans", "segmentation"]),
            ("Xử lý mất cân bằng lớp", ["imbalanced", "smote", "threshold"]),
            ("Cross-Validation phân tầng", ["cross-validation", "sklearn", "ml"]),
            ("Học bán giám sát trên nhãn ít", ["semi-supervised", "labeling", "ml"]),
            ("Phát hiện bất thường Isolation Forest", ["anomaly", "fraud", "ml"]),
            ("Hiệu chỉnh xác suất Platt Scaling", ["calibration", "probability", "ml"]),
            ("Giảm chiều dữ liệu PCA và UMAP", ["pca", "umap", "visualization"]),
            ("Ensemble Stacking nhiều mô hình", ["ensemble", "stacking", "ml"]),
            ("Pipeline scikit-learn tái lập được", ["pipeline", "sklearn", "reproducibility"]),
        ],
    ),
    (
        "vision",
        "Thị giác máy tính",
        [
            ("Mạng CNN và trích xuất đặc trưng ảnh", ["cnn", "vision", "features"]),
            ("Phát hiện vật thể thời gian thực YOLO", ["yolo", "object-detection", "vision"]),
            ("OpenCLIP nối văn bản và hình ảnh", ["openclip", "multimodal", "embedding"]),
            ("Vân tay ảnh dHash chống trùng lặp", ["dhash", "perceptual-hash", "moderation"]),
            ("Quét và giải mã mã QR bằng OpenCV", ["opencv", "qr", "vision"]),
            ("Nhận diện chữ OCR trên hóa đơn", ["ocr", "paddleocr", "document"]),
            ("Phân đoạn ảnh ngữ nghĩa Mask R-CNN", ["segmentation", "iou", "vision"]),
            ("Kiểm soát chất lượng ảnh mờ và thiếu sáng", ["blur", "quality", "opencv"]),
            ("Vision Language Model Llama 4 Scout", ["vlm", "multimodal", "vision"]),
            ("Tiền xử lý EXIF và chống ảnh độc hại", ["pillow", "exif", "security"]),
            ("Tìm ảnh tương tự kiểu Google Lens", ["visual-search", "clip", "image"]),
            ("Tăng cường dữ liệu ảnh Augmentation", ["augmentation", "albumentations", "vision"]),
            ("Transfer Learning với ResNet và ViT", ["vit", "resnet", "transfer-learning"]),
            ("Đo tốc độ suy luận ONNX trên ảnh", ["onnx", "inference", "vision"]),
        ],
    ),
    (
        "llm",
        "LLM & RAG",
        [
            ("Kiến trúc RAG chuẩn có trích dẫn nguồn", ["rag", "citation", "llm"]),
            ("Chia đoạn văn bản Chunking thông minh", ["chunking", "tokenizer", "rag"]),
            ("Hybrid Search kết hợp BM25 và Vector", ["hybrid", "bm25", "rag"]),
            ("Reranker Cross-Encoder nâng Top-1", ["reranker", "cross-encoder", "rag"]),
            ("Structured Output ép JSON an toàn", ["json", "schema", "llm"]),
            ("Chống ảo giác Hallucination trong QA", ["grounding", "hallucination", "llm"]),
            ("Function Calling và Tool Use thực chiến", ["tools", "agents", "llm"]),
            ("Tối ưu chi phí token và prompt caching", ["tokens", "cost", "caching"]),
            ("Dịch truy vấn đa ngôn ngữ cho tìm kiếm", ["translation", "cross-lingual", "llm"]),
            ("Trích xuất hóa đơn và hợp đồng Hybrid", ["idp", "extraction", "llm"]),
            ("Chạy mô hình mở trên Cloudflare Workers AI", ["cloudflare", "inference", "llm"]),
            ("Đánh giá RAG bằng Faithfulness và Recall", ["rag-eval", "faithfulness", "metrics"]),
            ("Quản lý bộ nhớ hội thoại dài hạn", ["memory", "chat", "context"]),
            ("Routing câu hỏi giữa model nhỏ và lớn", ["routing", "latency", "llm"]),
        ],
    ),
    (
        "workflow",
        "Quy trình & Kiểm thử",
        [
            ("Viết unit test xác định với pytest", ["pytest", "testing", "quality"]),
            ("Mock provider AI để test không tốn phí", ["mock", "testing", "ci"]),
            ("Migration database an toàn với Alembic", ["alembic", "migration", "sqlite"]),
            ("Khóa lạc quan Optimistic Locking", ["revision", "concurrency", "transaction"]),
            ("Chống gửi trùng bằng Idempotency Key", ["idempotency", "retry", "api"]),
            ("Hàng đợi nền bất đồng bộ Transactional Outbox", ["outbox", "queue", "async"]),
            ("Kiểm thử giao diện Vue bằng Vitest", ["vitest", "vue", "frontend"]),
            ("Lint và format tự động bằng Ruff", ["ruff", "lint", "python"]),
            ("Tự động sao lưu SQLite trước nâng cấp", ["backup", "sqlite", "ops"]),
            ("Thiết kế bộ đánh giá Hold-out độc lập", ["holdout", "benchmark", "evaluation"]),
            ("Audit log truy vết quyết định kiểm duyệt", ["audit", "compliance", "logging"]),
            ("Quản lý phiên bản Artifact bằng SHA-256", ["artifact", "checksum", "versioning"]),
            ("Xử lý timeout và auto-respawn Worker", ["worker", "timeout", "resilience"]),
            ("Tài liệu hóa kiến trúc bằng sơ đồ Mermaid", ["mermaid", "docs", "architecture"]),
        ],
    ),
    (
        "mlops",
        "MLOps & Hạ tầng",
        [
            ("Warm Persistent Worker diệt độ trễ cold-start", ["worker", "latency", "serving"]),
            ("Hot-swap model không gián đoạn server", ["hot-swap", "deployment", "mlops"]),
            ("Chạy model lượng tử hóa INT8 trên CPU", ["quantization", "onnx", "cpu"]),
            ("Đóng gói dịch vụ AI nhẹ bằng Docker", ["docker", "container", "mlops"]),
            ("Giám sát độ trễ p95 và RAM peak", ["monitoring", "p95", "prometheus"]),
            (
                "Phân tách tuyến Offline Train và Online Serving",
                ["offline-online", "architecture", "mlops"],
            ),
            ("Quản lý Feature Store cho RecSys", ["feature-store", "redis", "mlops"]),
            ("Triển khai Canary và Shadow Deployment", ["canary", "shadow", "rollout"]),
            ("Tự động Retrain theo vòng lặp phản hồi", ["retrain", "feedback-loop", "mlops"]),
            ("Cân bằng tải GPU với Dynamic Batching", ["batching", "gpu", "triton"]),
            ("Tối ưu chi phí Cloud GPU và Serverless", ["cost", "gpu", "cloud"]),
            ("Phát hiện lệch dữ liệu Data Drift", ["drift", "monitoring", "mlops"]),
            ("Quản lý cấu hình Policy động không cần deploy", ["policy", "config", "ops"]),
            ("Khôi phục job bị treo sau khi restart", ["crash-recovery", "lease", "queue"]),
        ],
    ),
    (
        "data-eng",
        "Dữ liệu & SQL",
        [
            ("SQLite chế độ WAL cho ghi đồng thời", ["sqlite", "wal", "database"]),
            ("Chỉ mục B-Tree và Composite Index", ["sql", "index", "performance"]),
            ("Vector Database pgvector và HNSW", ["pgvector", "hnsw", "postgres"]),
            ("Thiết kế bảng sự kiện Clickstream", ["clickstream", "events", "schema"]),
            ("Làm sạch dữ liệu văn bản tiếng Việt", ["vietnamese", "cleaning", "pandas"]),
            ("Tối ưu truy vấn tổng hợp CTR bằng SQL", ["sql", "analytics", "ctr"]),
            ("Lưu trữ ảnh và tệp trên S3/R2", ["storage", "s3", "r2"]),
            ("Pipeline ETL định kỳ bằng Python", ["etl", "pandas", "pipeline"]),
            ("Chống trùng lặp dữ liệu bằng Content Hash", ["dedup", "sha256", "data"]),
            ("Phân vùng dữ liệu theo thời gian", ["partitioning", "time-series", "sql"]),
            ("Định dạng nén Parquet và NPZ cho ma trận", ["parquet", "npz", "storage"]),
            ("Kiểm tra chất lượng dữ liệu trước train", ["data-quality", "validation", "etl"]),
            ("Theo dõi dòng chảy dữ liệu Data Lineage", ["lineage", "governance", "data"]),
            ("Tổng hợp phiên người dùng Sessionization", ["session", "analytics", "sql"]),
        ],
    ),
    (
        "security",
        "Bảo mật AI",
        [
            ("Băm mật khẩu chuẩn Argon2id", ["argon2", "password", "auth"]),
            ("Chống tấn công CSRF bằng constant-time", ["csrf", "security", "web"]),
            ("Phân quyền RBAC đa vai trò theo kho", ["rbac", "authorization", "security"]),
            ("Chống XSS khi highlight từ khóa tìm kiếm", ["xss", "vue", "frontend"]),
            (
                "Phòng thủ Prompt Injection trong ứng dụng LLM",
                ["prompt-injection", "llm", "security"],
            ),
            ("Lớp bảo vệ Blur Guard cho ảnh kiểm duyệt", ["blur-guard", "moderation", "safety"]),
            ("Chống ảnh giả mạo và Decompression Bomb", ["image-security", "pillow", "validation"]),
            ("Kiểm soát Origin và Trusted Host", ["cors", "origin", "security"]),
            ("Bảo vệ API key và biến môi trường .env", ["secrets", "env", "security"]),
            ("Giới hạn dung lượng body chống cạn RAM", ["dos", "body-limit", "middleware"]),
            ("Ẩn danh dữ liệu người dùng trong log", ["privacy", "pii", "logging"]),
            ("Chặn spam QR và nội dung vi phạm tự động", ["qr", "spam", "moderation"]),
            ("Cơ chế xác thực Cookie HttpOnly SameSite", ["cookie", "session", "auth"]),
            ("Cô lập tiến trình chạy model không tin cậy", ["sandbox", "subprocess", "security"]),
        ],
    ),
    (
        "recsys",
        "Gợi ý & Tìm kiếm",
        [
            ("Hệ thống gợi ý 2 tầng Retrieve và Rerank", ["two-stage", "recsys", "ranking"]),
            ("Collaborative Filtering Item-to-Item", ["collaborative", "item-item", "recsys"]),
            (
                "Giải bài toán Cold-Start người mới bằng Onboarding",
                ["cold-start", "onboarding", "recsys"],
            ),
            ("Cứu bài mới khỏi Cold-Item Starvation", ["cold-item", "hybrid", "recsys"]),
            ("Học từ tín hiệu tiêu cực Negative Affinity", ["negative-feedback", "hide", "recsys"]),
            ("Chống bong bóng lọc bằng MMR Diversity", ["mmr", "diversity", "recsys"]),
            ("Đo Exposure Bias và Online CTR thực tế", ["exposure", "ctr", "recsys"]),
            ("Gợi ý tương tự bài này Item-to-Item Rail", ["similar-items", "ux", "recsys"]),
            ("Đánh giá Recall@K, MRR@K và nDCG@K", ["ndcg", "mrr", "evaluation"]),
            ("Lọc ngưỡng liên quan thông minh Adaptive Cutoff", ["threshold", "search", "ir"]),
            (
                "Cập nhật chỉ mục tăng dần Incremental Indexing",
                ["incremental", "indexing", "search"],
            ),
            ("Tìm kiếm đa phương thức Văn bản và Ảnh", ["multimodal", "search", "clip"]),
            (
                "Khử lệch vị trí Position Bias trong bảng xếp hạng",
                ["position-bias", "ranking", "recsys"],
            ),
            ("Thiết kế Two-Tower Neural Recommender", ["two-tower", "deep-learning", "recsys"]),
        ],
    ),
]

ANGLES = [
    (
        "Hướng dẫn thực chiến",
        "Cơ bản",
        7,
        "Đi từng bước từ bài toán gốc đến cài đặt chạy thật cùng ví dụ minh họa rõ ràng.",
    ),
    (
        "Tối ưu hiệu năng production",
        "Nâng cao",
        12,
        "Phân tích nút thắt cổ chai, cách đo độ trễ p95 và kỹ thuật giảm tài nguyên khi mở rộng.",
    ),
    (
        "7 lỗi hay gặp khi triển khai",
        "Trung cấp",
        8,
        "Tổng hợp những sai sót kinh điển trên môi trường thật và cách phòng tránh từ sớm.",
    ),
    (
        "So sánh phương án và đánh đổi",
        "Trung cấp",
        10,
        "Đặt lên bàn cân ưu nhược điểm về độ chính xác, chi phí và độ phức tạp vận hành.",
    ),
    (
        "Thiết kế kiến trúc chuẩn mở rộng",
        "Nâng cao",
        14,
        "Cách tách lớp, cô lập lỗi và chuẩn bị đường nâng cấp khi dữ liệu tăng gấp 100 lần.",
    ),
    (
        "Đo lường chất lượng và kiểm chứng",
        "Trung cấp",
        9,
        "Xây bộ tiêu chí định lượng, tránh tự tin giả và kiểm thử tự động trước khi phát hành.",
    ),
    (
        "Bài học từ case study thực tế",
        "Trung cấp",
        11,
        "Góc nhìn thực chiến khi vận hành hệ thống phục vụ nhiều người dùng đồng thời.",
    ),
]

# 6 nhóm người dùng (personas) có sở thích XUYÊN DANH MỤC rõ rệt để Collaborative Filtering phát huy mạnh!
PERSONAS = [
    ("cv_eng", ["vision", "mlops", "python"], [0.55, 0.28, 0.17]),
    ("llm_eng", ["llm", "recsys", "security"], [0.50, 0.30, 0.20]),
    ("backend_eng", ["python", "data-eng", "workflow"], [0.45, 0.30, 0.25]),
    ("ml_sci", ["machine-learning", "math", "recsys"], [0.45, 0.30, 0.25]),
    ("sec_ops", ["security", "mlops", "workflow"], [0.45, 0.30, 0.25]),
    ("data_recsys", ["recsys", "data-eng", "machine-learning"], [0.45, 0.30, 0.25]),
]


def generate_catalog_and_events(base_items: list, target_total: int = 1000):
    rng = random.Random(20261218)
    base_ids = {item["id"] for item in base_items}
    needed = max(0, target_total - len(base_items))

    generated = []
    idx = 0
    for angle_idx, (angle_name, level, base_min, angle_desc) in enumerate(ANGLES):
        for cat_id, cat_label, topics in DOMAINS:
            for topic_idx, (topic_title, tags) in enumerate(topics):
                if len(generated) >= needed:
                    break
                slug = f"{cat_id}-{topic_idx + 1:02d}-a{angle_idx + 1}"
                if slug in base_ids:
                    continue
                idx += 1
                title = f"{topic_title}: {angle_name}"
                desc = f"{angle_desc} Tập trung vào {topic_title.lower()} trong mảng {cat_label.lower()}."
                body = (
                    f"Bài viết chuyên sâu thuộc chuyên mục {cat_label}, phân tích chi tiết về {topic_title}.\n\n"
                    f"1. Bối cảnh áp dụng: {angle_desc}\n"
                    f"2. Điểm cốt lõi cần nắm: kết hợp tư duy hệ thống với {', '.join(tags)} để đảm bảo kết quả ổn định trên dữ liệu thực tế.\n"
                    f"3. Cách kiểm chứng: luôn đo chỉ số định lượng trước và sau khi thay đổi, tách biệt rõ dữ liệu huấn luyện với kiểm thử."
                )
                minutes = max(4, min(25, base_min + rng.randint(-2, 5)))
                all_tags = list(dict.fromkeys([cat_id, *tags]))
                generated.append(
                    {
                        "id": slug,
                        "title": title,
                        "description": desc,
                        "body": body,
                        "category": cat_id,
                        "category_label": cat_label,
                        "tags": all_tags,
                        "minutes": minutes,
                        "level": level,
                    }
                )
            if len(generated) >= needed:
                break
        if len(generated) >= needed:
            break

    # Chừa khoảng 80 bài mới hoàn toàn không có tương tác (Cold-Items) để test Cold-Item Adaptive.
    all_items = list(base_items) + generated
    by_cat = {}
    for item in all_items:
        by_cat.setdefault(item["category"], []).append(item["id"])

    cold_pool = set()
    for cat_id, item_ids in by_cat.items():
        # Giữ 8 bài cuối mỗi chuyên mục làm Cold-Item (chưa có tương tác cộng đồng).
        for cid in item_ids[-8:]:
            if cid not in base_ids:
                cold_pool.add(cid)

    warm_by_cat = {
        cat_id: [iid for iid in item_ids if iid not in cold_pool]
        for cat_id, item_ids in by_cat.items()
    }

    # Sinh 360 hồ sơ người dùng cộng đồng (~16.000 tương tác xuyên danh mục, phân phối popularity có đầu-đuôi).
    events = []
    for u_idx in range(360):
        persona_name, p_cats, p_weights = PERSONAS[u_idx % len(PERSONAS)]
        user_id = f"sim-{persona_name}-{u_idx:03d}"
        # Mỗi người có một vài "topic cluster" ổn định để tạo tín hiệu co-occurrence sắc nét!
        cluster_offset = (u_idx // len(PERSONAS)) % 5
        n_interactions = rng.randint(36, 54)
        chosen = set()
        for _ in range(n_interactions):
            cat = rng.choices(p_cats, weights=p_weights, k=1)[0]
            pool = warm_by_cat.get(cat, [])
            if not pool:
                continue
            # 65% chọn trong cụm sở thích hẹp cùng nhóm người dùng, 35% chọn rộng hơn trong chủ đề.
            if rng.random() < 0.65 and len(pool) >= 20:
                start = (cluster_offset * 14) % max(1, len(pool) - 18)
                item_id = rng.choice(pool[start : start + 18])
            else:
                item_id = rng.choice(pool)
            if item_id in chosen:
                continue
            chosen.add(item_id)
            ev_type = "like" if rng.random() < 0.42 else "view"
            events.append({"user_id": user_id, "item_id": item_id, "event_type": ev_type})

    return generated, events, len(cold_pool)


def main():
    parser = argparse.ArgumentParser(
        description="Seed 1.000 tài nguyên và tương tác cộng đồng lớn cho Mây Picks."
    )
    parser.add_argument("--total", type=int, default=1000)
    parser.add_argument(
        "--reset", action="store_true", help="Xóa dữ liệu seed lớn, quay về 24 bài gốc."
    )
    args = parser.parse_args()

    settings = Settings()
    initialize_database(settings)
    seed_csv = settings.model_path.parent / "seeded_community_events.csv"

    engine, session_factory = create_database(settings.database_path)
    try:
        if args.reset:
            with write_transaction(session_factory) as session:
                session.execute(
                    delete(CustomCatalogItem).where(CustomCatalogItem.created_by == "seed@may.vn")
                )
            if seed_csv.exists():
                seed_csv.unlink()
            npz = settings.model_path.with_suffix(".npz")
            if npz.exists():
                npz.unlink()
            model = build_model(settings)
            print(f"Đã khôi phục về catalog gốc: {len(model.ids)} bài.")
            return 0

        dataset = load_dataset(settings.data_directory)
        generated, events, cold_count = generate_catalog_and_events(
            dataset.items, target_total=args.total
        )
        now_iso = datetime.now(timezone.utc).isoformat()
        with write_transaction(session_factory) as session:
            # Xóa bản seed cũ trước khi nạp lại cho idempotent.
            session.execute(
                delete(CustomCatalogItem).where(CustomCatalogItem.created_by == "seed@may.vn")
            )
            for item in generated:
                session.add(
                    CustomCatalogItem(
                        id=item["id"],
                        title=item["title"],
                        description=item["description"],
                        body=item["body"],
                        category=item["category"],
                        category_label=item["category_label"],
                        tags_json=json.dumps(item["tags"], ensure_ascii=False),
                        minutes=item["minutes"],
                        level=item["level"],
                        created_by="seed@may.vn",
                        created_at=now_iso,
                    )
                )
    finally:
        engine.dispose()

    seed_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(seed_csv, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["user_id", "item_id", "event_type"])
        writer.writeheader()
        writer.writerows(events)

    model = build_model(settings)
    npz_size_kb = (
        round(settings.model_path.with_suffix(".npz").stat().st_size / 1024, 1)
        if settings.model_path.with_suffix(".npz").exists()
        else 0
    )
    print(
        f"Đã seed thành công: {len(model.ids)} tài nguyên ({len(generated)} bài mới, ~{int((model.counts == 0).sum())} Cold-items), "
        f"{model.training_users} hồ sơ cộng đồng, {model.training_events} tương tác! "
        f"Artifact nén .npz: {npz_size_kb} KiB."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
