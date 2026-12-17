"""Kiểm thử nâng cấp M1–M3: Auth/RBAC, dHash blocklist, OOD, Policy động, Vision Hybrid và CSV."""

import io
import json

import httpx
from conftest import FakeAnalyzer, authenticate, review_payload, sample
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from image_review.config import Settings
from image_review.domain.policy import evaluate
from image_review.domain.schemas import Quality, Safety
from image_review.main import create_app
from image_review.providers.phash import compute_dhash, hamming_distance
from image_review.providers.vision_client import CloudflareVisionClient


def _patterned_image_bytes(size=(360, 260), quality=92, fmt="JPEG"):
    img = Image.new("RGB", size, (240, 245, 250))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, size[0] // 2, size[1] - 20], fill=(35, 90, 175))
    draw.ellipse([size[0] // 3, 30, size[0] - 25, size[1] - 30], fill=(220, 80, 60))
    draw.line([0, 0, size[0], size[1]], fill=(15, 20, 30), width=6)
    buf = io.BytesIO()
    if fmt == "JPEG":
        img.save(buf, format="JPEG", quality=quality)
    else:
        img.save(buf, format=fmt)
    return buf.getvalue()


def test_rbac_uploader_moderator_admin_and_csrf(app, client):
    # Admin tạo thêm uploader và moderator trong cùng kho.
    res_up = client.post(
        "/api/v1/admin/users",
        json={
            "email": "up@may.vn",
            "name": "Uploader",
            "password": "Password123!",
            "role": "uploader",
        },
    )
    assert res_up.status_code == 201
    res_mod = client.post(
        "/api/v1/admin/users",
        json={
            "email": "mod@may.vn",
            "name": "Moderator",
            "password": "Password123!",
            "role": "moderator",
        },
    )
    assert res_mod.status_code == 201
    assert len(client.get("/api/v1/admin/users").json()["items"]) == 3

    # Uploader tải ảnh được, nhưng bị chặn duyệt, phân tích lại, chỉnh policy và xuất hàng loạt.
    with TestClient(app, base_url="http://localhost") as uploader:
        authenticate(uploader, email="up@may.vn", password="Password123!")
        img = sample(uploader, "flower")
        path = "/api/v1/images/" + img["id"]
        assert uploader.put(path + "/review", json=review_payload(img)).status_code == 403
        assert uploader.post(path + "/reanalyze", json={"revision": 1}).status_code == 403
        assert uploader.put("/api/v1/policy", json={"blur_threshold": 60}).status_code == 403
        assert uploader.get("/api/v1/images/export/batch?format=csv").status_code == 403
        # Thiếu CSRF token bị chặn 403.
        saved_csrf = uploader.headers.pop("X-CSRF-Token")
        assert uploader.post("/api/v1/samples/dark", json={}).status_code == 403
        uploader.headers["X-CSRF-Token"] = saved_csrf

    # Moderator duyệt được và ghi actor_email/actor_role, nhưng không chỉnh được policy hay admin/users.
    with TestClient(app, base_url="http://localhost") as moderator:
        authenticate(moderator, email="mod@may.vn", password="Password123!")
        reviewed = moderator.put(
            "/api/v1/images/" + img["id"] + "/review", json=review_payload(img)
        )
        assert reviewed.status_code == 200
        body = reviewed.json()
        assert body["reviewed_by"] == "mod@may.vn"
        assert body["history"][0]["actor_email"] == "mod@may.vn"
        assert body["history"][0]["actor_role"] == "moderator"
        assert moderator.put("/api/v1/policy", json={"blur_threshold": 60}).status_code == 403
        assert moderator.get("/api/v1/admin/users").status_code == 403

    # Uploader không được xóa ảnh đã được duyệt.
    with TestClient(app, base_url="http://localhost") as uploader:
        authenticate(uploader, email="up@may.vn", password="Password123!")
        assert (
            uploader.delete(f"/api/v1/images/{img['id']}?revision={body['revision']}").status_code
            == 403
        )


def test_perceptual_dhash_detects_resized_blocklist_match(client):
    raw_a = _patterned_image_bytes(size=(400, 300), quality=95)
    raw_b = _patterned_image_bytes(size=(280, 210), quality=70)
    assert raw_a != raw_b
    h_a = compute_dhash(Image.open(io.BytesIO(raw_a)))
    h_b = compute_dhash(Image.open(io.BytesIO(raw_b)))
    assert hamming_distance(h_a, h_b) <= 6

    up_a = client.post(
        "/api/v1/images/upload", files={"file": ("spam-v1.jpg", raw_a, "image/jpeg")}
    )
    assert up_a.status_code == 201
    img_a = up_a.json()
    # Moderator từ chối ảnh A -> đưa vào blocklist ngầm theo dHash.
    rej = client.put(
        f"/api/v1/images/{img_a['id']}/review",
        json=review_payload(
            img_a, decision="rejected", reason="Ảnh spam quảng cáo vi phạm chính sách."
        ),
    )
    assert rej.status_code == 200

    # Tải ảnh B (resize & nén lại, khác SHA-256) -> phải bị bắt blocklist_match + critical + Blur Guard!
    up_b = client.post(
        "/api/v1/images/upload", files={"file": ("spam-v2.jpg", raw_b, "image/jpeg")}
    )
    assert up_b.status_code == 201
    img_b = up_b.json()
    codes = {sig["code"] for sig in img_b["analysis"]["signals"]}
    assert "blocklist_match" in codes
    assert img_b["priority"] == "critical"
    assert img_b["risk_score"] >= 85
    assert img_b["sensitive_blur"] is True
    assert img_b["analysis"]["perceptual_matches"][0]["is_blocklist"] is True


def test_dynamic_policy_and_reanalyze_and_batch_csv(client):
    img = sample(client, "flower")
    assert img["analysis"]["policy"]["blur_threshold"] == 45.0

    # Admin tăng ngưỡng blur lên 500 -> ảnh mẫu có sharpness 200 sẽ bị gắn cờ low_detail khi phân tích lại!
    updated = client.put(
        "/api/v1/policy",
        json={
            "min_short_side": 224,
            "dark_brightness": 40,
            "bright_brightness": 225,
            "blur_threshold": 500,
            "nsfw_review_threshold": 0.6,
            "phash_max_distance": 8,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["blur_threshold"] == 500.0

    reanalyzed = client.post(
        f"/api/v1/images/{img['id']}/reanalyze", json={"revision": img["revision"]}
    )
    assert reanalyzed.status_code == 200
    body = reanalyzed.json()
    assert "low_detail" in {sig["code"] for sig in body["analysis"]["signals"]}
    assert body["analysis"]["policy"]["blur_threshold"] == 500.0

    # Xuất CSV đơn lẻ và hàng loạt (có UTF-8 BOM mở chuẩn Excel).
    single_csv = client.get(f"/api/v1/images/{img['id']}/export?format=csv")
    assert single_csv.status_code == 200
    assert single_csv.content.startswith(b"\xef\xbb\xbf")
    assert "flower.jpg" in single_csv.content.decode("utf-8-sig")

    batch_csv = client.get("/api/v1/images/export/batch?format=csv&status=all")
    assert batch_csv.status_code == 200
    assert batch_csv.content.startswith(b"\xef\xbb\xbf")
    assert "perceptual_hash" in batch_csv.content.decode("utf-8-sig")


def test_vision_hybrid_ready_and_quota_4006_fallback(tmp_path):
    cfg = Settings(
        _env_file=None,
        database_path=tmp_path / "v.sqlite3",
        safety_directory=tmp_path / "s",
        vision_enabled=True,
        async_worker_enabled=False,
        cloudflare_account_id="acc-test",
        cloudflare_api_token="tok-test",
    )

    def ok_handler(_request):
        body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "summary_vi": "Ảnh chứa mã QR quảng cáo nghi ngờ.",
                                "business_category": "Khác",
                                "safety_risk": "high",
                                "flags": ["spam_qr"],
                                "reasoning_vi": "Có mã QR kêu gọi chuyển khoản.",
                            },
                            ensure_ascii=False,
                        )
                    }
                }
            ]
        }
        return httpx.Response(200, json=body)

    vision_ok = CloudflareVisionClient(cfg, transport=httpx.MockTransport(ok_handler))
    from image_review.cli import initialize_database

    initialize_database(cfg)
    app = create_app(cfg, analyzer=FakeAnalyzer(), vision_client=vision_ok)
    with TestClient(app, base_url="http://localhost") as c:
        authenticate(c)
        img = sample(c, "flower")
        assert img["analysis"]["vision"]["status"] == "ready"
        assert img["business_group"] == "Khác"
        assert "vision_flag" in {sig["code"] for sig in img["analysis"]["signals"]}
        assert img["sensitive_blur"] is True
        assert img["priority"] == "critical"

    # Trường hợp 429 hết quota 4006 -> tự fallback an toàn, upload vẫn thành công 201!
    def quota_handler(_request):
        return httpx.Response(
            429, text='{"errors":[{"code":4006,"message":"daily free allocation"}]}'
        )

    vision_quota = CloudflareVisionClient(cfg, transport=httpx.MockTransport(quota_handler))
    out = vision_quota.assess(_patterned_image_bytes())
    assert out.status == "fallback"
    assert out.error_code == "provider_quota_exhausted"
    vision_quota.close()


