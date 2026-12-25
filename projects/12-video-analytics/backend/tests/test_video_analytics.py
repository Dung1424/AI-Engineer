"""Kiểm thử toàn diện Mây Vision (Repo 12): Geometry, Dwell Time/Cooldown, Upload MP4, ROI Rules, Background Job, AI Summary & Export."""

import time
from pathlib import Path

import httpx
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from video_analytics.config import Settings
from video_analytics.domain.geometry import (
    HomographyCalibrator,
    bbox_footpoint,
    compute_iou,
    detect_line_crossing,
    point_in_polygon,
    tripwire_in_normal,
)
from video_analytics.domain.rules import RuleEvaluationEngine, TrackedDetection
from video_analytics.main import create_app
from video_analytics.providers.detector import VelocityHybridMatcher, compute_focus_crop


def build_test_app(tmp_path: Path, llm_transport=None, cf_enabled: bool = False):
    db_path = tmp_path / "vision-test.sqlite3"
    db_url = f"sqlite:///{db_path}"
    backend_root = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")

    settings = Settings(
        database_url=db_url,
        runtime_dir=str(tmp_path / "runtime"),
        cloudflare_account_id="acc-test" if cf_enabled else "",
        cloudflare_api_token="tok-test" if cf_enabled else "",
    )
    return create_app(settings=settings, llm_transport=llm_transport, seed_samples=True)


def test_geometry_polygon_line_and_iou():
    poly = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]
    assert point_in_polygon((0.5, 0.5), poly) is True
    assert point_in_polygon((0.1, 0.5), poly) is False
    assert bbox_footpoint((100.0, 50.0, 200.0, 300.0)) == (150.0, 300.0)
    assert compute_iou((0, 0, 100, 100), (50, 0, 150, 100)) == 1.0 / 3.0

    dir_a = detect_line_crossing((0.3, 0.5), (0.7, 0.5), (0.5, 0.1), (0.5, 0.9))
    dir_b = detect_line_crossing((0.7, 0.5), (0.3, 0.5), (0.5, 0.1), (0.5, 0.9))
    assert dir_a in ("in", "out")
    assert dir_b in ("in", "out")
    assert dir_a != dir_b
    assert detect_line_crossing((0.1, 0.2), (0.2, 0.3), (0.5, 0.1), (0.5, 0.9)) is None


def test_rule_engine_dwell_time_cooldown_and_deduplicated_crossing():
    rules = [
        {
            "id": "R-LINE",
            "name": "Cửa chính",
            "rule_type": "tripwire_line",
            "points": [[0.5, 0.1], [0.5, 0.9]],
            "target_classes": ["person"],
            "min_dwell_sec": 0.0,
            "cooldown_sec": 3.0,
            "enabled": True,
        },
        {
            "id": "R-ZONE",
            "name": "Quầy cấm",
            "rule_type": "polygon_intrusion",
            "points": [[0.6, 0.2], [0.95, 0.2], [0.95, 0.8], [0.6, 0.8]],
            "target_classes": ["person"],
            "min_dwell_sec": 1.5,
            "cooldown_sec": 4.0,
            "enabled": True,
        },
    ]
    eng = RuleEvaluationEngine(rules=rules, width=1000, height=500)

    # Đối tượng #1 đi từ trái sang phải qua vạch -> đếm đúng 1 lần
    eng.process_frame([TrackedDetection(1, "person", 0.9, (350, 100, 410, 250))], 0.0, 0)
    ev1 = eng.process_frame([TrackedDetection(1, "person", 0.9, (520, 100, 580, 250))], 0.5, 1)
    assert len(ev1) == 1 and ev1[0].event_type in ("line_in", "line_out")

    # Đối tượng #1 bước vào vùng cấm 0.8s rồi ra ngay -> lọc báo động giả (0 cảnh báo)
    ev2 = eng.process_frame([TrackedDetection(1, "person", 0.9, (700, 100, 760, 250))], 1.0, 2)
    ev3 = eng.process_frame([TrackedDetection(1, "person", 0.9, (700, 100, 760, 250))], 1.8, 3)
    ev4 = eng.process_frame([TrackedDetection(1, "person", 0.9, (520, 100, 580, 250))], 2.1, 4)
    assert len(ev2) == 0 and len(ev3) == 0 and len(ev4) == 0

    # Đối tượng #2 đứng lì trong vùng cấm 2.0s -> phát đúng 1 cảnh báo, trong 4s cooldown không spam thêm
    assert (
        len(eng.process_frame([TrackedDetection(2, "person", 0.92, (700, 100, 760, 250))], 3.0, 5))
        == 0
    )
    ev5 = eng.process_frame([TrackedDetection(2, "person", 0.92, (700, 100, 760, 250))], 4.7, 6)
    assert len(ev5) == 1 and ev5[0].event_type == "zone_intrusion"
    assert (
        len(eng.process_frame([TrackedDetection(2, "person", 0.92, (700, 100, 760, 250))], 6.0, 7))
        == 0
    )

    # Ô tô bị bỏ qua vì target_classes chỉ có ["person"]
    assert (
        len(eng.process_frame([TrackedDetection(3, "car", 0.95, (700, 100, 820, 250))], 8.0, 8))
        == 0
    )
    assert (
        len(eng.process_frame([TrackedDetection(3, "car", 0.95, (700, 100, 820, 250))], 10.5, 9))
        == 0
    )
    assert eng.summary_metrics()["total_intrusions"] == 1


