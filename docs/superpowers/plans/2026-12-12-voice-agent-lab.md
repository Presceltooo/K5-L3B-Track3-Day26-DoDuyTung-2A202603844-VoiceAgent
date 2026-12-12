# Day 26 Voice Agent Lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hoàn thiện bài lab cá nhân Day 26 Voice Agent (Đỗ Duy Tùng — `2A202603844`, `L3B`) với domain CSKH & bảo hành công nghệ **TechCare**, bộ đánh giá ≥ 90%, bài nâng cao C (đo latency tự động + CLI `voice-agent latency`), và quy trình đo đạc thực tế CP4–CP5 bằng Gemini + Deepgram + Cartesia.

**Architecture:** Giữ nguyên pipeline cascade Pipecat (`WebRTC → Silero VAD → Deepgram STT → Gemini LLM via OpenAI-compatible endpoint (+ search_knowledge) → Cartesia TTS → WebRTC`) để không cần thêm dependency mới. Bổ sung `TurnLatencyTracker` thuần Python + `LatencyObserver` gắn vào `PipelineWorker` để ghi `turn_latency` vào `logs/transcript-*.jsonl`, và subcommand `voice-agent latency` tính mean/p50/p90.

**Tech Stack:** Python 3.11–3.14, Pipecat (`pipecat-ai[openai,anthropic,deepgram,cartesia,runner,silero,webrtc]`), `python-dotenv`, `pytest`, `ruff`.

**Spec:** `docs/superpowers/specs/2026-12-12-voice-agent-lab-design.md`

## Global Constraints

- Không thêm, xoá hoặc nâng cấp dependency trong `pyproject.toml`.
- Không sửa `.env.example` (giữ nguyên `OPENAI_API_KEY=sk-replace_me`).
- Không commit `.env`, API key, file log, file ghi âm hoặc video.
- Không điền `TEAM.md` (bài cá nhân).
- Mọi số liệu latency, transcript và kết quả đánh giá trong `ARCHITECTURE.md` và `docs/EVALUATION.md` phải đo thật từ `logs/transcript-*.jsonl`.
- Mọi thay đổi phải pass `ruff check .` (line-length 100, rules `E, F, I, UP, B, SIM`) và `pytest -q`.

## Review Focus

- `BotStartedSpeakingFrame` xuất hiện khi bot tự đọc câu chào (`greeting`) trước khi user nói câu nào → `TurnLatencyTracker.on_bot_started()` phải bỏ qua (trả `None`), không ghi latency rác.
- Cùng một frame (`frame.id`) đi qua nhiều processor trong pipeline Pipecat → `LatencyObserver` phải chống ghi trùng theo `frame.id`.
- Người dùng nói ngập ngừng tạo 2 lần `UserStoppedSpeakingFrame` trước khi bot kịp trả lời → ghi đè mốc `user_stopped_ts` mới nhất để latency không bị cộng dồn sai.
- File transcript JSONL trộn lẫn dòng hội thoại (`role: user/assistant`), dòng `event: turn_latency`, hoặc file không có dòng latency nào → `extract_latencies()` lọc an toàn và `voice-agent latency` in thông báo rõ ràng + trả exit code 1 khi rỗng.
- Câu hỏi eval viết không dấu, văn nói, đồng nghĩa hoặc ngoài phạm vi (`expect: null`) → `knowledge/faq.md` và `eval/questions.json` phải đạt ≥ 90% accuracy trên `KB_MIN_SCORE=0.2` mặc định để `voice-agent eval` và CI luôn pass offline.

---

## File Structure

- Modify: `knowledge/faq.md` — 18 mục FAQ domain CSKH & bảo hành **TechCare** (laptop/điện thoại).
- Modify: `eval/questions.json` — 20 câu hỏi (15 trong phạm vi + 5 ngoài phạm vi).
- Modify: `src/voice_agent/transcript.py` — thêm `TranscriptLogger.write_event(event, **extra)`.
- Create: `src/voice_agent/latency.py` — `TurnLatencyTracker`, `LatencySummary`, `extract_latencies`, `summarize_latencies`, `LatencyObserver`.
- Modify: `src/voice_agent/bot.py` — gắn `LatencyObserver(transcript)` vào `PipelineWorker`.
- Modify: `src/voice_agent/cli.py` — thêm subcommand `voice-agent latency <paths...>`.
- Create: `tests/test_latency.py` — unit test cho tracker, observer, JSONL extraction, p90 stats và CLI `latency`.
- Modify (Pha 2 — sau khi đo thật): `ARCHITECTURE.md`, `docs/EVALUATION.md`, `report/README.md`.