def test_async_job_queue_202_and_crash_recovery(tmp_path):
    import time
    from datetime import datetime, timedelta, timezone

    from image_review.cli import initialize_database
    from image_review.repositories.models import AnalysisJob

    cfg = Settings(
        _env_file=None,
        database_path=tmp_path / "async.sqlite3",
        safety_directory=tmp_path / "s",
        vision_enabled=False,
        async_worker_enabled=True,
    )
    initialize_database(cfg)
    app = create_app(cfg, analyzer=FakeAnalyzer())
    with TestClient(app, base_url="http://localhost") as c:
        authenticate(c)
        raw = _patterned_image_bytes(size=(400, 300), quality=92)
        resp = c.post(
            "/api/v1/images/upload", files={"file": ("async-test.jpg", raw, "image/jpeg")}
        )
        assert resp.status_code == 202
        queued_body = resp.json()
        assert queued_body["processing_state"] in {"queued", "running", "done"}

        # Chờ worker nền hoàn tất tối đa 5 giây.
        detail = None
        for _ in range(50):
            detail = c.get(f"/api/v1/images/{queued_body['id']}").json()
            if detail["processing_state"] == "done":
                break
            time.sleep(0.1)
        assert detail is not None
        assert detail["processing_state"] == "done"
        stages = [step["stage"] for step in detail["analysis"]["pipeline_trace"]]
        assert stages == ["stage0_blocklist", "stage1_triage", "stage2_vision", "stage3_policy"]

        # Mô phỏng server crash khi một job đang running quá hạn lease -> recover_stale_jobs phải xếp hàng lại.
        expired_iso = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        with app.state.repository.session_factory() as session:
            session.add(
                AnalysisJob(
                    id="stale-job-001",
                    image_id=detail["id"],
                    owner_id=c.get("/api/v1/auth/me").json()["user"]["workspace_id"],
                    job_type="reanalyze",
                    status="running",
                    stage="stage2_vision",
                    expected_revision=detail["revision"],
                    force_vision=0,
                    attempts=1,
                    max_attempts=2,
                    lease_until=expired_iso,
                    last_error="",
                    created_at=expired_iso,
                    updated_at=expired_iso,
                )
            )
            session.commit()
        recovered = app.state.repository.recover_stale_jobs()
        assert recovered == 1


