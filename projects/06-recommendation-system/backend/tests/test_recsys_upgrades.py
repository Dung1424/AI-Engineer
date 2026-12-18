"""Kiểm thử nâng cấp RecSys: RBAC, CSRF, Onboarding, Item-to-Item, Exposure CTR, Policy động, Catalog CRUD & Retrain hot-swap."""

import uuid

from conftest import authenticate
from fastapi.testclient import TestClient


def test_rbac_csrf_and_admin_boundaries(system):
    admin_client, app, _ = system
    # Chưa đăng nhập bị chặn 401.
    with TestClient(app, base_url="http://localhost") as anon:
        assert anon.get("/api/workspace").status_code == 401
        assert (
            anon.post(
                "/api/auth/login", json={"email": "x@y.vn", "password": "Password123!"}
            ).status_code
            == 403
        )

    # Tài khoản thứ 2 đăng ký mặc định là member -> bị chặn 403 ở tất cả route /api/admin/*.
    with TestClient(app, base_url="http://localhost") as member:
        user = authenticate(member, email="member@may.vn", name="Thành viên")
        assert user["role"] == "member"
        assert member.get("/api/admin/analytics").status_code == 403
        assert (
            member.post("/api/admin/retrain", json={"include_live_interactions": True}).status_code
            == 403
        )
        assert member.get("/api/admin/users").status_code == 403

    # Admin tạo thêm thành viên và xem danh sách thành viên thành công.
    created = admin_client.post(
        "/api/admin/users",
        json={
            "email": "analyst@may.vn",
            "name": "Chuyên viên",
            "password": "Password123!",
            "role": "member",
        },
    )
    assert created.status_code == 201
    assert len(admin_client.get("/api/admin/users").json()["items"]) == 3


def test_onboarding_similar_exposure_ctr_and_policy_update(system):
    client, _, _ = system
    # 1. Onboarding chọn chủ đề vision -> cá nhân hóa ngay phiên đầu!
    ob = client.post(
        "/api/feedback",
        json={
            "request_id": uuid.uuid4().hex,
            "revision": 0,
            "action": "onboarding",
            "categories": ["vision"],
        },
    )
    assert ob.status_code == 200
    rec = client.post("/api/recommendations", json={"revision": 1, "mode": "hybrid", "top_k": 4})
    assert rec.status_code == 200
    body = rec.json()
    assert body["fallback_reason"] == "onboarding_topics"
    top_item_id = body["results"][0]["item_id"]

    # 2. Item-to-Item "Tương tự bài này".
    sim = client.get(f"/api/items/{top_item_id}/similar?top_k=3")
    assert sim.status_code == 200
    assert len(sim.json()["items"]) >= 1
    assert all(row["item_id"] != top_item_id for row in sim.json()["items"])

    # 3. Click (view) và Like mục vừa được hiển thị -> Exposure Attribution ghi nhận CTR thật!
    assert (
        client.post(
            "/api/feedback",
            json={
                "request_id": uuid.uuid4().hex,
                "revision": 1,
                "action": "view",
                "item_id": top_item_id,
            },
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/feedback",
            json={
                "request_id": uuid.uuid4().hex,
                "revision": 2,
                "action": "like",
                "item_id": top_item_id,
                "value": True,
            },
        ).status_code
        == 200
    )
    analytics = client.get("/api/admin/analytics").json()
    assert analytics["impressions"] == 4
    assert analytics["clicks"] == 1
    assert analytics["likes"] == 1
    assert analytics["ctr"] == 0.25

    # 4. Admin cập nhật Policy động (đổi trọng số & diversity_lambda).
    pol = client.put(
        "/api/admin/policy",
        json={
            "content_weight": 0.70,
            "collaborative_weight": 0.20,
            "popular_weight": 0.10,
            "diversity_lambda": 0.65,
            "negative_penalty": 0.45,
            "cold_item_boost": 0.12,
            "recency_half_life_days": 10.0,
        },
    )
    assert pol.status_code == 200
    assert pol.json()["policy"]["diversity_lambda"] == 0.65
    assert pol.json()["policy"]["updated_by"] == "admin@may.vn"


def test_admin_catalog_crud_and_live_retrain_hot_swap(system):
    client, _, _ = system
    before = client.get("/api/workspace").json()["model"]
    assert before["total_items"] == 24

    # Admin thêm tài nguyên mới -> tự động retrain & hot-swap không cần restart server!
    added = client.post(
        "/api/admin/catalog",
        json={
            "id": "vision-segmentation-lab",
            "title": "Phân đoạn ảnh thực chiến với Mask R-CNN",
            "description": "Hướng dẫn chia vùng đối tượng trong thị giác máy tính và đo IoU.",
            "body": "Bài thực hành chi tiết về phân đoạn ảnh theo từng pixel, chuẩn hóa ảnh và đánh giá chỉ số mIoU trên tập kiểm thử.",
            "category": "vision",
            "category_label": "Thị giác máy tính",
            "tags": ["vision", "cnn", "segmentation", "image"],
            "minutes": 9,
            "level": "Nâng cao",
        },
    )
    assert added.status_code == 201, added.text
    assert added.json()["model"]["total_items"] == 25
    assert added.json()["model"]["cold_items"] == before["cold_items"] + 1

    # Thích 1 bài thị giác máy tính -> bài mới tinh (cold item) lập tức xuất hiện trong gợi ý Hybrid!
    client.post(
        "/api/feedback",
        json={
            "request_id": uuid.uuid4().hex,
            "revision": 0,
            "action": "like",
            "item_id": "vision-cnn",
            "value": True,
        },
    )
    rec = client.post(
        "/api/recommendations", json={"revision": 1, "mode": "hybrid", "top_k": 6}
    ).json()
    rec_ids = [r["item_id"] for r in rec["results"]]
    assert "vision-segmentation-lab" in rec_ids

    # Admin bấm Retrain gộp tương tác thực -> live_events_included tăng > 0!
    retrained = client.post("/api/admin/retrain", json={"include_live_interactions": True})
    assert retrained.status_code == 200
    assert retrained.json()["model"]["live_events_included"] >= 1

    # Admin xóa bài tùy chỉnh -> catalog trở về 24; xóa bài gốc bị chặn 400.
    assert client.delete("/api/admin/catalog/python-basics").status_code == 400
    assert client.delete("/api/admin/catalog/vision-segmentation-lab").status_code == 200
    assert client.get("/api/workspace").json()["model"]["total_items"] == 24
