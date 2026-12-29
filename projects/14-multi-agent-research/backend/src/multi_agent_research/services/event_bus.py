"""Pub/Sub Event Bus cho SSE Live War Room & cờ hủy phiên an toàn giữa các luồng."""

from __future__ import annotations

import queue
import threading
from typing import Any


class RunEventBus:
    """Quản lý hàng đợi SSE theo từng run_id và cơ chế hủy phiên an toàn."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[queue.Queue[dict[str, Any] | None]]] = {}
        self._cancel_events: dict[str, threading.Event] = {}

    def register_run(self, run_id: str) -> threading.Event:
        with self._lock:
            ev = threading.Event()
            self._cancel_events[run_id] = ev
            self._subscribers.setdefault(run_id, [])
            return ev

    def request_cancel(self, run_id: str) -> bool:
        with self._lock:
            ev = self._cancel_events.get(run_id)
            if ev is None:
                return False
            ev.set()
            return True

    def is_cancelled(self, run_id: str) -> bool:
        with self._lock:
            ev = self._cancel_events.get(run_id)
            return bool(ev and ev.is_set())

    def subscribe(self, run_id: str) -> queue.Queue[dict[str, Any] | None]:
        q: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=256)
        with self._lock:
            self._subscribers.setdefault(run_id, []).append(q)
        return q

    def unsubscribe(self, run_id: str, q: queue.Queue[dict[str, Any] | None]) -> None:
        with self._lock:
            subs = self._subscribers.get(run_id, [])
            if q in subs:
                subs.remove(q)

    def publish(self, run_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            subs = list(self._subscribers.get(run_id, []))
        for q in subs:
            try:
                q.put_nowait(payload)
            except queue.Full:
                pass

    def close_run(self, run_id: str) -> None:
        with self._lock:
            subs = list(self._subscribers.get(run_id, []))
        for q in subs:
            try:
                q.put_nowait(None)
            except queue.Full:
                pass
