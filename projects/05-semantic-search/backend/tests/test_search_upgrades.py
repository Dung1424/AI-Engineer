"""Kiểm thử nâng cấp Repo 05: Auth/RBAC, Incremental Auto-Index, Hybrid BM25+RRF, Tags, Visual Search, Dịch CLIP và Unified Search."""

import httpx
from conftest import FakeEncoder, authenticate, vector
from fastapi.testclient import TestClient

from semantic_search.cli import initialize_database
from semantic_search.config import Settings
from semantic_search.domain.ranking import rank_hybrid
from semantic_search.main import create_app
from semantic_search.providers.translator import QueryTranslator, offline_translate_vi_to_en


def test_rbac_admin_editor_viewer_and_csrf(tmp_path):
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "rbac.sqlite3",
        model_directory=tmp_path / "m",
        auto_index_on_write=True,
        translator_enabled=False,
    )
    initialize_database(settings)
    app = create_app(settings, encoder=FakeEncoder())
    with TestClient(app, base_url="http://localhost") as admin:
        authenticate(admin, email="admin@may.vn")
        assert (
            admin.post(
                "/api/admin/users",
                json={
                    "email": "editor@may.vn",
                    "name": "Editor",
                    "password": "Password123!",
                    "role": "editor",
                },
            ).status_code
            == 201
        )
        assert (
            admin.post(
                "/api/admin/users",
                json={
                    "email": "viewer@may.vn",
                    "name": "Viewer",
                    "password": "Password123!",
                    "role": "viewer",
                },
            ).status_code
            == 201
        )
        assert len(admin.get("/api/admin/users").json()["items"]) == 3

    # Editor thêm văn bản -> Incremental Auto-Indexing tự cập nhật vector ngay, tìm được luôn!
    with TestClient(app, base_url="http://localhost") as editor:
        authenticate(editor, email="editor@may.vn")
        created = editor.post(
            "/api/assets/text",
            json={
                "title": "Chính sách vận chuyển",
                "body": "Giao hàng nội thành 1-2 ngày làm việc.",
                "tags": ["chính sách", "giao hàng"],
            },
        )
        assert created.status_code == 201
        assert created.json()["auto_indexed"] is True
        # Không cần bấm /api/index/text, tìm kiếm chạy ngay 200!
        res = editor.post(
            "/api/search",
            json={"mode": "text", "strategy": "hybrid", "query": "giao hàng mấy ngày"},
        )
        assert res.status_code == 200
        assert res.json()["results"][0]["title"] == "Chính sách vận chuyển"
        assert editor.get("/api/admin/users").status_code == 403

    # Viewer tìm được, xem được, nhưng bị chặn thêm/xóa/tạo chỉ mục (403) và thiếu CSRF bị chặn 403.
    with TestClient(app, base_url="http://localhost") as viewer:
        authenticate(viewer, email="viewer@may.vn")
        assert (
            viewer.post(
                "/api/search",
                json={"mode": "text", "query": "giao hàng", "tags": ["giao hàng"]},
            ).status_code
            == 200
        )
        assert viewer.post("/api/assets/text", json={"title": "A", "body": "B"}).status_code == 403
        assert viewer.post("/api/seed", json={}).status_code == 403
        saved = viewer.headers.pop("X-CSRF-Token")
        assert (
            viewer.post("/api/search", json={"mode": "text", "query": "giao hàng"}).status_code
            == 403
        )
        viewer.headers["X-CSRF-Token"] = saved


def test_hybrid_bm25_rrf_rescues_exact_keyword_over_dense():
    entries = [
        {
            "asset_id": "a1",
            "title": "Đổi trả sản phẩm",
            "tags": ["đổi trả"],
            "kind": "text",
            "snippet": "Trả hàng trong vòng 7 ngày và hoàn tiền.",
            "vector": [0.95, 0.31, 0.0],
        },
        {
            "asset_id": "a2",
            "title": "Phí và thời gian giao hàng",
            "tags": ["giao hàng"],
            "kind": "text",
            "snippet": "Giao hàng nội thành 1 đến 2 ngày, ngoại tỉnh 3 đến 5 ngày.",
            "vector": [0.85, 0.52, 0.0],
        },
    ]
    # Vector truy vấn gần a1 hơn về dense, nhưng câu hỏi chứa đúng từ khóa giao hàng + ngày!
    q_vec = [1.0, 0.0, 0.0]
    hybrid = rank_hybrid(
        q_vec,
        "thời gian giao hàng mấy ngày",
        entries,
        top_k=2,
        min_score=-1.0,
        strategy="hybrid",
    )
    assert hybrid[0]["asset_id"] == "a2"
    assert "giao" in hybrid[0]["matched_terms"]

    # Lọc theo tag "đổi trả" chỉ trả về a1.
    tagged = rank_hybrid(
        q_vec,
        "giao hàng",
        entries,
        top_k=2,
        min_score=-1.0,
        strategy="hybrid",
        filter_tags=["đổi trả"],
    )
    assert [item["asset_id"] for item in tagged] == ["a1"]