def test_accuracy_upgrades_majority_vote_dwell_grace_and_ghost_filter():
    # Pháp tuyến mũi tên IN phải trùng khớp toán học với detect_line_crossing
    a, b = (0.1, 0.5), (0.9, 0.5)
    nx, ny = tripwire_in_normal(a, b)
    mid = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
    before = (mid[0] - nx * 0.1, mid[1] - ny * 0.1)
    after = (mid[0] + nx * 0.1, mid[1] + ny * 0.1)
    assert detect_line_crossing(before, after, a, b) == "in"
    assert detect_line_crossing(after, before, a, b) == "out"

    rules = [
        {
            "id": "R-ZONE",
            "name": "Làn cấm",
            "rule_type": "polygon_intrusion",
            "points": [[0.5, 0.2], [0.95, 0.2], [0.95, 0.9], [0.5, 0.9]],
            "target_classes": ["car"],
            "min_dwell_sec": 1.2,
            "cooldown_sec": 5.0,
            "enabled": True,
        }
    ]
    eng = RuleEvaluationEngine(
        rules=rules, width=1000, height=500, min_confirm_frames=3, dwell_grace_sec=0.65
    )

    # Track #10 khung đầu nhận nhầm truck (conf 0.35), 2 khung sau nhận đúng car (conf 0.80) -> majority vote thành car
    eng.process_frame([TrackedDetection(10, "truck", 0.35, (700, 100, 820, 300))], 0.0, 0)
    eng.process_frame([TrackedDetection(10, "car", 0.80, (700, 100, 820, 300))], 0.5, 1)
    # Khung 1.0s bị che khuất (không thấy #10) nhưng vẫn trong grace window 0.65s -> không reset dwell!
    eng.process_frame([], 1.0, 2)
    evs = eng.process_frame([TrackedDetection(10, "car", 0.85, (700, 100, 820, 300))], 1.8, 3)

    # Track #99 nhiễu chỉ xuất hiện 1 khung -> bị lọc khỏi unique_tracks & exported_tracks
    eng.process_frame([TrackedDetection(99, "person", 0.31, (100, 100, 140, 220))], 2.0, 4)

    assert len(evs) == 1 and evs[0].object_class == "car" and evs[0].dwell_sec >= 1.2
    metrics = eng.summary_metrics()
    assert metrics["unique_tracks"] == 1
    assert metrics["filtered_short_tracks"] == 1
    assert metrics["class_breakdown"] == {"car": 1}
    assert [t["track_id"] for t in eng.exported_tracks()] == [10]