def test_safety_aware_gating_blocklist_fast_fail_and_manual_escalate(tmp_path):
    from image_review.cli import initialize_database

    calls = []

    def counting_handler(_request):
        calls.append(1)
        body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "summary_vi": "Ảnh minh họa hình học an toàn.",
                                "business_category": "Khác",
                                "safety_risk": "low",
                                "flags": [],
                                "reasoning_vi": "Không thấy dấu hiệu rủi ro.",
                            },
                            ensure_ascii=False,
                        )
                    }
                }
            ]
        }
        return httpx.Response(200, json=body)

    cfg = Settings(
        _env_file=None,
        database_path=tmp_path / "gate.sqlite3",
        safety_directory=tmp_path / "s",
        vision_enabled=True,
        async_worker_enabled=False,
        cloudflare_account_id="acc-test",
        cloudflare_api_token="tok-test",
    )
    initialize_database(cfg)
    vision = CloudflareVisionClient(cfg, transport=httpx.MockTransport(counting_handler))
    app = create_app(cfg, analyzer=FakeAnalyzer(), vision_client=vision)

    with TestClient(app, base_url="http://localhost") as c:
        authenticate(c)
        # Đặt strict_cost_gated: không có cờ QR/trùng lặp -> VLM bị bỏ qua để tiết kiệm quota!
        pol = c.put(
            "/api/v1/policy",
            json={"vision_mode": "strict_cost_gated", "auto_approve_low_risk": False},
        )
        assert pol.status_code == 200
        img1 = sample(c, "flower")
        assert img1["analysis"]["vision"]["status"] == "skipped"
        assert img1["analysis"]["vision"]["skip_reason"] == "cost_gated_no_local_alert"
        assert "content_not_assessed" in {s["code"] for s in img1["analysis"]["signals"]}
        assert len(calls) == 0

        # Kiểm duyệt viên bấm leo thang thủ công (Manual Escalate) -> VLM chạy và ghi lịch sử!
        esc = c.post(
            f"/api/v1/images/{img1['id']}/escalate-vision",
            json={"revision": img1["revision"]},
        )
        assert esc.status_code == 200
        esc_body = esc.json()
        assert esc_body["analysis"]["vision"]["status"] == "ready"
        assert esc_body["history"][0]["action"] == "vision_escalated"
        assert len(calls) == 1

        # Đổi về safety_gated (mặc định chuẩn): từ chối 1 ảnh rồi tải bản nén lại -> Tầng 0 chặn sớm, KHÔNG tốn VLM!
        assert c.put("/api/v1/policy", json={"vision_mode": "safety_gated"}).status_code == 200
        raw_a = _patterned_image_bytes(size=(400, 300), quality=95)
        raw_b = _patterned_image_bytes(size=(280, 210), quality=70)
        up_a = c.post("/api/v1/images/upload", files={"file": ("bad-1.jpg", raw_a, "image/jpeg")})
        assert up_a.status_code == 201
        assert len(calls) == 2  # safety_gated gọi VLM vì local NSFW đang tắt.
        img_a = up_a.json()
        assert (
            c.put(
                f"/api/v1/images/{img_a['id']}/review",
                json=review_payload(img_a, decision="rejected", reason="Ảnh vi phạm bị chặn."),
            ).status_code
            == 200
        )

        up_b = c.post("/api/v1/images/upload", files={"file": ("bad-2.jpg", raw_b, "image/jpeg")})
        assert up_b.status_code == 201
        img_b = up_b.json()
        assert img_b["analysis"]["vision"]["status"] == "skipped"
        assert img_b["analysis"]["vision"]["skip_reason"] == "blocklist_fast_fail"
        assert img_b["routing_lane"] == "red"
        assert img_b["sensitive_blur"] is True
        assert len(calls) == 2  # Không tăng lượt gọi VLM!


