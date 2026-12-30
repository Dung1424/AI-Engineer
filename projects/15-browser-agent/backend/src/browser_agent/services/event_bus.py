"""Kênh phát sự kiện SSE (Pub/Sub), quản lý hủy phiên và cổng đồng bộ duyệt HITL an toàn luồng."""

from __future__ import annotations

import asyncio
import queue
import threading
from dataclasses import dataclass
from typing import Any


@dataclass
class _ApprovalSlot:
    event: threading.Event
    decision: tuple[bool, str] | None = None


class RunEventBus:
    """Quản lý subscriber SSE, cờ cancel_event, cổng đồng bộ duyệt HITL và hàng đợi điều khiển từ xa."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any] | None]]]] = {}
        self._cancels: dict[str, threading.Event] = {}
        self._approvals: dict[str, _ApprovalSlot] = {}
        self._interactions: dict[str, queue.Queue[dict[str, Any]]] = {}

    def register_run(self, run_id: str) -> threading.Event:
        with self._lock:
            ev = threading.Event()
            self._cancels[run_id] = ev
            self._interactions[run_id] = queue.Queue(maxsize=64)
            return ev

    def push_interaction(self, run_id: str, cmd: dict[str, Any]) -> bool:
        """Đẩy thao tác click/type/scroll từ Live Viewport vào phiên trình duyệt đang giữ mở."""

        with self._lock:
            q = self._interactions.get(run_id)
        if q is None:
            return False
        try:
            q.put_nowait(cmd)
            return True
        except queue.Full:
            return False

    def pop_interaction(self, run_id: str, timeout: float = 0.25) -> dict[str, Any] | None:
        with self._lock:
            q = self._interactions.get(run_id)
        if q is None:
            return None
        try:
            return q.get(timeout=timeout)
        except queue.Empty:
            return None

    def cancel_run(self, run_id: str) -> bool:
        with self._lock:
            ev = self._cancels.get(run_id)
            slot = self._approvals.get(run_id)
            if ev is not None:
                ev.set()
            if slot is not None:
                slot.decision = None
                slot.event.set()
            return ev is not None

    def wait_for_approval(self, run_id: str, timeout_seconds: float = 300.0) -> tuple[bool, str] | None:
        """Tạm dừng luồng Playwright chờ người dùng bấm Duyệt hoặc Từ chối từ API/UI."""

        with self._lock:
            slot = _ApprovalSlot(event=threading.Event())
            self._approvals[run_id] = slot
            cancel_ev = self._cancels.get(run_id)

        # Kiểm tra nếu đã hủy ngay trước khi chờ
        if cancel_ev is not None and cancel_ev.is_set():
            self._clear_approval(run_id)
            return None

        signaled = slot.event.wait(timeout=timeout_seconds)
        self._clear_approval(run_id)
        if not signaled:
            return None
        return slot.decision

    def submit_approval(self, run_id: str, *, approved: bool, note: str = "") -> bool:
        """Gửi quyết định HITL từ endpoint FastAPI vào luồng Playwright đang tạm dừng."""

        with self._lock:
            slot = self._approvals.get(run_id)
            if slot is None:
                return False
            slot.decision = (approved, note)
            slot.event.set()
            return True

    def _clear_approval(self, run_id: str) -> None:
        with self._lock:
            self._approvals.pop(run_id, None)

    def subscribe(self, run_id: str, loop: asyncio.AbstractEventLoop) -> asyncio.Queue[dict[str, Any] | None]:
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue(maxsize=256)
        with self._lock:
            self._subscribers.setdefault(run_id, []).append((loop, queue))
        return queue

    def unsubscribe(self, run_id: str, queue: asyncio.Queue[dict[str, Any] | None]) -> None:
        with self._lock:
            subs = self._subscribers.get(run_id)
            if not subs:
                return
            self._subscribers[run_id] = [(lp, q) for lp, q in subs if q is not queue]
            if not self._subscribers[run_id]:
                self._subscribers.pop(run_id, None)

    def publish(self, run_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            subs = list(self._subscribers.get(run_id, []))
        for loop, queue in subs:
            if loop.is_closed():
                continue

            def _push(q: asyncio.Queue[dict[str, Any] | None] = queue, item: dict[str, Any] = payload) -> None:
                if q.full():
                    try:
                        q.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                q.put_nowait(item)

            try:
                loop.call_soon_threadsafe(_push)
            except RuntimeError:
                pass

    def close_run(self, run_id: str) -> None:
        with self._lock:
            subs = list(self._subscribers.get(run_id, []))
            self._cancels.pop(run_id, None)
            self._approvals.pop(run_id, None)
            self._interactions.pop(run_id, None)
        for loop, queue in subs:
            if loop.is_closed():
                continue
            try:
                loop.call_soon_threadsafe(queue.put_nowait, None)
            except RuntimeError:
                pass