def test_velocity_hybrid_matcher_and_focus_crop():
    # 1. Xe chạy rất nhanh nhảy quá 1 thân xe mỗi khung (IoU = 0) nhưng vẫn giữ đúng 1 track_id!
    matcher = VelocityHybridMatcher(track_buffer=20)
    # Khung 1 -> 2 -> 3: xe di chuyển xuống dưới 65px mỗi khung (chiều cao hộp 50px -> IoU = 0.0!)
    r1 = matcher.update([((200.0, 100.0, 260.0, 150.0), "car", 0.72)], high_thresh=0.25)
    r2 = matcher.update([((200.0, 165.0, 260.0, 215.0), "car", 0.78)], high_thresh=0.25)
    r3 = matcher.update([((200.0, 232.0, 262.0, 284.0), "truck", 0.20)], high_thresh=0.25)  # Stage-2 low-conf + car->truck!
    assert len(r1) == 1 and len(r2) == 1 and len(r3) == 1
    assert r1[0].track_id == r2[0].track_id == r3[0].track_id

    # 2. Focus crop tự cắt bỏ bầu trời trên cao tốc khi luật chỉ nằm ở nửa dưới
    highway_rules = [
        {"enabled": True, "points": [[0.08, 0.78], [0.92, 0.78]]},
        {"enabled": True, "points": [[0.76, 0.62], [0.96, 0.62], [0.98, 0.95], [0.80, 0.95]]},
    ]
    crop = compute_focus_crop(highway_rules, width=960, height=540)
    assert crop is not None
    cx1, cy1, cx2, cy2 = crop
    assert cy1 >= 150 and cy2 == 540 and (cx2 - cx1) >= 800

    # 3. Khi luật phủ toàn khung hình thì không cắt (trả None)
    full_rules = [{"enabled": True, "points": [[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]}]
    assert compute_focus_crop(full_rules, width=960, height=540) is None


def test_homography_speed_estimation_and_violation():
    # Tứ giác hình chữ nhật đơn giản [0.2..0.8] × [0.2..0.8] ứng với 12m rộng × 40m dài
    quad = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]
    cal = HomographyCalibrator(quad, real_width_m=12.0, real_length_m=40.0)
    w_top = cal.to_world_meters((0.5, 0.2))
    w_bot = cal.to_world_meters((0.5, 0.8))
    assert w_top is not None and w_bot is not None
    assert abs(w_top[0] - 6.0) < 1e-3 and abs(w_top[1] - 0.0) < 1e-3
    assert abs(w_bot[0] - 6.0) < 1e-3 and abs(w_bot[1] - 40.0) < 1e-3

    # Xe đi hết 20m trong 0.8s => tốc độ đúng 25 m/s = 90 km/h (vượt giới hạn 70 km/h)
    rules = [
        {
            "id": "R-SPD",
            "name": "Đo tốc độ cao tốc",
            "rule_type": "speed_zone",
            "points": [[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]],
            "target_classes": ["car"],
            "min_dwell_sec": 0.0,
            "cooldown_sec": 5.0,
            "real_width_m": 12.0,
            "real_length_m": 40.0,
            "speed_limit_kmh": 70.0,
            "enabled": True,
        }
    ]
    eng = RuleEvaluationEngine(rules=rules, width=1000, height=1000, min_confirm_frames=2)
    triggered_all = []
    # 5 bước cách nhau 0.2s, mỗi bước tiến 0.075 chuẩn hóa (= 5m => 25 m/s = 90 km/h)
    for step in range(5):
        y_foot = 250.0 + step * 75.0
        evs = eng.process_frame(
            [TrackedDetection(7, "car", 0.9, (460.0, y_foot - 60.0, 540.0, y_foot))],
            timestamp_sec=step * 0.2,
            frame_index=step,
        )
        triggered_all.extend(evs)

    assert len(triggered_all) == 1
    assert triggered_all[0].event_type == "speed_violation"
    assert 85.0 <= triggered_all[0].speed_kmh <= 95.0
    m = eng.summary_metrics()
    assert m["total_speed_violations"] == 1
    assert 85.0 <= m["max_speed_kmh"] <= 95.0