def test_three_lane_auto_approve_and_moderator_override(tmp_path):
    from image_review.cli import initialize_database

    def clean_handler(_request):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "summary_vi": "Một bông hoa cúc sạch và rõ nét.",
                                    "business_category": "Thiên nhiên & Thực vật",
                                    "safety_risk": "low",
                                    "flags": [],
                                    "reasoning_vi": "Ảnh an toàn rõ ràng.",
                                },
                                ensure_ascii=False,
                            )
                        }
                    }
                ]
            },
        )

    cfg = Settings(
        _env_file=None,
        database_path=tmp_path / "green.sqlite3",
        safety_directory=tmp_path / "s",
        vision_enabled=True,
        async_worker_enabled=False,
        cloudflare_account_id="acc-test",
        cloudflare_api_token="tok-test",
    )
    initialize_database(cfg)
    vision = CloudflareVisionClient(cfg, transport=httpx.MockTransport(clean_handler))
    app = create_app(cfg, analyzer=FakeAnalyzer(), vision_client=vision)

    with TestClient(app, base_url="http://localhost") as c:
        authenticate(c)
        assert (
            c.put(
                "/api/v1/policy",
                json={"vision_mode": "safety_gated", "auto_approve_low_risk": True},
            ).status_code
            == 200
        )
        img = sample(c, "flower")
        assert img["routing_lane"] == "green"
        assert img["status"] == "approved"
        assert img["reviewed_by"] == "system-policy@may.vn"
        assert img["history"][0]["action"] == "auto_approved"
        assert img["history"][0]["actor_role"] == "system_policy"

        # Kiểm duyệt viên vẫn có toàn quyền ghi đè (override) quyết định tự động!
        overridden = c.put(
            f"/api/v1/images/{img['id']}/review",
            json=review_payload(
                img, decision="rejected", reason="Kiểm duyệt viên ghi đè sau khi kiểm tra lại."
            ),
        )
        assert overridden.status_code == 200
        assert overridden.json()["status"] == "rejected"