def test_visual_search_by_image_unified_mode_and_vietnamese_translation(tmp_path, jpeg):
    def translate_handler(_request):
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "a pink flower in a garden"}}]},
        )

    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "visual.sqlite3",
        model_directory=tmp_path / "m",
        auto_index_on_write=True,
        translator_enabled=True,
        cloudflare_account_id="acc-test",
        cloudflare_api_token="tok-test",
    )
    initialize_database(settings)
    translator = QueryTranslator(settings, transport=httpx.MockTransport(translate_handler))

    class DistinctEncoder(FakeEncoder):
        def index(self, kind, assets):
            dim = 384 if kind == "text" else 512
            return [
                {
                    "asset_id": item["id"],
                    "snippet": item.get("body", ""),
                    "vector": vector(dim, idx % 5),
                }
                for idx, item in enumerate(assets)
            ]

    app = create_app(settings, encoder=DistinctEncoder(), translator=translator)
    with TestClient(app, base_url="http://localhost") as client:
        authenticate(client)
        assert (
            client.post(
                "/api/assets/text",
                json={
                    "title": "Chăm sóc hoa",
                    "body": "Tưới nước giữ ẩm cho hoa hồng.",
                    "tags": ["hoa"],
                },
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/images/upload",
                data={"title": "Hoa hồng trong vườn", "tags": "thiên nhiên, hoa"},
                files={"file": ("flower.jpg", jpeg, "image/jpeg")},
            ).status_code
            == 201
        )
        before_count = len(client.get("/api/workspace").json()["assets"])

        # Visual Search kéo thả ảnh trực tiếp -> trả kết quả 200 và KHÔNG thêm rác vào thư viện!
        vis = client.post(
            "/api/search/by-image",
            data={"top_k": "5"},
            files={"file": ("query.jpg", jpeg, "image/jpeg")},
        )
        assert vis.status_code == 200, vis.text
        assert vis.json()["mode"] == "visual"
        assert len(vis.json()["results"]) == 1
        assert len(client.get("/api/workspace").json()["assets"]) == before_count

        # Tìm ảnh bằng tiếng Việt -> tự dịch sang tiếng Anh cho CLIP!
        desc = client.post(
            "/api/search",
            json={"mode": "description", "query": "bông hoa màu hồng trong vườn"},
        )
        assert desc.status_code == 200
        assert desc.json()["translation"]["used"] is True
        assert desc.json()["translation"]["translated"] == "a pink flower in a garden"

        # Tìm hợp nhất All-in-One -> trả cả văn bản lẫn ảnh!
        unified = client.post(
            "/api/search",
            json={"mode": "all", "query": "hoa hồng", "top_k": 5},
        )
        assert unified.status_code == 200
        kinds = {item["kind"] for item in unified.json()["results"]}
        assert kinds == {"text", "image"}

    # Kiểm từ điển dịch offline fallback.
    assert "flower" in offline_translate_vi_to_en("bông hoa màu hồng")
    assert "astronaut" in offline_translate_vi_to_en("phi hành gia mặc màu cam")


def test_adaptive_relevance_cutoff_rejects_irrelevant_queries():
    entries = [
        {
            "asset_id": "a1",
            "title": "Đổi trả sản phẩm",
            "tags": ["chính sách"],
            "kind": "text",
            "snippet": "Trả hàng trong vòng 7 ngày kể từ khi nhận.",
            "vector": [1.0, 0.0, 0.0],
        },
    ]
    # Truy vấn không liên quan: cosine = 0.15, BM25 = 0 -> KHÔNG được cộng điểm RRF ảo và bị cắt sạch khi lọc tự động.
    irrelevant_vec = [0.15, 0.9886, 0.0]
    filtered = rank_hybrid(
        irrelevant_vec,
        "công thức nấu phở bò",
        entries,
        top_k=5,
        min_score=0.32,
        strategy="hybrid",
        min_bm25_override=1.2,
    )
    assert filtered == []

    # Khi người dùng chủ động tắt lọc (-1), vẫn trả ứng viên với điểm thực ~0.15 (không độn RRF ảo).
    raw = rank_hybrid(
        irrelevant_vec,
        "công thức nấu phở bò",
        entries,
        top_k=5,
        min_score=-1.0,
        strategy="hybrid",
    )
    assert len(raw) == 1
    assert raw[0]["score"] < 0.18