def test_end_to_end_sample_analysis_rules_export_and_cloudflare_mock(tmp_path):
    def cf_handler(request: httpx.Request) -> httpx.Response:
        import json

        body = json.loads(request.content.decode("utf-8"))
        facts = json.loads(body["messages"][1]["content"])
        n_int = facts["total_intrusions"]
        return httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "response": (
                        f"- Tóm tắt Cloudflare AI: Ghi nhận {facts['unique_tracks']} đối tượng, "
                        f"vào {facts['total_in']} / ra {facts['total_out']} và phát hiện {n_int} cảnh báo xâm nhập quầy thu ngân."
                    )
                },
            },
        )

    app = build_test_app(tmp_path, llm_transport=httpx.MockTransport(cf_handler), cf_enabled=True)
    with TestClient(app) as client:
        assert client.get("/api/health/ready").status_code == 200
        prov = client.get("/api/provider").json()
        assert prov["cloudflare_available"] is True

        ws = client.get("/api/workspace").json()
        assert len(ws["videos"]) == 3
        retail = next(v for v in ws["videos"] if v["id"] == "VID-RETAIL-01")
        assert client.get(retail["poster_url"]).status_code == 200
        assert client.get(retail["media_url"]).status_code == 200

        # Thêm và xóa luật ROI mới
        created = client.post(
            f"/api/videos/{retail['id']}/rules",
            json={
                "name": "Góc trưng bày VIP",
                "rule_type": "polygon_intrusion",
                "points": [[0.1, 0.1], [0.3, 0.1], [0.3, 0.3]],
                "target_classes": ["person"],
                "min_dwell_sec": 2.0,
                "cooldown_sec": 5.0,
                "color": "#eab308",
            },
        )
        assert created.status_code == 201
        new_rule_id = created.json()["rule"]["id"]
        assert client.delete(f"/api/videos/{retail['id']}/rules/{new_rule_id}").status_code == 200

        # Chạy job phân tích thật trên video mẫu Retail
        start = client.post(
            "/api/jobs",
            json={
                "video_id": retail["id"],
                "engine": "motion_tracker",
                "target_fps": 7.5,
                "confidence_threshold": 0.35,
                "use_ai_summary": True,
            },
        )
        assert start.status_code == 202
        job_id = start.json()["job"]["id"]

        detail = None
        for _ in range(80):
            detail = client.get(f"/api/jobs/{job_id}").json()
            if detail["status"] in ("completed", "failed"):
                break
            time.sleep(0.1)

        assert detail is not None and detail["status"] == "completed", detail
        assert detail["metrics"]["unique_tracks"] >= 2
        assert detail["metrics"]["total_intrusions"] >= 1
        assert detail["summary_source"] == "cloudflare_ai"
        assert "Cloudflare AI" in detail["summary_text"]
        assert client.get(detail["annotated_media_url"]).status_code == 200
        assert len(detail["events"]) >= 2
        assert client.get(detail["events"][0]["snapshot_url"]).status_code == 200

        # Xuất Markdown & CSV
        md_resp = client.get(f"/api/jobs/{job_id}/export?format=markdown")
        assert md_resp.status_code == 200 and retail["id"] in md_resp.text
        csv_resp = client.get(f"/api/jobs/{job_id}/export?format=csv")
        assert csv_resp.status_code == 200 and "event_id,timestamp_sec" in csv_resp.text


def test_upload_custom_video_and_reset_workspace(tmp_path):
    app = build_test_app(tmp_path)
    with TestClient(app) as client:
        ws = client.get("/api/workspace").json()
        sample_mp4 = Path(ws["videos"][0]["source_path"]).read_bytes()

        up = client.post(
            "/api/videos/upload",
            files={"file": ("camera-kho-test.mp4", sample_mp4, "video/mp4")},
            data={"title": "Camera Kho Test"},
        )
        assert up.status_code == 201
        uploaded = up.json()["video"]
        assert uploaded["title"] == "Camera Kho Test"
        assert uploaded["is_sample"] is False
        assert len(uploaded["rules"]) == 1

        # Reset phải xóa sạch video tự upload và giữ nguyên 3 video mẫu
        after_reset = client.post("/api/workspace/reset").json()
        assert len(after_reset["videos"]) == 3
        assert len(after_reset["jobs"]) == 0


def test_video_analytics_profiles_switch_and_filter(tmp_path):
    app = build_test_app(tmp_path)
    with TestClient(app) as client:
        ws = client.get("/api/workspace").json()
        assert len(ws["profiles"]) == 5
        by_id = {v["id"]: v for v in ws["videos"]}
        assert by_id["VID-RETAIL-01"]["analytics_profile"] == "people"
        assert by_id["VID-PARKING-02"]["analytics_profile"] == "mixed"
        assert by_id["VID-WAREHOUSE-03"]["analytics_profile"] == "people"

        # Đổi chế độ video sang traffic qua API PATCH
        patched = client.patch(
            "/api/videos/VID-PARKING-02/profile",
            json={"analytics_profile": "traffic"},
        )
        assert patched.status_code == 200
        assert patched.json()["video"]["analytics_profile"] == "traffic"