def test_qr_detector_and_policy_gating():
    import cv2
    import numpy as np

    from image_review.domain.policy import decide_vision_gating
    from image_review.domain.schemas import Policy
    from image_review.providers.qr import detect_qr_codes

    encoder = cv2.QRCodeEncoder.create()
    matrix = encoder.encode("https://promo.example/verify-qr-04")
    # Phóng to kèm viền trắng chuẩn quiet-zone để QRCodeDetector đọc chính xác.
    scaled = cv2.resize(matrix, (220, 220), interpolation=cv2.INTER_NEAREST)
    canvas = np.full((300, 300, 3), 255, dtype=np.uint8)
    canvas[40:260, 40:260] = cv2.cvtColor(scaled, cv2.COLOR_GRAY2BGR)
    pil_img = Image.fromarray(canvas)

    qr = detect_qr_codes(pil_img)
    assert qr.found is True
    assert "https://promo.example/verify-qr-04" in qr.payloads

    quality = Quality(
        width=640,
        height=480,
        brightness=120,
        contrast=40,
        sharpness=200,
        dark_fraction=0,
        bright_fraction=0,
    )
    safety = Safety(status="ready", model="test", nsfw_score=0.02, message="test")
    # Dù bật strict_cost_gated + local NSFW sạch, có mã QR vẫn BẮT BUỘC gọi Vision AI!
    should_call, skip_reason, _ = decide_vision_gating(
        Policy(vision_mode="strict_cost_gated"), quality, safety, qr=qr
    )
    assert should_call is True
    assert skip_reason is None
    _, signals, rec, risk, prio, _ = evaluate(quality, safety, qr=qr)
    assert "qr_detected" in {s.code for s in signals}
    assert rec == "check_content"
    assert prio in {"high", "critical"}
    assert risk >= 45
