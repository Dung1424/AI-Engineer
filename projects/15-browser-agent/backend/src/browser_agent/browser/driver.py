"""Trình điều khiển Playwright dùng trực tiếp Chrome / Cốc Cốc cài sẵn + Lớp phủ Set-of-Mark [1..N]."""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from browser_agent.config import detect_installed_browsers
from browser_agent.domain.safety import is_allowed_browser_url, is_sensitive_element
from browser_agent.domain.schemas import AgentAction, BrowserChoice, DomElement


def unwrap_tracking_url(url: str) -> str:
    """Giải mã link chuyển hướng trung gian của Bing (bing.com/ck/a?u=a1...), DuckDuckGo và Google về URL đích thật."""

    raw = (url or "").strip()
    if not raw.startswith(("http://", "https://")):
        return raw
    try:
        parsed = urlparse(raw)
        host = (parsed.hostname or "").lower()
        qs = parse_qs(parsed.query)

        # Bing click-tracking redirect: u=a1<base64url_encoded_target>
        if host.endswith("bing.com") and parsed.path.startswith("/ck/a"):
            u_vals = qs.get("u") or []
            if u_vals:
                token = u_vals[0]
                if token.startswith("a1"):
                    b64 = token[2:]
                    pad = "=" * ((4 - len(b64) % 4) % 4)
                    decoded = base64.urlsafe_b64decode(b64 + pad).decode("utf-8", errors="ignore").strip()
                    if decoded.startswith(("http://", "https://")):
                        return decoded

        # DuckDuckGo redirect: uddg=<encoded_url>
        if host.endswith("duckduckgo.com") and "uddg" in qs:
            target = unquote(qs["uddg"][0]).strip()
            if target.startswith(("http://", "https://")):
                return target

        # Google redirect: /url?q=<encoded_url>
        if host.endswith("google.com") and parsed.path == "/url" and "q" in qs:
            target = unquote(qs["q"][0]).strip()
            if target.startswith(("http://", "https://")):
                return target
    except Exception:
        return raw
    return raw

