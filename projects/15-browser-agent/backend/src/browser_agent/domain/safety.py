"""3 lớp An toàn cho Browser Automation Agent: URL/SSRF Firewall, HITL Sensitive Gate, CAPTCHA & Loop Guard."""

from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlparse

from browser_agent.domain.schemas import AgentAction, DomElement, StepRecord

SENSITIVE_KEYWORDS_RE = re.compile(
    r"(?:thanh\s*toán|xác\s*nhận\s*(?:mua|đặt|đơn|thanh)|đặt\s*hàng|gửi\s*(?:đơn|yêu\s*cầu)|"
    r"nộp\s*(?:đơn|yêu\s*cầu|hồ\s*sơ)|đăng\s*nhập|xóa\s*(?:tài|đơn|hết|tất)|"
    r"checkout|pay\s*now|place\s*order|confirm\s*(?:order|payment)|submit\s*(?:order|payment|form)|"
    r"delete\s*account|sign\s*in|log\s*in)",
    re.IGNORECASE,
)

CAPTCHA_PATTERNS_RE = re.compile(
    r"(?:verify\s+you\s+are\s+human|i['’]?m\s+not\s+a\s+robot|recaptcha|hcaptcha|"
    r"cloudflare\s+turnstile|attention\s+required!\s*\|\s*cloudflare|just\s+a\s+moment\.\.\.|"
    r"bots\s+use\s+duckduckgo\s+too|unusual\s+traffic\s+from\s+your\s+computer|"
    r"challenges\.cloudflare\.com|turnstile|xác\s*(?:minh|thực)\s*(?:bạn\s*là\s*con\s*người|captcha|anti-bot)|"
    r"nhập\s*mã\s*captcha|\bcaptcha\b)",
    re.IGNORECASE,
)


def is_allowed_browser_url(
    url: str,
    *,
    sandbox_port: int = 8025,
) -> tuple[bool, str]:
    """
    Tường lửa URL/SSRF:
    - Cho phép http/https công khai và đúng Sandbox nội bộ `http://127.0.0.1:<sandbox_port>/sandbox*`.
    - Chặn tuyệt đối file://, javascript:, data:, metadata 169.254.169.254, IP LAN và các cổng localhost khác!
    """

    raw = url.strip()
    try:
        parsed = urlparse(raw)
    except ValueError:
        return False, "URL không hợp lệ."

    if parsed.scheme not in ("http", "https"):
        return False, f"Chặn giao thức không an toàn: {parsed.scheme or 'trống'}."

    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Thiếu tên miền đích."

    # Cho phép duy nhất trang Sandbox chính thức của Repo 15 trên đúng cổng sandbox_port
    if host in ("127.0.0.1", "localhost") and parsed.port == sandbox_port:
        if parsed.path == "/sandbox" or parsed.path.startswith("/sandbox/"):
            return True, "OK (Sandbox)"
        return False, f"Chỉ cho phép truy cập nhánh /sandbox trên {host}:{sandbox_port} (chặn truy cập API nội bộ)."

    blocked_hosts = {"localhost", "localhost.localdomain", "metadata.google.internal"}
    if host in blocked_hosts or host.endswith(".local") or host.endswith(".internal"):
        return False, f"Chặn máy chủ nội bộ (SSRF): {host}."

    try:
        ip_obj = ipaddress.ip_address(host)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
        ):
            return False, f"Chặn địa chỉ IP nội bộ/riêng tư (SSRF): {host}."
        return True, "OK"
    except ValueError:
        pass

    # Kiểm tra DNS để tránh DNS rebinding về IP nội bộ
    try:
        for info in socket.getaddrinfo(host, None):
            addr = info[4][0]
            ip_obj = ipaddress.ip_address(addr)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_reserved
                or ip_obj.is_multicast
                or ip_obj.is_unspecified
            ):
                return False, f"Tên miền {host} phân giải về IP nội bộ ({addr}) — chặn SSRF."
    except OSError:
        return True, "OK"

    return True, "OK"


def is_sensitive_element(el: DomElement) -> tuple[bool, str]:
    """Đánh dấu phần tử nhạy cảm cần người dùng duyệt tay (HITL) trước khi thao tác."""

    if el.input_type.lower() == "password":
        return True, "Ô nhập mật khẩu (nhạy cảm về tài khoản/bảo mật)."
    combined = f"{el.text} {el.placeholder} {el.role}".strip()
    match = SENSITIVE_KEYWORDS_RE.search(combined)
    if match:
        return True, f"Hành động nhạy cảm chứa từ khóa '{match.group(0)}' (thanh toán / gửi biểu mẫu / tài khoản)."
    return False, ""


def detect_sensitive_action(
    action: AgentAction,
    element: DomElement | None,
) -> tuple[bool, str]:
    """Kiểm tra phần tử DOM đích mà Agent sắp bấm/gõ có thuộc nhóm nhạy cảm cần duyệt HITL hay không."""

    if action.action not in ("click", "type"):
        return False, ""
    if element is not None:
        flag, reason = is_sensitive_element(element)
        if flag:
            return True, reason
    return False, ""


def detect_captcha_wall(page_title: str, visible_text: str) -> tuple[bool, str]:
    """Phát hiện trang bị chặn CAPTCHA / anti-bot để dừng ngay lập tức (tuyệt đối không bypass)."""

    sample = f"{page_title}\n{visible_text[:2500]}"
    m = CAPTCHA_PATTERNS_RE.search(sample)
    if m:
        return True, f"Phát hiện cổng xác minh chống bot / CAPTCHA ('{m.group(0)}'). Agent tự dừng để bạn thao tác trực tiếp."
    return False, ""


def is_repeated_action(
    history: list[StepRecord],
    candidate: AgentAction,
    current_url: str = "",
) -> bool:
    """Chống lặp vô hạn (Loop Guard): phát hiện lặp đúng 1 hành động trên cùng trang từ 2 lần trở lên."""

    if len(history) < 2:
        return False
    recent = history[-2:]
    if current_url and any(s.url != current_url for s in recent):
        return False
    return all(
        s.action.action == candidate.action
        and s.action.element_id == candidate.element_id
        and s.action.text.strip().lower() == candidate.text.strip().lower()
        and s.action.option.strip().lower() == candidate.option.strip().lower()
        for s in recent
    )
