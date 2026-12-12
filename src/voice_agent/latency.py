"""Đo độ trễ lượt hội thoại (UserStoppedSpeaking → BotStartedSpeaking).

Tách logic tính toán và đọc JSONL thuần Python để unit test nhanh không cần mạng,
và dựng Pipecat BaseObserver khi chạy bot thật.
"""

from __future__ import annotations

import json
import math
import time
from collections import deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from .transcript import TranscriptLogger

TURN_LATENCY_EVENT = "turn_latency"


@dataclass(frozen=True)
class LatencySummary:
    count: int
    mean_s: float
    p50_s: float
    p90_s: float
    min_s: float
    max_s: float


class TurnLatencyTracker:
    """Theo dõi mốc kết thúc lượt nói của user và thời điểm bot bắt đầu phát tiếng."""

    def __init__(self) -> None:
        self._user_stopped_ts: float | None = None

    @property
    def last_user_stopped_ts(self) -> float | None:
        return self._user_stopped_ts

    def on_user_stopped(self, now: float | None = None) -> float:
        ts = time.monotonic() if now is None else now
        self._user_stopped_ts = ts
        return ts

    def on_bot_started(self, now: float | None = None) -> float | None:
        if self._user_stopped_ts is None:
            return None
        ts = time.monotonic() if now is None else now
        latency = max(0.0, ts - self._user_stopped_ts)
        self._user_stopped_ts = None
        return round(latency, 3)


def percentile(sorted_values: Sequence[float], pct: float) -> float:
    """Tính phân vị nội suy tuyến tính trên danh sách đã sắp xếp tăng dần."""
    if not sorted_values:
        raise ValueError("Danh sách latency rỗng")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(sorted_values[lo])
    frac = rank - lo
    return float(sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo]))


def summarize_latencies(values: Sequence[float]) -> LatencySummary:
    """Tổng hợp count, mean, p50, p90, min, max (đơn vị: giây)."""
    if not values:
        raise ValueError("Không có số liệu latency để tổng hợp")
    ordered = sorted(float(v) for v in values)
    return LatencySummary(
        count=len(ordered),
        mean_s=round(sum(ordered) / len(ordered), 3),
        p50_s=round(percentile(ordered, 50), 3),
        p90_s=round(percentile(ordered, 90), 3),
        min_s=round(ordered[0], 3),
        max_s=round(ordered[-1], 3),
    )


def extract_latencies(paths: Iterable[Path]) -> list[float]:
    """Đọc mọi bản ghi ``event == 'turn_latency'`` hợp lệ từ các file transcript JSONL."""
    latencies: list[float] = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("event") != TURN_LATENCY_EVENT:
                continue
            raw = row.get("latency_s")
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                latencies.append(float(raw))
    return latencies


def build_latency_observer(transcript: TranscriptLogger):
    """Tạo Pipecat BaseObserver ghi độ trễ từng lượt vào ``transcript``."""
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    class LatencyObserver(BaseObserver):
        def __init__(self) -> None:
            super().__init__()
            self._tracker = TurnLatencyTracker()
            # Một frame đi qua nhiều processor trong pipeline -> chống xử lý lặp theo frame.id.
            self._seen_ids: set[int] = set()
            self._seen_order: deque[int] = deque(maxlen=512)
            self._last_user_wall_ts: float | None = None

        def _mark_seen(self, frame_id: int) -> bool:
            if frame_id in self._seen_ids:
                return False
            if len(self._seen_order) == self._seen_order.maxlen:
                self._seen_ids.discard(self._seen_order[0])
            self._seen_order.append(frame_id)
            self._seen_ids.add(frame_id)
            return True

        async def on_push_frame(self, data: FramePushed) -> None:
            frame = data.frame
            if not isinstance(frame, (UserStoppedSpeakingFrame, BotStartedSpeakingFrame)):
                return
            if not self._mark_seen(frame.id):
                return
            if isinstance(frame, UserStoppedSpeakingFrame):
                self._tracker.on_user_stopped()
                self._last_user_wall_ts = round(time.time(), 3)
                return
            latency_s = self._tracker.on_bot_started()
            if latency_s is not None:
                transcript.write_event(
                    TURN_LATENCY_EVENT,
                    user_stopped_ts=self._last_user_wall_ts,
                    bot_started_ts=round(time.time(), 3),
                    latency_s=latency_s,
                )

    return LatencyObserver()