def test_pose_fall_detection_and_upright_anti_false_alarm():
    def make_kp(shoulder_xy, hip_xy, ankle_xy):
        kps = [(0.0, 0.0, 0.0)] * 17
        kps[0] = (shoulder_xy[0], max(0.0, shoulder_xy[1] - 20.0), 0.9)
        kps[5] = (shoulder_xy[0] - 10.0, shoulder_xy[1], 0.95)
        kps[6] = (shoulder_xy[0] + 10.0, shoulder_xy[1], 0.95)
        kps[11] = (hip_xy[0] - 8.0, hip_xy[1], 0.95)
        kps[12] = (hip_xy[0] + 8.0, hip_xy[1], 0.95)
        kps[15] = (ankle_xy[0] - 6.0, ankle_xy[1], 0.9)
        kps[16] = (ankle_xy[0] + 6.0, ankle_xy[1], 0.9)
        return kps

    rules = [
        {
            "id": "R-FALL",
            "name": "Phòng theo dõi té ngã",
            "rule_type": "fall_zone",
            "points": [[0.02, 0.05], [0.98, 0.05], [0.98, 0.98], [0.02, 0.98]],
            "target_classes": ["person"],
            "min_dwell_sec": 1.2,
            "cooldown_sec": 6.0,
            "enabled": True,
        }
    ]
    eng = RuleEvaluationEngine(rules=rules, width=720, height=540, min_confirm_frames=2)

    # 1. Đứng thẳng 3 giây -> 0 báo động giả
    upright_kp = make_kp((360.0, 200.0), (360.0, 310.0), (360.0, 440.0))
    for i in range(6):
        evs = eng.process_frame(
            [TrackedDetection(1, "person", 0.92, (320, 170, 400, 450), keypoints=upright_kp)],
            timestamp_sec=i * 0.5,
            frame_index=i,
        )
        assert len(evs) == 0

    # 2. Ngã nằm ngang (vai (240, 410), hông (370, 420), góc thân ~85°) và bất động 1.5s -> phát cảnh báo fall_detected!
    fallen_kp = make_kp((240.0, 410.0), (370.0, 420.0), (490.0, 425.0))
    fall_evs = []
    for i in range(4):
        evs = eng.process_frame(
            [TrackedDetection(1, "person", 0.90, (210, 370, 505, 450), keypoints=fallen_kp)],
            timestamp_sec=3.5 + i * 0.5,
            frame_index=10 + i,
        )
        fall_evs.extend(evs)

    assert len(fall_evs) == 1
    assert fall_evs[0].event_type == "fall_detected"
    assert fall_evs[0].severity == "high"
    assert eng.summary_metrics()["total_falls"] == 1


def test_multi_face_age_emotion_aggregation_and_alert():
    rules = [
        {
            "id": "R-FACE",
            "name": "Quầy lễ tân",
            "rule_type": "face_zone",
            "points": [[0.05, 0.05], [0.95, 0.05], [0.95, 0.95], [0.05, 0.95]],
            "target_classes": ["person"],
            "min_dwell_sec": 1.0,
            "cooldown_sec": 5.0,
            "enabled": True,
        }
    ]
    eng = RuleEvaluationEngine(rules=rules, width=800, height=500, min_confirm_frames=2)

    # 2 khuôn mặt cùng khung hình: #1 vui vẻ (~28 tuổi, Nam), #2 tức giận kéo dài (~40 tuổi, Nữ)
    evs_all = []
    for step, (a1, a2) in enumerate([(26.0, 39.0), (28.0, 41.0), (30.0, 40.0)]):
        evs = eng.process_frame(
            [
                TrackedDetection(
                    1,
                    "person",
                    0.92,
                    (150, 120, 230, 220),
                    face_attrs={
                        "age": a1,
                        "gender": "male",
                        "emotion": "happiness",
                        "emotion_conf": 0.88,
                        "sentiment": "positive",
                    },
                ),
                TrackedDetection(
                    2,
                    "person",
                    0.90,
                    (450, 130, 530, 230),
                    face_attrs={
                        "age": a2,
                        "gender": "female",
                        "emotion": "anger",
                        "emotion_conf": 0.85,
                        "sentiment": "negative",
                    },
                ),
            ],
            timestamp_sec=step * 0.6,
            frame_index=step,
        )
        evs_all.extend(evs)

    assert len(evs_all) == 1
    assert evs_all[0].event_type == "emotion_alert"
    assert evs_all[0].track_id == 2
    m = eng.summary_metrics()
    fs = m["face_summary"]
    assert fs is not None and fs["faces_analyzed"] == 2
    assert fs["avg_age"] == 34.0
    assert fs["gender_breakdown"] == {"male": 1, "female": 1}
    assert fs["sentiment_breakdown"]["positive"] == 1
    assert fs["sentiment_breakdown"]["negative"] == 1