---

### Task 1: TechCare Knowledge Base & Evaluation Set (CP2 + CP3)

**Files:**
- Modify: `knowledge/faq.md`
- Modify: `eval/questions.json`
- Test: `tests/test_knowledge.py`, `tests/test_evaluation.py`

**Interfaces:**
- Consumes: `KnowledgeBase.from_file(Path)` (`src/voice_agent/knowledge.py`), `load_cases(Path)` & `run_eval(kb, cfg, cases)` (`src/voice_agent/evaluation.py`).
- Produces: `knowledge/faq.md` (18 `## ` headings), `eval/questions.json` (20 cases: 15 in-scope matching exact headings + 5 `expect: null`).

- [ ] **Step 1: Thay nội dung `knowledge/faq.md` bằng 18 mục TechCare**

Viết 18 mục theo đúng định dạng `# Tiêu đề` và `## Câu hỏi?` + câu trả lời 2–4 câu ngắn gọn (không dùng bảng/markdown phức tạp, heading chứa từ khoá tự nhiên) cho 18 chủ đề đã chốt trong spec mục 5.1.

- [ ] **Step 2: Viết lại `eval/questions.json` với 20 câu hỏi**

Gồm 15 câu trong phạm vi (diễn đạt văn nói, từ đồng nghĩa, một số câu không dấu, `expect` khớp chính xác 100% heading trong `knowledge/faq.md`) và 5 câu ngoài phạm vi (`"expect": null`).

- [ ] **Step 3: Chạy kiểm tra offline KB & Eval**

Run:
```bash
pytest tests/test_knowledge.py tests/test_evaluation.py -v
voice-agent eval
```
Expected: `pytest` PASS; `voice-agent eval` in `Retrieval accuracy: >= 90%` (tối thiểu 18/20) và exit code 0. Nếu có câu sai/score sát ngưỡng 0.2, chỉnh lại từ khoá ở heading trong `knowledge/faq.md` (không làm giảm tính tự nhiên của câu hỏi eval).

- [ ] **Step 4: Commit**

```bash
git add knowledge/faq.md eval/questions.json
git commit -m "feat: add TechCare knowledge base (18 entries) and 20-case eval set"
```

---

### Task 2: Transcript Event Logging & Turn Latency Core (`transcript.py`, `latency.py`)

**Files:**
- Modify: `src/voice_agent/transcript.py:14-37`
- Create: `src/voice_agent/latency.py`
- Test: `tests/test_latency.py`

**Interfaces:**
- Consumes: `TranscriptLogger` (`src/voice_agent/transcript.py`).
- Produces:
  - `TranscriptLogger.write_event(self, event: str, **extra: object) -> None`
  - `TurnLatencyTracker`: `on_user_stopped(now: float | None = None) -> float`, `on_bot_started(now: float | None = None) -> float | None`
  - `LatencySummary(count: int, mean_s: float, p50_s: float, p90_s: float, min_s: float, max_s: float)`
  - `extract_latencies(paths: Iterable[Path]) -> list[float]`
  - `summarize_latencies(values: Sequence[float]) -> LatencySummary`
  - `LatencyObserver(transcript: TranscriptLogger)` (Pipecat `BaseObserver`)

- [ ] **Step 1: Write failing tests in `tests/test_latency.py`**

```python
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
    assert tracker.on_bot_started(now=12.0) is None  # không đo lặp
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_latency.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'voice_agent.latency'`).

- [ ] **Step 3: Add `write_event` to `src/voice_agent/transcript.py`**

Implement `TranscriptLogger.write_event(self, event: str, **extra: object) -> None` appending JSONL `{"ts": round(time.time(), 3), "session": self.session_id, "event": event, **extra}` without altering `write()`.

- [ ] **Step 4: Implement `src/voice_agent/latency.py`**