SOM_COLLECT_JS = """
(highlightId) => {
  const prev = document.getElementById('__may_pilot_som_layer');
  if (prev) prev.remove();

  const selectors = 'a[href], button, input, select, textarea, [role="button"]';
  const rawNodes = Array.from(document.querySelectorAll(selectors));
  const elements = [];

  const layer = document.createElement('div');
  layer.id = '__may_pilot_som_layer';
  layer.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
  document.documentElement.appendChild(layer);

  let idx = 0;
  for (const el of rawNodes) {
    if (idx >= 95) break;
    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle(el);
    if (
      rect.width < 8 || rect.height < 8 ||
      style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0' ||
      rect.bottom < 0 || rect.top > window.innerHeight ||
      rect.right < 0 || rect.left > window.innerWidth
    ) {
      continue;
    }
    idx += 1;
    el.setAttribute('data-pilot-id', String(idx));

    const tag = el.tagName.toLowerCase();
    const inputType = (el.getAttribute('type') || '').toLowerCase();
    const role = el.getAttribute('role') || '';
    const text = (el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || '').replace(/\\s+/g, ' ').trim().slice(0, 140);
    const placeholder = (el.getAttribute('placeholder') || '').trim().slice(0, 80);
    const href = tag === 'a' ? (el.href || el.getAttribute('href') || '').slice(0, 1200) : '';
    const value = (tag === 'input' || tag === 'textarea' || tag === 'select') ? String(el.value || '').slice(0, 80) : '';
    const options = tag === 'select'
      ? Array.from(el.options).map(o => (o.textContent || o.value || '').trim()).filter(Boolean).slice(0, 12)
      : [];

    const isHighlighted = highlightId && Number(highlightId) === idx;
    const box = document.createElement('div');
    box.style.cssText = `
      position: fixed;
      left: ${Math.max(0, rect.left - 2)}px;
      top: ${Math.max(0, rect.top - 2)}px;
      width: ${rect.width + 4}px;
      height: ${rect.height + 4}px;
      border: ${isHighlighted ? '3px solid #dc2626' : '1.5px solid #2563eb'};
      background: ${isHighlighted ? 'rgba(220,38,38,0.16)' : 'rgba(37,99,235,0.05)'};
      border-radius: 5px;
      box-sizing: border-box;
    `;
    const badge = document.createElement('span');
    badge.textContent = isHighlighted ? `[${idx}] CHỜ DUYỆT` : `[${idx}]`;
    badge.style.cssText = `
      position: absolute;
      top: -18px;
      left: -1px;
      background: ${isHighlighted ? '#dc2626' : '#1d4ed8'};
      color: #ffffff;
      font: 700 11px/16px -apple-system, sans-serif;
      padding: 0 5px;
      border-radius: 4px;
      white-space: nowrap;
      box-shadow: 0 2px 6px rgba(0,0,0,0.28);
    `;
    box.appendChild(badge);
    layer.appendChild(box);

    elements.push({
      element_id: idx,
      tag,
      role,
      text,
      placeholder,
      input_type: inputType,
      href,
      value,
      options,
      bbox: {
        x: Math.round(rect.left),
        y: Math.round(rect.top),
        w: Math.round(rect.width),
        h: Math.round(rect.height),
      },
    });
  }

  // Thu thập bảng dữ liệu & card nếu có để hỗ trợ trích xuất chính xác
  const tables = [];
  for (const tbl of Array.from(document.querySelectorAll('table')).slice(0, 3)) {
    const headers = Array.from(tbl.querySelectorAll('thead th, tr:first-child th')).map(th => th.innerText.trim());
    const rows = Array.from(tbl.querySelectorAll('tbody tr')).slice(0, 20).map(tr => {
      const cells = Array.from(tr.querySelectorAll('td')).map(td => td.innerText.trim());
      if (headers.length && headers.length === cells.length) {
        const obj = {};
        headers.forEach((h, i) => { obj[h] = cells[i]; });
        return obj;
      }
      return { cells };
    });
    if (rows.length) tables.push(rows);
  }

  const cards = Array.from(document.querySelectorAll('article.card, [data-product-id]')).slice(0, 12).map(card => {
    const lines = card.innerText.split('\\n').map(s => s.trim()).filter(Boolean);
    return {
      id: card.getAttribute('data-product-id') || '',
      title: lines[1] || lines[0] || '',
      category: lines[0] || '',
      price: lines.find(l => l.includes('đ') || l.includes('$')) || '',
      meta: lines.find(l => l.includes('Đánh giá') || l.includes('/5')) || '',
    };
  });

  // Trích nội dung bài viết sạch (<article>/<main>/h1 + đoạn văn chính) cho các trang báo & wiki thật
  const mainRoot = document.querySelector('article, main, .fck_detail, .detail-content, #mw-content-text') || document.body;
  const h1 = (document.querySelector('h1')?.innerText || '').replace(/\\s+/g, ' ').trim();
  const paragraphs = mainRoot
    ? Array.from(mainRoot.querySelectorAll('p'))
        .map(p => (p.innerText || '').replace(/\\s+/g, ' ').trim())
        .filter(t => t.length >= 35 && !/cookie|đăng nhập|bản quyền|copyright/i.test(t))
        .slice(0, 10)
    : [];

  // Phát hiện iframe CAPTCHA cross-origin (Cloudflare Turnstile, reCAPTCHA, hCaptcha, Bing challenge)
  const captchaHints = Array.from(document.querySelectorAll('iframe, [id*="captcha" i], [id*="turnstile" i], [class*="captcha" i], [class*="turnstile" i]'))
    .map(n => `${n.tagName}:${n.id || ''}:${n.getAttribute('title') || ''}:${n.getAttribute('src') || ''}`)
    .filter(s => /captcha|turnstile|challenge|cloudflare|arkose|funcaptcha/i.test(s))
    .slice(0, 6);

  const visibleText = (document.body ? document.body.innerText : '').replace(/\\s+/g, ' ').trim().slice(0, 4000);
  return {
    url: window.location.href,
    title: document.title || '',
    headline: h1,
    paragraphs,
    elements,
    tables,
    cards,
    captcha_hints: captchaHints,
    visible_text: visibleText,
  };
}
"""

SOM_CLEANUP_JS = """
() => {
  const prev = document.getElementById('__may_pilot_som_layer');
  if (prev) prev.remove();
}
"""


@dataclass(slots=True)
class PageObservation:
    url: str
    title: str
    headline: str = ""
    paragraphs: list[str] = field(default_factory=list)
    elements: list[DomElement] = field(default_factory=list)
    tables: list[list[dict[str, Any]]] = field(default_factory=list)
    cards: list[dict[str, Any]] = field(default_factory=list)
    captcha_hints: list[str] = field(default_factory=list)
    visible_text: str = ""
    screenshot_path: Path | None = None