def test_delete_single_and_bulk_videos_and_jobs(tmp_path):
    app = build_test_app(tmp_path)
    with TestClient(app) as client:
        ws = client.get("/api/workspace").json()
        vid0 = ws["videos"][0]
        vid1 = ws["videos"][1]

        # Chạy 2 job để test xóa từng job & xóa hết lịch sử phân tích
        job_ids = []
        for vid in (vid0, vid1):
            r = client.post(
                "/api/jobs",
                json={
                    "video_id": vid["id"],
                    "engine": "motion_tracker",
                    "target_fps": 6.0,
                    "confidence_threshold": 0.35,
                    "use_ai_summary": False,
                },
            )
            assert r.status_code == 202
            jid = r.json()["job"]["id"]
            for _ in range(80):
                d = client.get(f"/api/jobs/{jid}").json()
                if d["status"] in ("completed", "failed"):
                    break
                time.sleep(0.08)
            job_ids.append(jid)

        # Xóa từng job
        del_one_job = client.delete(f"/api/jobs/{job_ids[0]}")
        assert del_one_job.status_code == 200
        assert len(del_one_job.json()["workspace"]["jobs"]) == 1

        # Xóa hết lịch sử phân tích (giữ nguyên 3 video)
        del_all_jobs = client.delete("/api/jobs")
        assert del_all_jobs.status_code == 200
        assert del_all_jobs.json()["deleted_jobs"] == 1
        assert len(del_all_jobs.json()["workspace"]["jobs"]) == 0
        assert len(del_all_jobs.json()["workspace"]["videos"]) == 3

        # Xóa từng video
        del_one_vid = client.delete(f"/api/videos/{vid0['id']}")
        assert del_one_vid.status_code == 200
        assert len(del_one_vid.json()["workspace"]["videos"]) == 2

        # Xóa hết toàn bộ video
        del_all_vids = client.delete("/api/videos")
        assert del_all_vids.status_code == 200
        assert del_all_vids.json()["deleted_videos"] == 2
        assert len(del_all_vids.json()["workspace"]["videos"]) == 0
        assert len(del_all_vids.json()["workspace"]["jobs"]) == 0


def test_live_face_stream_session_smoothing_and_websocket(tmp_path):
    import cv2
    import numpy as np
    from video_analytics.providers.face_analyzer import LiveFaceStreamSession

    class FakeFaceSession:
        def __init__(self):
            self.calls = 0

        def track_frame(self, frame, confidence_threshold=0.5):
            self.calls += 1
            return [
                TrackedDetection(
                    1,
                    "person",
                    0.93,
                    (120.0, 60.0, 260.0, 220.0),
                    face_attrs={
                        "age": 24.0 + self.calls,
                        "gender": "male",
                        "emotion": "happiness",
                        "emotion_conf": 0.86,
                        "sentiment": "positive",
                        "emotion_probs": {
                            "anger": 0.01,
                            "contempt": 0.01,
                            "disgust": 0.01,
                            "fear": 0.01,
                            "happiness": 0.86,
                            "neutral": 0.07,
                            "sadness": 0.01,
                            "surprise": 0.02,
                        },
                    },
                )
            ]

    app = build_test_app(tmp_path)
    app.state.service.detector.create_live_face_session = lambda: LiveFaceStreamSession(
        FakeFaceSession()
    )
    blank = np.zeros((360, 640, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", blank)
    assert ok
    jpg_bytes = encoded.tobytes()

    with TestClient(app) as client:
        with client.websocket_connect("/api/live/face-ws") as ws:
            ready = ws.receive_json()
            assert ready["type"] == "ready"

            ws.send_bytes(jpg_bytes)
            r1 = ws.receive_json()
            assert r1["type"] == "result"
            assert len(r1["faces"]) == 1
            assert r1["faces"][0]["gender"] == "male"
            assert r1["faces"][0]["emotion"] == "happiness"
            assert r1["faces"][0]["emotion_vi"] == "Vui vẻ"
            assert r1["faces"][0]["age"] == 25.0

            ws.send_bytes(jpg_bytes)
            r2 = ws.receive_json()
            assert r2["faces"][0]["age"] == 25.5
            assert r2["faces"][0]["samples_count"] == 2

            ws.send_json({"type": "reset"})
            rst = ws.receive_json()
            assert rst["type"] == "reset_ok"