Implement:
- `TurnLatencyTracker` (uses `time.monotonic()` when `now is None`, clamps negative delta to `0.0`, rounds to 3 decimals).
- `LatencySummary` frozen dataclass (`count`, `mean_s`, `p50_s`, `p90_s`, `min_s`, `max_s`).
- `percentile(sorted_values: Sequence[float], pct: float) -> float` (linear interpolation on sorted list).
- `summarize_latencies(values: Sequence[float]) -> LatencySummary` (raises `ValueError` if empty).
- `extract_latencies(paths: Iterable[Path]) -> list[float]` (skips non-`turn_latency` rows and invalid values).
- `build_latency_observer(transcript: TranscriptLogger)` / `LatencyObserver`: lazily imports `pipecat.observers.base_observer.BaseObserver`, `FramePushed`, `UserStoppedSpeakingFrame`, `BotStartedSpeakingFrame` (keeping `latency.py` importable fast without Pipecat overhead until observer is constructed), deduplicates by `frame.id` (bounded set), and writes `turn_latency` events to `transcript.write_event(...)`.

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/test_latency.py tests/test_release_safety.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/voice_agent/transcript.py src/voice_agent/latency.py tests/test_latency.py
git commit -m "feat: add turn latency tracker, observer, and JSONL event logging"
```

---

### Task 3: Wire `LatencyObserver` in `bot.py` & Add `voice-agent latency` CLI

**Files:**
- Modify: `src/voice_agent/bot.py:60-80`
- Modify: `src/voice_agent/cli.py:190-230`
- Modify: `tests/test_latency.py`

**Interfaces:**
- Consumes: `build_latency_observer(transcript)` (or `LatencyObserver`), `extract_latencies(paths)`, `summarize_latencies(values)` from `src/voice_agent/latency.py`.
- Produces: CLI subcommand `voice-agent latency <paths...>` (prints count, mean, p50, p90, min, max; exit 0 on data, exit 1 on empty/missing).

- [ ] **Step 1: Verify `PipelineWorker` observers parameter in installed Pipecat**

Run:
```bash
python -c "import inspect; from pipecat.pipeline.worker import PipelineWorker; print(inspect.signature(PipelineWorker.__init__))"
```
Expected: Confirms `observers` parameter name and type on `PipelineWorker` (or `PipelineTask` if wrapped).

- [ ] **Step 2: Add failing tests for `LatencyObserver` frame deduplication and `voice-agent latency` CLI in `tests/test_latency.py`**

```python
async def test_latency_observer_deduplicates_frames_and_logs(tmp_path):
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import FramePushed

    from voice_agent.latency import build_latency_observer

    log = TranscriptLogger("obs1", log_dir=tmp_path)
    obs = build_latency_observer(log)

    user_frame = UserStoppedSpeakingFrame()
    bot_frame = BotStartedSpeakingFrame()
    for _ in range(2):  # cùng frame đi qua 2 processor
        await obs.on_push_frame(FramePushed(source=None, destination=None, frame=user_frame, direction=None, timestamp=0))
    for _ in range(2):
        await obs.on_push_frame(FramePushed(source=None, destination=None, frame=bot_frame, direction=None, timestamp=0))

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
    assert "mean" in out.lower() or "trung bình" in out.lower()
    assert "p90" in out.lower()


def test_cli_latency_returns_nonzero_when_no_data(tmp_path, capsys):
    from voice_agent.cli import main

    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    assert main(["latency", str(empty)]) == 1
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `pytest tests/test_latency.py -v`
Expected: FAIL on new CLI/observer tests.

- [ ] **Step 4: Wire `build_latency_observer(transcript)` in `src/voice_agent/bot.py` and add `cmd_latency` in `src/voice_agent/cli.py`**

- In `src/voice_agent/bot.py`: pass `observers=[build_latency_observer(transcript)]` to `PipelineWorker`.
- In `src/voice_agent/cli.py`: add `cmd_latency(args)` and subparser `latency` accepting `paths` (`nargs="+"`, expanding globs if passed literally on Windows/shell), printing turn count, mean, p50, p90, min, max in seconds.

- [ ] **Step 5: Run full test suite & linter**

Run:
```bash
ruff check .
pytest -q
voice-agent eval
```
Expected: `ruff check .` 0 errors, `pytest -q` all green, `voice-agent eval` ≥ 90%.

- [ ] **Step 6: Commit**

```bash
git add src/voice_agent/bot.py src/voice_agent/cli.py tests/test_latency.py
git commit -m "feat: attach latency observer to pipeline and add voice-agent latency CLI"
```

---

### Task 4: Phase 2 — External Setup, Live Voice Tuning (CP4), Voice Eval (CP5) & Demo Video (User Actions)

