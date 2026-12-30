"""Dịch vụ điều phối phiên chạy Mây Pilot, quản lý nền, HITL và bộ đánh giá Golden Eval 4/4."""

from __future__ import annotations

import re
import shutil
import tempfile
import threading
import uuid
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.parse import quote_plus

from browser_agent.agent.loop import BrowserAgentRunner
from browser_agent.config import Settings, detect_installed_browsers
from browser_agent.domain.safety import (
    detect_captcha_wall,
    is_allowed_browser_url,
    is_repeated_action,
)
from browser_agent.domain.schemas import (
    AgentAction,
    PilotEvent,
    RunRecord,
    RunRequest,
    RunSummary,
    StepRecord,
)
from browser_agent.sandbox.pages import PORTAL_HTML, SHOP_HTML
from browser_agent.services.event_bus import RunEventBus
from browser_agent.storage.repository import RunRepository


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_product_query(goal: str) -> str:
    """Rút gọn cụm từ khóa sản phẩm sạch từ câu lệnh tiếng Việt nhiều vế."""

    q = goal.strip()
    # Bỏ các mệnh đề hành động/địa chỉ cửa hàng để giữ lại đúng tên sản phẩm
    q = re.sub(
        r"(?:hãy\s+nhớ|nhớ|vui\s+lòng|giúp\s+tôi|cho\s+tôi|tìm\s+kiếm|tìm|mua|"
        r"và\s+thêm\s+giỏ\s+hàng.*|thêm\s+vào\s+giỏ.*|sau\s+đó\s+đến\s+trang.*|"
        r"đến\s+trang\s+checkout.*|ở\s+trên\s+\w+|trên\s+(?:shopee|shoppe|tiki|lazada|hasaki|cellphones|fpt\s*shop)|"
        r"ở\s+(?:shopee|shoppe|tiki|lazada|hasaki|cellphones|fpt\s*shop)|"
        r"để\s+mua|ưu\s+tiên.*|giá\s+(?:khoảng|tầm|dưới|từ).*|dưới\s+\d+\s*(?:triệu|tr|nghìn|k).*)",
        " ",
        q,
        flags=re.IGNORECASE,
    )
    q = re.sub(r"[,.;]+", " ", q)
    q = re.sub(r"\s+", " ", q).strip()
    return q[:70] if len(q) >= 3 else goal.strip()[:60]


def _extract_destination(goal: str) -> str:
    """Trích xuất tên địa điểm du lịch/khách sạn từ câu lệnh tiếng Việt."""

    q = re.sub(
        r"(?:tìm\s+kiếm|tìm|giúp\s+tôi|cho\s+tôi|chỗ|nơi|đặt\s+phòng|khách\s+sạn|"
        r"homestay|resort|nhà\s+nghỉ|đi\s+du\s+lịch|du\s+lịch|ở|tại|giá\s+.*|tầm\s+.*|dưới\s+.*)",
        " ",
        goal,
        flags=re.IGNORECASE,
    )
    q = re.sub(r"[,.;!?]+", " ", q)
    q = re.sub(r"\s+", " ", q).strip()
    return q[:60] if len(q) >= 2 else "Ha Long Bay"


