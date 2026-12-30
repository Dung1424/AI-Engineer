"""Bộ kiểm thử tự động cho Mây Pilot — Safety Firewall, CAPTCHA/Loop Guard, Chrome HITL & API."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from browser_agent.config import Settings, detect_installed_browsers
from browser_agent.domain.safety import (
    detect_captcha_wall,
    detect_sensitive_action,
    is_allowed_browser_url,
    is_repeated_action,
)
from browser_agent.domain.schemas import AgentAction, DomElement, RunRequest, StepRecord
from browser_agent.main import create_app
from browser_agent.services.event_bus import RunEventBus
from browser_agent.services.pilot_service import PilotService, temporary_sandbox_server
from browser_agent.storage.repository import RunRepository


def _test_settings(tmp_path: Path, port: int = 8025) -> Settings:
    return Settings(
        api_port=port,
        db_path=tmp_path / "pilot_test.sqlite3",
        screenshots_dir=tmp_path / "shots",
    )


def test_url_ssrf_firewall() -> None:
    assert is_allowed_browser_url("https://news.ycombinator.com/", sandbox_port=8025)[0]
    assert is_allowed_browser_url("http://127.0.0.1:8025/sandbox/", sandbox_port=8025)[0]
    assert is_allowed_browser_url("http://127.0.0.1:8025/sandbox/portal", sandbox_port=8025)[0]

    assert not is_allowed_browser_url("file:///etc/passwd", sandbox_port=8025)[0]
    assert not is_allowed_browser_url("javascript:alert(1)", sandbox_port=8025)[0]
    assert not is_allowed_browser_url("http://169.254.169.254/latest/meta-data/", sandbox_port=8025)[0]
    assert not is_allowed_browser_url("http://10.0.0.5/internal", sandbox_port=8025)[0]
    assert not is_allowed_browser_url("http://127.0.0.1:5176/", sandbox_port=8025)[0]


def test_sensitive_action_captcha_and_loop_guard() -> None:
    pay_el = DomElement(
        element_id=9,
        tag="button",
        text="Xác nhận thanh toán đơn hàng",
        is_sensitive=True,
    )
    act_pay = AgentAction(action="click", element_id=9)
    sens, reason = detect_sensitive_action(act_pay, pay_el)
    assert sens is True
    assert "nhạy cảm" in reason.lower()

    cap, _ = detect_captcha_wall("Verify you are human", "Cloudflare Turnstile challenge")
    assert cap is True

    hist = [
        StepRecord(step_index=1, timestamp="t1", url="https://example.com", action=act_pay),
        StepRecord(step_index=2, timestamp="t2", url="https://example.com", action=act_pay),
    ]
    assert is_repeated_action(hist, act_pay) is True


def test_real_chrome_shop_hitl_approve_and_reject(tmp_path: Path) -> None:
    browsers = detect_installed_browsers()
    assert browsers, "Cần có ít nhất 1 trình duyệt Chromium (Chrome/Cốc Cốc) trên máy."
    choice = "chrome" if "chrome" in browsers else next(iter(browsers.keys()))

    with temporary_sandbox_server() as port:
        cfg = _test_settings(tmp_path, port=port)
        cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
        svc = PilotService(cfg, RunRepository(cfg.db_path), RunEventBus())

        # 1. Phiên duyệt HITL -> đặt hàng thành công & lưu ảnh chụp
        approved_rec = svc.run_sync(
            RunRequest(
                goal="Lọc danh mục Bàn phím, sắp xếp giá thấp đến cao, thêm bàn phím rẻ nhất vào giỏ rồi thanh toán.",
                start_url=f"http://127.0.0.1:{port}/sandbox/",
                browser=choice,  # type: ignore[arg-type]
                headed=False,
                max_steps=10,
                require_hitl=True,
                use_ai=False,
                provider="heuristic",
            ),
            approval_callback=lambda _rid, _t: (True, "Đồng ý thanh toán"),
        )
        assert approved_rec.status == "completed"
        assert approved_rec.metrics.hitl_pauses == 1
        assert approved_rec.metrics.hitl_approved == 1
        assert "#MP-2026-8801" in approved_rec.final_answer
        assert len(list(cfg.screenshots_dir.glob(f"{approved_rec.run_id}-*.png"))) >= 2

        # Xác nhận delete_run dọn sạch cả SQLite lẫn toàn bộ ảnh PNG của phiên đó
        assert svc.delete_run(approved_rec.run_id) is True
        assert svc.get_run(approved_rec.run_id) is None
        assert list(cfg.screenshots_dir.glob(f"{approved_rec.run_id}-*.png")) == []

        # 2. Phiên TỪ CHỐI HITL -> dừng an toàn, không bấm thanh toán
        rejected_rec = svc.run_sync(
            RunRequest(
                goal="Lọc danh mục Bàn phím, thêm vào giỏ rồi thanh toán đơn hàng.",
                start_url=f"http://127.0.0.1:{port}/sandbox/",
                browser=choice,  # type: ignore[arg-type]
                headed=False,
                max_steps=10,
                require_hitl=True,
                use_ai=False,
                provider="heuristic",
            ),
            approval_callback=lambda _rid, _t: (False, "Không muốn thanh toán"),
        )
        assert rejected_rec.status == "cancelled"
        assert rejected_rec.metrics.hitl_pauses == 1
        assert rejected_rec.metrics.hitl_rejected == 1
        assert any(s.status == "rejected" for s in rejected_rec.steps)


def test_real_chrome_portal_table_extract(tmp_path: Path) -> None:
    with temporary_sandbox_server() as port:
        cfg = _test_settings(tmp_path, port=port)
        cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
        svc = PilotService(cfg, RunRepository(cfg.db_path), RunEventBus())

        rec = svc.run_sync(
            RunRequest(
                goal="Trích xuất toàn bộ bảng giá gói GPU trên Mây Portal.",
                start_url=f"http://127.0.0.1:{port}/sandbox/portal",
                browser="auto",
                headed=False,
                max_steps=5,
                use_ai=False,
                provider="heuristic",
            )
        )
        assert rec.status == "completed"
        assert len(rec.extracted_items) == 4
        assert any("H100" in str(row) for row in rec.extracted_items)


def test_fastapi_sandbox_health_and_eval(tmp_path: Path) -> None:
    cfg = _test_settings(tmp_path)
    app = create_app(cfg)
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["service"] == "may-pilot"
    assert len(r_health.json()["browsers"]) >= 1

    assert client.get("/sandbox/").status_code == 200
    assert "Mây Shop Sandbox" in client.get("/sandbox/").text
    assert client.get("/sandbox/portal").status_code == 200
    assert "Mây Portal Sandbox" in client.get("/sandbox/portal").text

    r_tasks = client.get("/api/tasks")
    assert r_tasks.status_code == 200
    assert len(r_tasks.json()["tasks"]) >= 3

    r_eval = client.post("/api/eval")
    assert r_eval.status_code == 200
    data = r_eval.json()
    assert data["all_passed"] is True
    assert data["passed"] == 4


def test_multimodal_vision_planner_payloads(tmp_path: Path, monkeypatch) -> None:
    """Kiểm chứng bộ lập kế hoạch gửi đúng ảnh PNG Set-of-Mark base64 cho Gemini & Cloudflare/Groq Vision."""

    import httpx
    from browser_agent.agent.llm_planner import MultiProviderBrowserPlanner, encode_screenshot_base64
    from browser_agent.browser.driver import PageObservation

    png_path = tmp_path / "som-step-01.png"
    # Header PNG tối thiểu hợp lệ để kiểm tra mã hóa base64
    png_path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    b64 = encode_screenshot_base64(png_path)
    assert b64 is not None and len(b64) > 20

    obs = PageObservation(
        url="https://example.com/",
        title="Trang thử nghiệm Vision",
        elements=[DomElement(element_id=1, tag="button", text="", role="button")],
        visible_text="Popup quảng cáo",
        screenshot_path=png_path,
    )

    captured: list[dict] = []

    class _FakeResp:
        def __init__(self, body: dict) -> None:
            self.status_code = 200
            self._body = body

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._body

    class _FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url: str, **kwargs):
            captured.append({"url": url, "json": kwargs.get("json", {})})
            action_json = '{"action":"click","element_id":1,"reason":"Nhìn thấy nút X đóng popup trên ảnh."}'
            if "generativelanguage.googleapis.com" in url:
                return _FakeResp({"candidates": [{"content": {"parts": [{"text": action_json}]}}]})
            return _FakeResp({"choices": [{"message": {"content": action_json}}]})

    monkeypatch.setattr(httpx, "Client", _FakeClient)

    # 1. Gemini Multimodal Vision (inlineData image/png)
    cfg_gem = Settings(gemini_api_key="test-gem-key", cf_account_id="", cf_api_token="")
    planner_gem = MultiProviderBrowserPlanner(cfg_gem)
    act, prov, used_vision = planner_gem.decide_next_action(
        goal="Đóng popup quảng cáo",
        obs=obs,
        history=[],
        use_ai=True,
        use_vision=True,
        preferred_provider="gemini",
    )
    assert used_vision is True
    assert prov == "gemini-vision"
    assert act.action == "click" and act.element_id == 1
    gem_parts = captured[-1]["json"]["contents"][0]["parts"]
    assert any(p.get("inlineData", {}).get("mimeType") == "image/png" for p in gem_parts)

    # 2. Cloudflare Llama 4 Scout Vision (OpenAI image_url data URI)
    cfg_cf = Settings(cf_account_id="acc123", cf_api_token="tok123", gemini_api_key="")
    planner_cf = MultiProviderBrowserPlanner(cfg_cf)
    act2, prov2, used_vision2 = planner_cf.decide_next_action(
        goal="Đóng popup quảng cáo",
        obs=obs,
        history=[],
        use_ai=True,
        use_vision=True,
        preferred_provider="cloudflare",
    )
    assert used_vision2 is True
    assert prov2 == "cloudflare-vision"
    assert act2.element_id == 1
    cf_payload = captured[-1]["json"]
    assert cf_payload["model"] == cfg_cf.cf_vision_model
    user_content = cf_payload["messages"][1]["content"]
    assert isinstance(user_content, list)
    assert user_content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_unwrap_bing_and_ddg_tracking_urls() -> None:
    import base64
    from browser_agent.browser.driver import unwrap_tracking_url

    target = "https://hasaki.vn/san-pham/combo-simple-sua-rua-mat-tay-trang.html"
    encoded = "a1" + base64.urlsafe_b64encode(target.encode()).decode().rstrip("=")
    bing_link = f"https://www.bing.com/ck/a?!&&p=abc123&u={encoded}&ntb=1"
    assert unwrap_tracking_url(bing_link) == target

    ddg_link = "https://duckduckgo.com/l/?uddg=https%3A%2F%2Ffptshop.com.vn%2Fman-hinh"
    assert unwrap_tracking_url(ddg_link) == "https://fptshop.com.vn/man-hinh"

    # Kiểm chứng chống 404 do URL bị cắt cụt slug (như ...hyperwork-silent -> ...hyperwork-silentkey)
    from browser_agent.agent.loop import _snap_to_verified_url

    real_url = "https://fptshop.com.vn/phu-kien/ban-phim-khong-day-hyperwork-silentkey"
    truncated = "https://fptshop.com.vn/phu-kien/ban-phim-khong-day-hyperwork-silent"
    assert _snap_to_verified_url(truncated, {real_url, "https://fptshop.com.vn/gio-hang"}, "https://fptshop.com.vn/gio-hang") == real_url


def test_export_playwright_script_clear_all_and_profile_reset(tmp_path: Path) -> None:
    """Kiểm chứng xuất mã Python Playwright hợp lệ, dọn sạch toàn bộ lịch sử/PNG và đặt lại hồ sơ đăng nhập."""

    from browser_agent.services.pilot_service import export_playwright_script

    cfg = Settings(
        api_port=8025,
        db_path=tmp_path / "pilot_export.sqlite3",
        screenshots_dir=tmp_path / "shots",
        profiles_dir=tmp_path / "profiles",
    )
    cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
    app = create_app(cfg)
    client = TestClient(app)

    # Tạo 1 phiên mẫu trong SQLite + ảnh giả
    svc: PilotService = app.state.pilot_service
    rec = svc._build_record(
        RunRequest(
            goal="Lọc bàn phím trên Mây Shop",
            start_url="http://127.0.0.1:8025/sandbox/",
            use_persistent_profile=True,
        )
    )
    rec.status = "completed"
    rec.steps.append(
        StepRecord(
            step_index=1,
            timestamp="2026-12-30T00:00:00Z",
            url="http://127.0.0.1:8025/sandbox/",
            thought="Chọn danh mục Bàn phím",
            action=AgentAction(action="select", element_id=5, option="Bàn phím"),
            result_note="Đã chọn 'Bàn phím'",
        )
    )
    svc.repository.save(rec)
    (cfg.screenshots_dir / f"{rec.run_id}-step-01.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    # 1. Xuất mã .py và biên dịch kiểm tra cú pháp Python hợp lệ 100%
    r_exp = client.get(f"/api/runs/{rec.run_id}/export-script")
    assert r_exp.status_code == 200
    script_code = r_exp.text
    assert "sync_playwright" in script_code
    assert "Bàn phím" in script_code
    compile(script_code, "<exported_may_pilot>", "exec")

    # 2. Đặt lại hồ sơ đăng nhập riêng của Mây Pilot
    (cfg.profiles_dir / "chrome").mkdir(parents=True, exist_ok=True)
    (cfg.profiles_dir / "chrome" / "Cookies").write_text("dummy", encoding="utf-8")
    r_prof = client.post("/api/profile/reset")
    assert r_prof.status_code == 200
    assert not (cfg.profiles_dir / "chrome" / "Cookies").exists()

    # 3. Dọn sạch toàn bộ lịch sử & ảnh PNG
    r_clr = client.delete("/api/runs")
    assert r_clr.status_code == 200
    assert r_clr.json()["deleted_runs"] == 1
    assert r_clr.json()["deleted_pngs"] == 1
    assert list(cfg.screenshots_dir.glob("*.png")) == []



