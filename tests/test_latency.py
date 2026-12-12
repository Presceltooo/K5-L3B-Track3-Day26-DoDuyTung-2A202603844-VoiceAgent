from __future__ import annotations

import pytest

from voice_agent.latency import (
    TurnLatencyTracker,
    extract_latencies,
    summarize_latencies,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def test_tracker_ignores_bot_started_before_user_stops():
    tracker = TurnLatencyTracker()
    assert tracker.on_bot_started(now=10.0) is None


def test_tracker_measures_single_and_multiple_turns():
    tracker = TurnLatencyTracker()
    tracker.on_user_stopped(now=10.0)
    assert tracker.on_bot_started(now=11.25) == pytest.approx(1.25)
    assert tracker.on_bot_started(now=12.0) is None
    tracker.on_user_stopped(now=20.0)
    assert tracker.on_bot_started(now=20.8) == pytest.approx(0.8)


def test_tracker_uses_latest_user_stopped_when_repeated():
    tracker = TurnLatencyTracker()
    tracker.on_user_stopped(now=10.0)
    tracker.on_user_stopped(now=11.5)
    assert tracker.on_bot_started(now=12.0) == pytest.approx(0.5)


def test_transcript_write_event_and_extract_latencies(tmp_path):
    log = TranscriptLogger("s1", log_dir=tmp_path)
    log.write("user", "bao hanh may thang")
    log.write_event("turn_latency", latency_s=1.2, user_stopped_ts=100.0, bot_started_ts=101.2)
    log.write("assistant", "12 thang")
    log.write_event("turn_latency", latency_s=0.9, user_stopped_ts=110.0, bot_started_ts=110.9)

    rows = read_transcript(log.path)
    assert len(rows) == 4
    assert extract_latencies([log.path]) == [1.2, 0.9]


def test_summarize_latencies_computes_mean_p50_p90():
    summary = summarize_latencies([0.5, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 3.0])
    assert summary.count == 10
    assert summary.mean_s == pytest.approx(1.55)
    assert summary.p50_s == pytest.approx(1.5)
    assert summary.p90_s == pytest.approx(2.28, abs=0.05)
    assert summary.min_s == 0.5
    assert summary.max_s == 3.0


def test_summarize_latencies_empty_raises():
    with pytest.raises(ValueError):
        summarize_latencies([])


async def test_latency_observer_deduplicates_frames_and_logs(tmp_path):
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import FramePushed

    from voice_agent.latency import build_latency_observer

    log = TranscriptLogger("obs1", log_dir=tmp_path)
    obs = build_latency_observer(log)

    user_frame = UserStoppedSpeakingFrame()
    bot_frame = BotStartedSpeakingFrame()
    for _ in range(2):
        await obs.on_push_frame(
            FramePushed(
                source=None,
                destination=None,
                frame=user_frame,
                direction=None,
                timestamp=0,
            )
        )
    for _ in range(2):
        await obs.on_push_frame(
            FramePushed(
                source=None,
                destination=None,
                frame=bot_frame,
                direction=None,
                timestamp=0,
            )
        )

    latencies = extract_latencies([log.path])
    assert len(latencies) == 1
    assert latencies[0] >= 0.0


def test_cli_latency_prints_mean_and_p90(tmp_path, capsys):
    from voice_agent.cli import main

    log = TranscriptLogger("cli1", log_dir=tmp_path)
    log.write_event("turn_latency", latency_s=1.0)
    log.write_event("turn_latency", latency_s=2.0)

    rc = main(["latency", str(log.path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "1.500s" in out
    assert "p90" in out.lower()


def test_cli_latency_returns_nonzero_when_no_data(tmp_path, capsys):
    from voice_agent.cli import main

    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    assert main(["latency", str(empty)]) == 1