**Files:**
- Local only (NOT committed): `.env`, `logs/transcript-*.jsonl`

- [ ] **Step 1: Hướng dẫn người dùng chuẩn bị `.env` và kiểm tra kết nối**
  - Lấy `GEMINI_API_KEY` (Google AI Studio), `DEEPGRAM_API_KEY` (Deepgram Console — free credit), `CARTESIA_API_KEY` + 1 `TTS_VOICE` UUID tiếng Việt (Cartesia Playground).
  - Copy `.env.example` → `.env`, điền cấu hình TechCare + 3 API key.
  - Chạy `voice-agent check --online` xác nhận cả 3 provider báo `✓ key hợp lệ`.
- [ ] **Step 2: Đo CP4 — 4 cấu hình tuning (hỏi cùng ≥ 5 câu thật mỗi cấu hình)**
  - #0 Baseline (`VAD_STOP_SECS=0.2`, `LLM_MODEL=gemini-2.5-flash`, `LLM_MAX_TOKENS=300`, `KB_MIN_SCORE=0.2`)
  - #1 `VAD_STOP_SECS=0.6`
  - #2 `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=150`
  - #3 `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=150`, `LLM_MODEL=gemini-2.5-flash-lite` (hoặc `KB_MIN_SCORE=0.25`)
  - Chạy `voice-agent latency logs/transcript-<session>.jsonl` sau mỗi phiên để lấy latency TB & p90 chính xác.
- [ ] **Step 3: Đo CP5 — Hỏi thật đủ 20 câu trong `eval/questions.json` trên cấu hình chốt**
  - Lưu file `logs/transcript-<session>.jsonl` của phiên đánh giá và chạy `voice-agent latency` trên file đó.
- [ ] **Step 4: Quay video demo 1–2 phút & upload Google Drive**
  - Gồm đủ 3 tình huống: (1) câu trả lời đúng theo tài liệu TechCare, (2) câu ngoài phạm vi bị từ chối lịch sự, (3) ngắt lời bot giữa chừng.
  - Upload Google Drive, bật quyền *Bất kỳ ai có đường liên kết đều xem được*, kiểm tra ở cửa sổ ẩn danh và gửi link `https://drive.google.com/file/d/...`.

---

### Task 5: Finalize Documentation & Submission Gate

**Files:**
- Modify: `ARCHITECTURE.md`
- Modify: `docs/EVALUATION.md`
- Modify: `report/README.md`

- [ ] **Step 1: Hoàn thiện `ARCHITECTURE.md` từ số liệu đo thật ở CP4**
  - Điền đầy đủ mục 1–6 (bao gồm sơ đồ có `LatencyObserver`, bảng cấu hình chốt, grounding/an toàn, bảng 4 thí nghiệm tuning + kết luận trade-off, failure policy, reproducibility, không còn `TODO`).
- [ ] **Step 2: Hoàn thiện `docs/EVALUATION.md` từ transcript thật ở CP5**
  - Dán output `voice-agent eval`, điền đủ 20 dòng kết quả giọng nói từ `logs/transcript-*.jsonl`, bảng tổng hợp (bao gồm latency mean & p90 từ Bài nâng cao C), và phân tích 3 lỗi đáng chú ý nhất (không còn `TODO`, không chứa thông tin cá nhân).
- [ ] **Step 3: Hoàn thiện `report/README.md`**
  - Điền thông tin cá nhân (`Đỗ Duy Tùng - 2A202603844`, `L3B`, `TechCare — CSKH & bảo hành cửa hàng công nghệ`), link video Google Drive, và bảng khai báo sử dụng AI trung thực.
- [ ] **Step 4: Chạy toàn bộ cổng kiểm tra trước khi nộp**

Run:
```bash
ruff check . && pytest -q
voice-agent submission-check
```
Expected: Tất cả kiểm tra pass và `voice-agent submission-check` in `Sẵn sàng nộp bài.`

- [ ] **Step 5: Commit & hoàn tất branch theo `/finishing-a-development-branch`**

```bash
git add ARCHITECTURE.md docs/EVALUATION.md report/README.md
git commit -m "docs: complete architecture, voice evaluation, and submission report"
```
Sau đó chạy quy trình `/finishing-a-development-branch` (merge/push, kiểm tra GitHub Actions CI xanh, và hướng dẫn người dùng nộp link repo lên LMS).