class PlaywrightBrowserDriver:
    """Bọc Playwright điều khiển Chrome/Cốc Cốc có sẵn với profile tạm cô lập hoàn toàn."""

    def __init__(
        self,
        *,
        browser_choice: BrowserChoice = "chrome",
        headed: bool = False,
        sandbox_port: int = 8025,
        nav_timeout_ms: int = 15_000,
        profile_dir: Path | None = None,
    ) -> None:
        self.browser_choice = browser_choice
        self.headed = headed
        self.sandbox_port = sandbox_port
        self.nav_timeout_ms = nav_timeout_ms
        self.profile_dir = profile_dir
        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self.resolved_browser_label: str = ""

    def start(self) -> str:
        installed = detect_installed_browsers()
        self._pw = sync_playwright().start()

        launch_kwargs: dict[str, Any] = {
            "headless": not self.headed,
            "args": ["--no-first-run", "--disable-blink-features=AutomationControlled"],
        }

        if self.browser_choice == "coccoc" and "coccoc" in installed:
            launch_kwargs["executable_path"] = installed["coccoc"]
            self.resolved_browser_label = "Cốc Cốc (có sẵn)"
        elif self.browser_choice in ("chrome", "auto") and "chrome" in installed:
            launch_kwargs["channel"] = "chrome"
            self.resolved_browser_label = "Google Chrome (có sẵn)"
        elif "coccoc" in installed:
            launch_kwargs["executable_path"] = installed["coccoc"]
            self.resolved_browser_label = "Cốc Cốc (có sẵn)"
        elif "edge" in installed:
            launch_kwargs["executable_path"] = installed["edge"]
            self.resolved_browser_label = "Microsoft Edge (có sẵn)"
        else:
            self.resolved_browser_label = "Playwright Chromium"

        # Nếu người dùng bật "Lưu phiên đăng nhập" -> dùng thư mục hồ sơ riêng của Mây Pilot (tách biệt hoàn toàn Chrome cá nhân)
        if self.profile_dir is not None:
            self.profile_dir.mkdir(parents=True, exist_ok=True)
            try:
                self._context = self._pw.chromium.launch_persistent_context(
                    user_data_dir=str(self.profile_dir),
                    viewport={"width": 1280, "height": 800},
                    locale="vi-VN",
                    **launch_kwargs,
                )
                self._browser = self._context.browser
                self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
                self._page.set_default_timeout(self.nav_timeout_ms)
                self.resolved_browser_label = f"{self.resolved_browser_label} · Hồ sơ lưu đăng nhập"
                return self.resolved_browser_label
            except Exception:
                # Nếu hồ sơ đang bị phiên khác khóa -> tự hạ cấp về hồ sơ tạm sạch an toàn
                pass

        self._browser = self._pw.chromium.launch(**launch_kwargs)
        self._context = self._browser.new_context(
            viewport={"width": 1280, "height": 800},
            locale="vi-VN",
        )
        self._page = self._context.new_page()
        self._page.set_default_timeout(self.nav_timeout_ms)
        return self.resolved_browser_label

    def is_alive(self) -> bool:
        try:
            if self._context is None:
                return False
            if self._browser is not None and not self._browser.is_connected():
                return False
            pages = self._context.pages
            return bool(pages) and not all(p.is_closed() for p in pages)
        except Exception:
            return False

    def remote_interact(self, cmd: dict[str, Any], screenshot_path: Path) -> tuple[bool, str, str, str]:
        """Thực thi thao tác click/type/key/scroll từ xa ngay trên Live Viewport (kể cả khi chạy ngầm headless)."""

        act = str(cmd.get("action", ""))
        try:
            prev_pages = list(self._context.pages) if self._context else []
            if act == "click" and cmd.get("x") is not None and cmd.get("y") is not None:
                x = max(0.0, min(1280.0, float(cmd["x"])))
                y = max(0.0, min(800.0, float(cmd["y"])))
                self.page.mouse.click(x, y)
                self.page.wait_for_timeout(450)
                if self._context and len(self._context.pages) > len(prev_pages):
                    self._page = self._context.pages[-1]
                    self._page.set_default_timeout(self.nav_timeout_ms)
                note = f"Click từ xa tại ({int(x)}, {int(y)})"
            elif act == "type":
                txt = str(cmd.get("text", ""))
                if txt:
                    self.page.keyboard.type(txt, delay=18)
                if cmd.get("key"):
                    self.page.keyboard.press(str(cmd["key"]))
                self.page.wait_for_timeout(450)
                note = f"Nhập từ xa \"{txt[:40]}\""
            elif act == "key":
                k = str(cmd.get("key", "Enter"))
                self.page.keyboard.press(k)
                self.page.wait_for_timeout(450)
                note = f"Nhấn phím {k}"
            elif act == "scroll":
                dy = int(cmd.get("delta_y", 420))
                self.page.mouse.wheel(0, dy)
                self.page.wait_for_timeout(300)
                note = f"Cuộn {'xuống' if dy > 0 else 'lên'} {abs(dy)}px"
            else:
                return False, "Thao tác từ xa không hỗ trợ.", self.page.url, self.page.title()

            try:
                self.page.wait_for_load_state("domcontentloaded", timeout=3500)
            except Exception:
                pass
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=str(screenshot_path), full_page=False)
            return True, note, self.page.url, self.page.title()
        except Exception as exc:
            return False, f"Lỗi thao tác từ xa: {str(exc)[:120]}", self.page.url, ""

    def close(self) -> None:
        for obj in (self._context, self._browser, self._pw):
            if obj is not None:
                try:
                    obj.close() if hasattr(obj, "close") else obj.stop()
                except Exception:
                    pass
        self._page = None
        self._context = None
        self._browser = None
        self._pw = None

    @property
    def page(self) -> Page:
        assert self._page is not None, "Trình duyệt chưa được khởi động."
        return self._page

    def goto(self, url: str) -> tuple[bool, str]:
        ok, reason = is_allowed_browser_url(url, sandbox_port=self.sandbox_port)
        if not ok:
            return False, reason
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=self.nav_timeout_ms)
            self.page.wait_for_timeout(350)
            return True, f"Đã mở {self.page.url}"
        except Exception as exc:
            return False, f"Không tải được trang đích ({str(exc)[:140]}). Thử kết quả hoặc liên kết khác."

    def observe(
        self,
        screenshot_path: Path,
        *,
        highlight_element_id: int | None = None,
    ) -> PageObservation:
        """Gắn nhãn Set-of-Mark [1..N], chụp Live Viewport PNG và trả DOM tương tác rút gọn (tự retry khi trang đang redirect)."""

        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        raw: dict[str, Any] = {}
        last_exc: Exception | None = None

        for attempt in range(3):
            try:
                try:
                    self.page.wait_for_load_state("domcontentloaded", timeout=5000)
                except Exception:
                    pass
                raw = self.page.evaluate(SOM_COLLECT_JS, highlight_element_id)
                self.page.screenshot(path=str(screenshot_path), full_page=False)
                try:
                    self.page.evaluate(SOM_CLEANUP_JS)
                except Exception:
                    pass
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
                msg = str(exc).lower()
                if attempt < 2 and any(
                    k in msg
                    for k in ("execution context was destroyed", "navigation", "cannot find context", "frame was detached")
                ):
                    try:
                        self.page.wait_for_timeout(700)
                        self.page.wait_for_load_state("domcontentloaded", timeout=6000)
                    except Exception:
                        pass
                    continue
                raise

        if last_exc is not None:
            raise last_exc

        elements: list[DomElement] = []
        for item in raw.get("elements", []):
            if item.get("href"):
                item["href"] = unwrap_tracking_url(str(item["href"]))
            el = DomElement(**item)
            sens, _ = is_sensitive_element(el)
            el.is_sensitive = sens
            elements.append(el)

        return PageObservation(
            url=str(raw.get("url", self.page.url)),
            title=str(raw.get("title", "")),
            headline=str(raw.get("headline", "")),
            paragraphs=[str(p) for p in raw.get("paragraphs", [])],
            elements=elements,
            tables=list(raw.get("tables", [])),
            cards=list(raw.get("cards", [])),
            captcha_hints=[str(h) for h in raw.get("captcha_hints", [])],
            visible_text=str(raw.get("visible_text", "")),
            screenshot_path=screenshot_path,
        )

    def execute_action(self, action: AgentAction, elements: list[DomElement]) -> tuple[bool, str]:
        """Thực thi đúng 1 hành động có cấu trúc lên phần tử [element_id] của trang thật."""

        if action.action == "navigate":
            return self.goto(action.url)

        if action.action == "scroll":
            delta = 520 if action.direction == "down" else -520
            self.page.evaluate(f"window.scrollBy(0, {delta})")
            self.page.wait_for_timeout(250)
            return True, f"Đã cuộn trang {'xuống' if delta > 0 else 'lên'} {abs(delta)}px."

        if action.action in ("extract", "done"):
            return True, action.final_answer or "Hoàn tất thu thập dữ liệu."

        if action.element_id is None:
            return False, f"Hành động '{action.action}' thiếu element_id."

        locator = self.page.locator(f'[data-pilot-id="{action.element_id}"]').first
        if locator.count() == 0:
            return False, f"Không tìm thấy phần tử [{action.element_id}] trên DOM hiện tại."

        el_meta = next((e for e in elements if e.element_id == action.element_id), None)

        if action.action == "click":
            if el_meta and el_meta.href and el_meta.href.startswith("http"):
                ok, reason = is_allowed_browser_url(el_meta.href, sandbox_port=self.sandbox_port)
                if not ok:
                    return False, reason
            # Xử lý link mở tab mới (target=_blank như kết quả Bing) hoặc redirect -> bám theo tab mới an toàn, không làm sập phiên
            if el_meta and el_meta.tag == "a" and el_meta.href.startswith("http"):
                prev_url = self.page.url
                prev_pages = list(self._context.pages) if self._context else []
                try:
                    locator.click(timeout=4500)
                    self.page.wait_for_timeout(700)
                    try:
                        self.page.wait_for_load_state("domcontentloaded", timeout=5000)
                    except Exception:
                        pass
                except Exception:
                    pass

                # Nếu bấm sinh ra tab mới -> chuyển quyền điều khiển sang tab mới luôn!
                if self._context and len(self._context.pages) > len(prev_pages):
                    new_page = self._context.pages[-1]
                    try:
                        new_page.wait_for_load_state("domcontentloaded", timeout=6000)
                    except Exception:
                        pass
                    self._page = new_page
                    self._page.set_default_timeout(self.nav_timeout_ms)
                elif self.page.url == prev_url and el_meta.href.rstrip("/") != prev_url.rstrip("/"):
                    try:
                        self.page.goto(el_meta.href, wait_until="domcontentloaded", timeout=self.nav_timeout_ms)
                    except Exception as exc:
                        return False, f"Liên kết bị gián đoạn hoặc chuyển hướng chặn ({str(exc)[:120]}). Hãy chọn kết quả khác."
            else:
                try:
                    locator.click(timeout=6000)
                    try:
                        self.page.wait_for_load_state("domcontentloaded", timeout=4000)
                    except Exception:
                        pass
                except Exception as exc:
                    return False, f"Không bấm được phần tử [{action.element_id}] ({str(exc)[:120]})."
            self.page.wait_for_timeout(850 if self.headed else 350)
            return True, f"Đã bấm phần tử [{action.element_id}] ({el_meta.text[:60] if el_meta else ''})."

        if action.action == "type":
            try:
                locator.fill(action.text, timeout=6000)
                # Nếu là ô tìm kiếm sản phẩm (không phải ô autocomplete điểm đến như Booking), tự bấm Enter để SPA tải kết quả ngay
                hint_txt = f"{el_meta.input_type} {el_meta.placeholder} {el_meta.text}".lower() if el_meta else ""
                is_destination_autocomplete = any(k in hint_txt for k in ("đến đâu", "điểm đến", "where are you going"))
                if not is_destination_autocomplete and any(k in hint_txt for k in ("search", "tìm kiếm", "nhập tên")):
                    locator.press("Enter", timeout=3000)
                    try:
                        self.page.wait_for_load_state("domcontentloaded", timeout=5000)
                    except Exception:
                        pass
                    self.page.wait_for_timeout(1100)
                    return True, f"Đã nhập \"{action.text}\" vào ô [{action.element_id}] và bấm Enter tìm kiếm."
            except Exception as exc:
                return False, f"Không nhập được vào ô [{action.element_id}] ({str(exc)[:120]})."
            self.page.wait_for_timeout(300)
            return True, f"Đã nhập \"{action.text}\" vào ô [{action.element_id}]."

        if action.action == "select":
            opt = action.option or action.text
            try:
                locator.select_option(label=opt, timeout=5000)
            except Exception:
                locator.select_option(value=opt, timeout=5000)
            self.page.wait_for_timeout(300)
            return True, f"Đã chọn '{opt}' tại danh sách [{action.element_id}]."

        return False, f"Hành động không hỗ trợ: {action.action}"