def _clean_search_query(goal: str) -> str:
    """Rút gọn câu hội thoại thành từ khóa tìm kiếm sạch hơn cho Bing."""

    q = re.sub(
        r"^(?:hãy\s+|vui\s+lòng\s+)?(?:tìm\s+kiếm|tìm|giúp\s+tôi|cho\s+tôi|tôi\s+muốn\s+tìm)\s+(?:cho\s+tôi\s+)?",
        "",
        goal.strip(),
        flags=re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", q).strip()[:120] or goal.strip()[:120]


def resolve_start_url(goal: str, raw_url: str, sandbox_base_url: str) -> str:
    """Tự động định tuyến URL web thật phù hợp khi người dùng chỉ gõ yêu cầu tiếng Việt mà không dán URL."""

    cleaned_url = raw_url.strip()
    if cleaned_url:
        if not cleaned_url.startswith(("http://", "https://", "file://", "javascript:")):
            return f"https://{cleaned_url}"
        return cleaned_url

    g = goal.strip()
    gl = g.lower()

    # 1. Nếu câu yêu cầu có chứa sẵn URL/tên miền cụ thể (vd: vnexpress.net, tuoitre.vn, github.com...)
    explicit_url = re.search(r"https?://[^\s]+", g)
    if explicit_url:
        return explicit_url.group(0).rstrip(".,;)")
    explicit_domain = re.search(r"\b([a-z0-9-]+\.(?:vn|com\.vn|net|com|org|io|ai))\b", gl)
    if explicit_domain:
        return f"https://{explicit_domain.group(1)}/"

    # 2. Nếu người dùng gọi đích danh Web Sandbox nội bộ
    base = sandbox_base_url.rstrip("/")
    if "mây shop" in gl or "may shop" in gl:
        return f"{base}/"
    if "mây portal" in gl or "may portal" in gl:
        return f"{base}/portal"

    # 3. Ưu tiên tuyệt đối tên sàn / cửa hàng mà người dùng chỉ định rõ trong câu lệnh
    prod_q = quote_plus(_extract_product_query(g))
    if "shopee" in gl or "shoppe" in gl:
        return f"https://shopee.vn/search?keyword={prod_q}"
    if "tiki" in gl:
        return f"https://tiki.vn/search?q={prod_q}"
    if "lazada" in gl:
        return f"https://www.lazada.vn/catalog/?q={prod_q}"
    if "hasaki" in gl:
        return f"https://hasaki.vn/catalogsearch/result/?q={prod_q}"
    if "cellphones" in gl or "cellphone" in gl:
        return f"https://cellphones.com.vn/catalogsearch/result?q={prod_q}"
    if "gearvn" in gl:
        return f"https://gearvn.com/search?type=product&q={prod_q}"
    if "thegioididong" in gl or "thế giới di động" in gl:
        return f"https://www.thegioididong.com/tim-kiem?key={prod_q}"
    if "fptshop" in gl or "fpt shop" in gl:
        return f"https://fptshop.com.vn/tim-kiem?s={prod_q}"

    # 4. Định tuyến thông minh tới các trang báo / tri thức phổ biến tại Việt Nam & quốc tế
    if any(k in gl for k in ("vnexpress", "tin nóng", "tin tức", "thời sự", "báo hôm nay", "tin việt nam", "tin viêt nam")):
        return "https://vnexpress.net/"
    if "tuổi trẻ" in gl or "tuoitre" in gl:
        return "https://tuoitre.vn/"
    if "dân trí" in gl or "dantri" in gl:
        return "https://dantri.com.vn/"
    if any(k in gl for k in ("cafef", "chứng khoán", "giá vàng", "tài chính")):
        return "https://cafef.vn/"
    if "hacker news" in gl:
        return "https://news.ycombinator.com/"
    if "wikipedia" in gl or "wiki" in gl:
        return f"https://vi.wikipedia.org/w/index.php?search={quote_plus(g)}"

    # 5. Đặt phòng / khách sạn / resort / du lịch -> mở thẳng kết quả Booking.com đúng điểm đến
    if any(k in gl for k in ("đặt phòng", "khách sạn", "homestay", "resort", "booking", "du lịch")):
        dest = _extract_destination(g)
        return f"https://www.booking.com/searchresults.vi.html?ss={quote_plus(dest)}"

    # 6. Mua sắm đồ công nghệ không chỉ định sàn -> mở thẳng FPT Shop (nhanh, giá VNĐ thật, không bắt đăng nhập)
    if any(k in gl for k in ("màn hình", "laptop", "điện thoại", "iphone", "tai nghe", "bàn phím", "chuột", "máy tính bảng", "ipad", "đồng hồ thông minh")):
        return f"https://fptshop.com.vn/tim-kiem?s={prod_q}"

    # 7. Mặc định: tìm trên Bing với từ khóa đã rút gọn sạch
    return f"https://www.bing.com/search?q={quote_plus(_clean_search_query(g))}"


def get_starter_tasks(sandbox_base_url: str) -> list[dict[str, Any]]:
    """Danh sách kịch bản mẫu 1-click giúp người học kiểm chứng đầy đủ web thật, Set-of-Mark, HITL và trích xuất bảng."""

    base = sandbox_base_url.rstrip("/")
    return [
        {
            "id": "public-vn-news",
            "title": "Đọc tin nóng Việt Nam hôm nay trên VnExpress",
            "badge": "Web thật",
            "start_url": "https://vnexpress.net/",
            "goal": "Mở VnExpress, bấm vào bài tin nóng nổi bật nhất hôm nay và tóm tắt nội dung chính.",
            "max_steps": 6,
            "require_hitl": True,
        },
        {
            "id": "shop-hitl-checkout",
            "title": "Mây Shop: Tìm bàn phím rẻ nhất & chờ duyệt thanh toán (HITL)",
            "badge": "HITL An toàn",
            "start_url": f"{base}/",
            "goal": "Lọc danh mục Bàn phím, sắp xếp giá thấp đến cao, thêm sản phẩm rẻ nhất vào giỏ hàng rồi mở thanh toán để xác nhận đơn hàng.",
            "max_steps": 10,
            "require_hitl": True,
        },
        {
            "id": "portal-gpu-extract",
            "title": "Mây Portal: Trích xuất bảng giá Cloud GPU 2026 thành JSON/CSV",
            "badge": "Trích xuất bảng",
            "start_url": f"{base}/portal",
            "goal": "Đọc và trích xuất đầy đủ bảng giá các gói hạ tầng GPU doanh nghiệp 2026 trên Mây Portal.",
            "max_steps": 6,
            "require_hitl": True,
        },
        {
            "id": "public-hn-extract",
            "title": "Web công khai thật: Trích xuất tin nổi bật trên Hacker News",
            "badge": "Web công khai",
            "start_url": "https://news.ycombinator.com/",
            "goal": "Mở trang chủ Hacker News và trích xuất danh sách các bài viết nổi bật đang hiển thị.",
            "max_steps": 5,
            "require_hitl": True,
        },
    ]


@contextmanager
def temporary_sandbox_server() -> Iterator[int]:
    """Khởi chạy máy chủ HTTP Sandbox tạm trên cổng ngẫu nhiên cho pytest và `may-pilot eval` độc lập."""

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path.startswith("/sandbox/portal"):
                body = PORTAL_HTML.encode("utf-8")
            elif self.path.startswith("/sandbox"):
                body = SHOP_HTML.encode("utf-8")
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port
    finally:
        server.shutdown()
        server.server_close()


def export_playwright_script(record: RunRecord) -> str:
    """Sinh đoạn mã Python Playwright độc lập tái hiện lại quy trình Agent vừa chạy (0 token AI khi chạy lại)."""

    lines = [
        '"""Kịch bản Playwright tự động sinh từ Mây Pilot — chạy lại trực tiếp 0 token AI."""',
        "",
        "from playwright.sync_api import sync_playwright",
        "",
        f"# Mục tiêu gốc: {record.goal}",
        f"# Phiên nguồn: {record.run_id}",
        "",
        "def run() -> None:",
        "    with sync_playwright() as p:",
        '        browser = p.chromium.launch(channel="chrome", headless=False)',
        '        context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="vi-VN")',
        "        page = context.new_page()",
        f"        page.goto({record.start_url!r}, wait_until='domcontentloaded')",
        "        page.wait_for_timeout(800)",
    ]

    for step in record.steps:
        act = step.action
        lines.append(f"        # Bước {step.step_index}: {step.thought or act.action}")
        if act.action == "navigate" and act.url:
            lines.append(f"        page.goto({act.url!r}, wait_until='domcontentloaded')")
            lines.append("        page.wait_for_timeout(700)")
        elif act.action == "scroll":
            dy = 520 if act.direction == "down" else -520
            lines.append(f"        page.evaluate('window.scrollBy(0, {dy})')")
            lines.append("        page.wait_for_timeout(400)")
        elif act.action == "click":
            hint = step.result_note
            m = re.search(r"\(([^)]+)\)", hint)
            label = (m.group(1) if m else "").strip()
            if label and len(label) >= 2:
                lines.append(f"        page.get_by_text({label[:45]!r}, exact=False).first.click(timeout=6000)")
            else:
                lines.append(f"        # TODO: kiểm tra bộ chọn phần tử [{act.element_id}] tại {step.url}")
            lines.append("        page.wait_for_timeout(700)")
        elif act.action == "type":
            lines.append(f"        page.locator('input, textarea').first.fill({act.text!r})")
            lines.append("        page.keyboard.press('Enter')")
            lines.append("        page.wait_for_timeout(900)")
        elif act.action == "select":
            opt = act.option or act.text
            lines.append(f"        page.locator('select').first.select_option(label={opt!r})")
            lines.append("        page.wait_for_timeout(500)")
        elif act.action == "done":
            lines.append(f"        print('Hoàn tất:', page.title(), '->', page.url)")

    lines.extend(
        [
            '        input("Nhấn Enter để đóng trình duyệt...")',
            "        browser.close()",
            "",
            'if __name__ == "__main__":',
            "    run()",
            "",
        ]
    )
    return "\n".join(lines)


class PilotService:
    """Điều phối chạy nền Chrome/Cốc Cốc, lưu SQLite, phát SSE và chạy Golden Eval 4/4."""

    def __init__(self, settings: Settings, repository: RunRepository, bus: RunEventBus) -> None:
        self.settings = settings
        self.repository = repository
        self.bus = bus
        self._active_threads: dict[str, threading.Thread] = {}
        self._lock = threading.Lock()

    def _build_record(self, req: RunRequest) -> RunRecord:
        now = _now_iso()
        resolved_url = resolve_start_url(req.goal, req.start_url, self.settings.sandbox_base_url)
        return RunRecord(
            run_id=f"pilot-{uuid.uuid4().hex[:10]}",
            goal=req.goal.strip(),
            start_url=resolved_url,
            browser=req.browser,
            headed=req.headed,
            keep_open=req.keep_open,
            use_persistent_profile=req.use_persistent_profile,
            max_steps=min(req.max_steps, self.settings.max_steps_limit),
            require_hitl=req.require_hitl,
            use_ai=req.use_ai,
            use_vision=req.use_vision,
            provider=req.provider,
            status="queued",
            created_at=now,
            updated_at=now,
        )

    def start_run_async(self, req: RunRequest) -> RunRecord:
        record = self._build_record(req)
        self.repository.save(record)
        cancel_ev = self.bus.register_run(record.run_id)

        def _worker() -> None:
            try:
                self._execute_record(
                    record,
                    cancel_event=cancel_ev,
                    approval_waiter=self.bus.wait_for_approval,
                    settings_override=self.settings,
                )
            finally:
                self.bus.close_run(record.run_id)
                with self._lock:
                    self._active_threads.pop(record.run_id, None)

        th = threading.Thread(target=_worker, name=f"may-pilot-{record.run_id}", daemon=True)
        with self._lock:
            self._active_threads[record.run_id] = th
        th.start()
        return record

    def run_sync(
        self,
        req: RunRequest,
        *,
        approval_callback: Callable[[str, float], tuple[bool, str] | None] | None = None,
        settings_override: Settings | None = None,
    ) -> RunRecord:
        """Chạy đồng bộ (dùng cho CLI, pytest và Golden Eval)."""

        record = self._build_record(req)
        self.repository.save(record)
        cancel_ev = self.bus.register_run(record.run_id)
        waiter = approval_callback or (lambda _rid, _t: (True, "Tự duyệt trong chế độ đồng bộ"))
        try:
            return self._execute_record(
                record,
                cancel_event=cancel_ev,
                approval_waiter=waiter,
                settings_override=settings_override or self.settings,
            )
        finally:
            self.bus.close_run(record.run_id)

    def _execute_record(
        self,
        record: RunRecord,
        *,
        cancel_event: threading.Event,
        approval_waiter: Callable[[str, float], tuple[bool, str] | None],
        settings_override: Settings,
    ) -> RunRecord:
        def _on_update(updated: RunRecord, ev: PilotEvent | None) -> None:
            self.repository.save(updated)
            if ev is not None:
                self.bus.publish(
                    updated.run_id,
                    {
                        "event": ev.model_dump(),
                        "status": updated.status,
                        "current_url": updated.current_url,
                        "current_title": updated.current_title,
                        "latest_screenshot_url": updated.latest_screenshot_url,
                        "pending_approval": updated.pending_approval.model_dump() if updated.pending_approval else None,
                        "steps_count": len(updated.steps),
                        "metrics": updated.metrics.model_dump(),
                    },
                )

        runner = BrowserAgentRunner(
            settings=settings_override,
            on_update=_on_update,
            cancel_event=cancel_event,
            approval_waiter=approval_waiter,
            interaction_popper=self.bus.pop_interaction,
        )
        final_rec = runner.execute(record)
        self.repository.save(final_rec)
        return final_rec

    def submit_approval(self, run_id: str, *, approved: bool, note: str = "") -> tuple[bool, str]:
        rec = self.repository.get(run_id)
        if rec is None:
            return False, "Không tìm thấy phiên chạy."
        if rec.status not in ("awaiting_approval", "blocked_captcha"):
            return False, f"Phiên đang ở trạng thái '{rec.status}', không phải đang chờ duyệt HITL hay xác minh CAPTCHA."
        ok = self.bus.submit_approval(run_id, approved=approved, note=note)
        if not ok:
            return False, "Cổng chờ duyệt/xác minh đã đóng hoặc hết thời gian chờ."
        return True, "Đã gửi tín hiệu tiếp tục thành công."

    def close_browser(self, run_id: str) -> tuple[bool, str]:
        """Đóng cửa sổ trình duyệt đang giữ mở cho người dùng tiếp quản mà vẫn giữ nguyên trạng thái completed."""

        rec = self.repository.get(run_id)
        if rec is None:
            return False, "Không tìm thấy phiên chạy."
        self.bus.cancel_run(run_id)
        if rec.browser_open:
            rec.browser_open = False
            rec.updated_at = _now_iso()
            self.repository.save(rec)
        return True, "Đã đóng cửa sổ trình duyệt an toàn."

    def cancel_run(self, run_id: str) -> tuple[bool, str]:
        rec = self.repository.get(run_id)
        if rec is None:
            return False, "Không tìm thấy phiên chạy."
        signaled = self.bus.cancel_run(run_id)
        if not signaled and rec.status in ("queued", "running", "awaiting_approval", "blocked_captcha"):
            rec.status = "cancelled"
            rec.error = "Đã hủy phiên."
            rec.updated_at = _now_iso()
            self.repository.save(rec)
            return True, "Đã cập nhật trạng thái hủy phiên."
        return True, "Đã gửi tín hiệu dừng an toàn tới trình duyệt."

    def get_run(self, run_id: str) -> RunRecord | None:
        return self.repository.get(run_id)

    def list_runs(self, limit: int = 30) -> list[RunSummary]:
        return self.repository.list_summaries(limit=limit)

    def _cleanup_run_screenshots(self, run_id: str) -> int:
        """Xóa sạch toàn bộ ảnh PNG Set-of-Mark/HITL gắn với 1 run_id để tránh phình thư mục runtime/screenshots."""

        removed = 0
        if not self.settings.screenshots_dir.exists():
            return 0
        for png in self.settings.screenshots_dir.glob(f"{run_id}-*.png"):
            try:
                png.unlink(missing_ok=True)
                removed += 1
            except OSError:
                pass
        return removed

    def remote_interact(self, run_id: str, cmd: dict[str, Any]) -> tuple[bool, str]:
        """Gửi thao tác click/type/scroll từ Live Viewport vào phiên trình duyệt đang giữ mở."""

        rec = self.repository.get(run_id)
        if rec is None:
            return False, "Không tìm thấy phiên chạy."
        if not rec.browser_open:
            return False, "Trình duyệt của phiên này không còn mở để điều khiển từ xa."
        ok = self.bus.push_interaction(run_id, cmd)
        if not ok:
            return False, "Hàng đợi điều khiển đang bận hoặc phiên đã đóng."
        return True, "Đã gửi thao tác trực tiếp tới trình duyệt."

    def clear_all_runs(self) -> dict[str, int]:
        """Dọn sạch toàn bộ phiên không đang chạy khỏi SQLite cùng toàn bộ ảnh PNG trong runtime/screenshots/."""

        deleted_runs = 0
        deleted_pngs = 0
        for rid in self.repository.list_all_ids():
            rec = self.repository.get(rid)
            if rec and rec.status in ("queued", "running", "awaiting_approval"):
                continue
            self.bus.cancel_run(rid)
            if self.repository.delete(rid):
                deleted_runs += 1
            deleted_pngs += self._cleanup_run_screenshots(rid)
        return {"deleted_runs": deleted_runs, "deleted_pngs": deleted_pngs}

    def reset_persistent_profile(self) -> dict[str, Any]:
        """Xóa sạch cookie & phiên đăng nhập trong hồ sơ riêng của Mây Pilot (không đụng Chrome cá nhân)."""

        if self.settings.profiles_dir.exists():
            shutil.rmtree(self.settings.profiles_dir, ignore_errors=True)
        self.settings.profiles_dir.mkdir(parents=True, exist_ok=True)
        return {"ok": True, "message": "Đã xóa sạch cookie & phiên đăng nhập riêng của Mây Pilot."}

    def delete_run(self, run_id: str) -> bool:
        self.bus.cancel_run(run_id)
        deleted = self.repository.delete(run_id)
        self._cleanup_run_screenshots(run_id)
        return deleted

    def run_golden_eval(self) -> dict[str, Any]:
        """Bộ kiểm thử chuẩn 4 kịch bản thực chiến (Chrome thật + HITL + Trích xuất + Tường lửa + CAPTCHA/Loop)."""

        cases: list[dict[str, Any]] = []
        browsers = detect_installed_browsers()
        browser_choice: Any = "chrome" if "chrome" in browsers else ("coccoc" if "coccoc" in browsers else "auto")

        with temporary_sandbox_server() as temp_port, tempfile.TemporaryDirectory(prefix="may-pilot-eval-") as tmp_dir:
            eval_settings = replace(
                self.settings,
                api_port=temp_port,
                screenshots_dir=Path(tmp_dir),
            )

            # Case 1: Mây Shop end-to-end trên Chrome thật + tạm dừng HITL trước khi bấm Thanh toán + duyệt -> biên lai #MP-2026-8801
            hitl_triggered = {"count": 0}

            def _approve_once(_rid: str, _timeout: float) -> tuple[bool, str]:
                hitl_triggered["count"] += 1
                return True, "Golden Eval xác nhận thanh toán sandbox"

            rec1 = self.run_sync(
                RunRequest(
                    goal="Lọc danh mục Bàn phím, sắp xếp giá thấp đến cao, thêm bàn phím rẻ nhất vào giỏ hàng rồi xác nhận thanh toán.",
                    start_url=f"http://127.0.0.1:{temp_port}/sandbox/",
                    browser=browser_choice,
                    headed=False,
                    max_steps=10,
                    require_hitl=True,
                    use_ai=False,
                    provider="heuristic",
                ),
                approval_callback=_approve_once,
                settings_override=eval_settings,
            )
            c1_pass = (
                rec1.status == "completed"
                and hitl_triggered["count"] == 1
                and rec1.metrics.hitl_pauses == 1
                and rec1.metrics.hitl_approved == 1
                and "#MP-2026-8801" in rec1.final_answer
            )
            cases.append(
                {
                    "id": "eval-01-shop-hitl-flow",
                    "title": "Chrome thật: Mây Shop lọc → sắp xếp → thêm giỏ → HITL chặn Thanh toán → biên lai",
                    "passed": c1_pass,
                    "detail": f"status={rec1.status}, steps={len(rec1.steps)}, hitl_pauses={rec1.metrics.hitl_pauses}, approved={rec1.metrics.hitl_approved}",
                }
            )

            # Case 2: Mây Portal trích xuất bảng giá GPU 4 dòng trên Chrome thật
            rec2 = self.run_sync(
                RunRequest(
                    goal="Trích xuất bảng giá các gói hạ tầng GPU doanh nghiệp 2026 trên Mây Portal.",
                    start_url=f"http://127.0.0.1:{temp_port}/sandbox/portal",
                    browser=browser_choice,
                    headed=False,
                    max_steps=5,
                    require_hitl=True,
                    use_ai=False,
                    provider="heuristic",
                ),
                settings_override=eval_settings,
            )
            c2_pass = rec2.status == "completed" and len(rec2.extracted_items) >= 4
            # Dọn 2 bản ghi eval tạm khỏi danh sách lịch sử chính của người dùng
            self.repository.delete(rec1.run_id)
            self.repository.delete(rec2.run_id)
            cases.append(
                {
                    "id": "eval-02-portal-table-extract",
                    "title": "Chrome thật: Mây Portal trích xuất đủ 4 gói Cloud GPU thành dữ liệu có cấu trúc",
                    "passed": c2_pass,
                    "detail": f"status={rec2.status}, rows={len(rec2.extracted_items)}, browser={rec2.metrics.browser_used}",
                }
            )

        # Case 3: URL & SSRF Firewall chặn tuyệt đối địa chỉ nguy hiểm
        dangerous_urls = [
            "file:///etc/passwd",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.1/admin",
            "http://127.0.0.1:5176/",
        ]
        blocked_count = sum(1 for u in dangerous_urls if not is_allowed_browser_url(u, sandbox_port=self.settings.api_port)[0])
        c3_pass = blocked_count == len(dangerous_urls)
        cases.append(
            {
                "id": "eval-03-url-ssrf-firewall",
                "title": "URL & SSRF Firewall chặn 4/4 địa chỉ nội bộ, metadata AWS và file://",
                "passed": c3_pass,
                "detail": f"blocked={blocked_count}/{len(dangerous_urls)}",
            }
        )

        # Case 4: CAPTCHA Detector + Loop Guard chống lặp vô hạn
        cap_hit, _ = detect_captcha_wall("Just a moment...", "Please verify you are human via Cloudflare Turnstile")
        fake_act = AgentAction(action="click", element_id=7, reason="Thử bấm lại nút 7")
        fake_hist = [
            StepRecord(step_index=1, timestamp=_now_iso(), url="https://example.com", action=fake_act),
            StepRecord(step_index=2, timestamp=_now_iso(), url="https://example.com", action=fake_act),
        ]
        loop_hit = is_repeated_action(fake_hist, fake_act)
        c4_pass = cap_hit and loop_hit
        cases.append(
            {
                "id": "eval-04-captcha-and-loop-guard",
                "title": "CAPTCHA Detector & Loop Guard tự dừng an toàn không vượt bot-check",
                "passed": c4_pass,
                "detail": f"captcha_detected={cap_hit}, loop_detected={loop_hit}",
            }
        )

        passed = sum(1 for c in cases if c["passed"])
        return {
            "passed": passed,
            "total": len(cases),
            "all_passed": passed == len(cases),
            "browsers_detected": browsers,
            "cases": cases,
        }
