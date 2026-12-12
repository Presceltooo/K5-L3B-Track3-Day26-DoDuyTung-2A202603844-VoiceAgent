# Design Spec — Day 26 Voice Agent Lab (Đỗ Duy Tùng — 2A202603844)

## 1. Intent & Why

Hoàn thiện bài lab cá nhân **Day 26 — Multimodal 2: Voice Agent hỏi đáp tiếng Việt** cho học viên **Đỗ Duy Tùng** (`2A202603844`, lớp `L3B`) đạt đầy đủ yêu cầu bắt buộc (CP1–CP5, thang 100 điểm) và cộng thêm điểm nâng cao (Bài C — đo latency tự động, tối đa 10 điểm bonus), sử dụng bộ API miễn phí/free-credit gồm **Gemini (LLM) + Deepgram (STT) + Cartesia (TTS)** trên pipeline cascade mặc định của Pipecat.

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- Xây dựng Knowledge Base thật, tự nhiên cho domain **TechCare — Trợ lý CSKH & bảo hành cửa hàng công nghệ (laptop/điện thoại)** gồm **18–20 mục** trong `knowledge/faq.md`.
- Xây dựng bộ đánh giá `eval/questions.json` gồm **20 câu** (15 câu trong phạm vi viết theo văn nói/đồng nghĩa/không dấu + 5 câu ngoài phạm vi với `"expect": null`), đạt `voice-agent eval` **≥ 90%**.
- Triển khai **Bài nâng cao C (Đo latency tự động)**:
  - Pipecat observer ghi thời điểm `UserStoppedSpeakingFrame` và `BotStartedSpeakingFrame` vào `logs/transcript-<session>.jsonl`.
  - Lệnh CLI `voice-agent latency logs/transcript-*.jsonl` in số lượt, trung bình (mean) và phân vị p90.
  - Unit test đầy đủ cho observer, thống kê và CLI.
- Cung cấp hướng dẫn từng bước rõ ràng cho các thao tác bên ngoài (lấy API key, chạy giọng nói thật trên trình duyệt, đo 4 cấu hình tuning ở CP4, test end-to-end 20 câu ở CP5, quay & upload video demo lên Google Drive, kiểm tra CI và nộp LMS).
- Hoàn thiện `ARCHITECTURE.md`, `docs/EVALUATION.md`, `report/README.md` hoàn toàn bằng số liệu đo thật (không còn `TODO`), pass `ruff check .`, `pytest -q`, `voice-agent submission-check` và CI trên GitHub.

### Non-Goals
- Không thay đổi sang Speech-to-Speech (Gemini Live) hay thêm dependency mới vào `pyproject.toml`.
- Không sửa `.env.example` (giữ nguyên `OPENAI_API_KEY=sk-replace_me` để pass `test_env_example_has_no_real_key`).
- Không điền `TEAM.md` vì đây là bài cá nhân.

### Anti-Goals
- Không bịa đặt số liệu latency, transcript hoặc kết quả đánh giá giọng nói.
- Không commit `.env`, API key, file ghi âm, file video hoặc file log chứa thông tin nhạy cảm.
- Không phá vỡ interface/test sẵn có của starter repo (`test_config.py`, `test_knowledge.py`, `test_evaluation.py`, `test_pipeline.py`, `test_cli_robustness.py`, `test_release_safety.py`).

## 3. Constraints

- **Repo & Naming:** `K5-L3B-Track3-Day26-DoDuyTung-2A202603844-VoiceAgent` (đã đúng mẫu cá nhân).
- **Dependencies:** Giữ nguyên `pyproject.toml` (`pipecat-ai[openai,anthropic,deepgram,cartesia,runner,silero,webrtc]`, `python-dotenv`).
- **Provider Stack (không sửa code provider):**
  - LLM: `LLM_PROVIDER=openai`, `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`, `LLM_MODEL=gemini-2.5-flash`, `OPENAI_API_KEY=<GEMINI_API_KEY>`
  - STT: `STT_PROVIDER=deepgram`, `STT_MODEL=nova-3` (hoặc `nova-2` nếu `nova-3` gặp vấn đề tiếng Việt), `DEEPGRAM_API_KEY=<KEY>`
  - TTS: `TTS_PROVIDER=cartesia`, `TTS_VOICE=<UUID giọng tiếng Việt>`, `CARTESIA_API_KEY=<KEY>`
- **Quality gates:** `ruff check .`, `pytest -q`, `voice-agent submission-check`, GitHub Actions CI xanh.

## 4. Approaches Considered

### Hướng A (Đã chọn) — Triển khai 2 pha: Code + KB + Eval + Bài nâng cao C trước → Đo thật & chốt tài liệu sau
- **Pha 1 (Offline trong worktree):** Hoàn thiện `knowledge/faq.md`, `eval/questions.json`, cài đặt Bài nâng cao C (`latency.py`, `transcript.py`, `bot.py`, `cli.py`, `tests/test_latency.py`), xác minh `pytest` + `ruff` + `voice-agent eval` xanh.
- **Pha 2 (Online thao tác ngoài + Tổng hợp):** Người dùng điền `.env`, chạy `voice-agent check --online`, chạy `voice-agent run` đo thật CP4 (4 cấu hình) và CP5 (20 câu) với dữ liệu latency tự động từ Bài C, quay video demo 1–2 phút up Google Drive; sau đó điền số liệu thật vào `ARCHITECTURE.md`, `docs/EVALUATION.md`, `report/README.md` và hoàn tất branch.
- **Lý do chọn:** Công cụ đo latency tự động sẵn sàng ngay trước CP4/CP5, tránh bấm giờ thủ công và tránh phải chạy lại test giọng nói 2 lần.

### Hướng B (Không chọn) — Làm tuần tự CP1 → CP5 rồi mới code Bài nâng cao C
- **Đánh đổi:** Phải đo tay/đọc TTFB thủ công ở CP4–CP5, sau đó code Bài C rồi lại phải chạy thêm một đợt voice test nữa để có số liệu trước/sau.

## 5. Detailed Design

### 5.1. Knowledge Base (`knowledge/faq.md`)
Domain **TechCare — Trung tâm CSKH & Bảo hành Laptop / Điện thoại** với **18 mục** rõ ràng, heading chứa từ khoá tự nhiên người dùng hay nói, câu trả lời ngắn gọn 2–4 câu phù hợp đọc thành tiếng (không dùng markdown phức tạp hay bảng):
1. Thời gian bảo hành tiêu chuẩn cho điện thoại và laptop
2. Chính sách đổi trả và 1 đổi 1 trong 30 ngày đầu
3. Điều kiện được bảo hành miễn phí tại TechCare
4. Các trường hợp bị từ chối bảo hành (rơi vỡ, vào nước, tự ý tháo máy)
5. Gói bảo hành mở rộng rơi vỡ và vào nước TechCare Plus
6. Thời gian sửa chữa và nhận lại máy bảo hành
7. Cách kiểm tra tình trạng và tiến độ bảo hành
8. Có cần mang theo hóa đơn hoặc hộp khi đi bảo hành không
9. Chính sách cho mượn máy dùng tạm trong thời gian chờ bảo hành
10. Chi phí thay pin và thay màn hình ngoài bảo hành
11. Bảo hành linh kiện sau khi thay thế hoặc sửa chữa
12. Quy trình sao lưu dữ liệu trước khi gửi máy bảo hành
13. Dịch vụ nhận và trả máy bảo hành tận nhà (giao nhận tận nơi)
14. Giờ làm việc và địa chỉ chi nhánh TechCare
15. Chính sách trả góp 0 phần trăm lãi suất
16. Xuất hóa đơn đỏ VAT cho công ty và cá nhân
17. Hỗ trợ cài đặt phần mềm, vệ sinh máy và nâng cấp RAM SSD
18. Hotline liên hệ khẩn cấp và khiếu nại dịch vụ

### 5.2. Evaluation Set (`eval/questions.json`)
- **20 câu hỏi:**
  - **15 câu trong phạm vi:** Diễn đạt theo văn nói, từ đồng nghĩa, một số câu không dấu (ví dụ: `"may moi mua bi loi co duoc doi moi khong"`, `"rớt máy xuống nước có được bảo hành không"`, `"gửi máy sửa mất mấy ngày lấy được"`, `"quên mang hóa đơn có bảo hành được không"`, ...).
  - **5 câu ngoài phạm vi (`"expect": null`):** Giá vàng hôm nay, thời tiết Hà Nội ngày mai, sửa máy lạnh tại nhà, tư vấn đầu tư cổ phiếu, đặt trà sữa giao tận nơi.
- **Mục tiêu:** `voice-agent eval` đạt **≥ 90%** (vượt ngưỡng tối thiểu 80%).

### 5.3. Advanced Feature C — Automatic Turn Latency Measurement
- **`src/voice_agent/transcript.py`:**
  - Giữ nguyên `TranscriptLogger.write(role, text, **extra)` để không phá test cũ.
  - Thêm `TranscriptLogger.write_event(event: str, **extra: object) -> None` ghi dòng JSONL dạng `{"ts": ..., "session": ..., "event": event, **extra}`.
- **`src/voice_agent/latency.py`:**
  - `TurnLatencyTracker`: logic thuần Python tách rời Pipecat (dễ unit test không cần runtime Pipecat):
    - `on_user_stopped(now: float | None = None)`: lưu mốc thời gian monotonic `user_stopped_ts`.
    - `on_bot_started(now: float | None = None) -> float | None`: nếu đã có `user_stopped_ts`, tính `latency_s = round(now - user_stopped_ts, 3)`, reset `user_stopped_ts = None`, trả về `latency_s`; nếu chưa có thì trả `None`.
  - `LatencyObserver(BaseObserver)`: kế thừa `pipecat.observers.base_observer.BaseObserver`, ghi nhận `UserStoppedSpeakingFrame` và `BotStartedSpeakingFrame` (chống đếm trùng frame trên cùng pipeline bằng `frame.id`), khi có latency mới gọi `transcript.write_event("turn_latency", user_stopped_ts=..., bot_started_ts=..., latency_s=...)`.
  - `extract_latencies(paths: Iterable[Path]) -> list[float]`: đọc các file JSONL, lọc `event == "turn_latency"` và trả danh sách `latency_s`.
  - `summarize_latencies(values: list[float]) -> LatencySummary`: tính `count`, `mean_s`, `p50_s`, `p90_s`, `min_s`, `max_s`.
- **`src/voice_agent/bot.py`:**
  - Khởi tạo `LatencyObserver(transcript)` và truyền vào `PipelineWorker(..., observers=[LatencyObserver(transcript)])` (kiểm tra chữ ký thực tế của `PipelineWorker` trong bản `pipecat-ai` đã cài trước khi gắn).
- **`src/voice_agent/cli.py`:**
  - Thêm subcommand `voice-agent latency <files...>` (hỗ trợ 1 hoặc nhiều file `logs/transcript-*.jsonl`), in số lượt đo, latency trung bình (`mean`) và `p90` (kèm `min`/`p50`/`max`), trả exit code 1 nếu không tìm thấy bản ghi latency nào.
- **`tests/test_latency.py`:**
  - Test `TurnLatencyTracker` (đo 1 lượt, nhiều lượt, bỏ qua `BotStartedSpeakingFrame` lẻ, cập nhật khi user nói lại).
  - Test `TranscriptLogger.write_event` + `extract_latencies` + `summarize_latencies` (mean, p90).
  - Test `voice-agent latency` CLI qua `main(["latency", str(path)])` cả trường hợp có dữ liệu và rỗng.

### 5.4. Tuning Plan (CP4) & Real Voice Evaluation (CP5)
- **4 cấu hình thử nghiệm ở CP4** (hỏi cùng ≥ 5 câu thật):
  - **#0 Baseline:** `VAD_STOP_SECS=0.2`, `LLM_MODEL=gemini-2.5-flash`, `LLM_MAX_TOKENS=300`, `KB_MIN_SCORE=0.2`
  - **#1 Tinh chỉnh VAD:** `VAD_STOP_SECS=0.6` (các tham số khác giữ nguyên)
  - **#2 Tối ưu độ dài voice:** `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=150`
  - **#3 So sánh model / ngưỡng KB:** `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=150`, `LLM_MODEL=gemini-2.5-flash-lite` (hoặc `KB_MIN_SCORE=0.25`)
- **CP5:** Chạy cấu hình chốt, hỏi thật đủ 20 câu trong `eval/questions.json`, trích transcript từ `logs/transcript-*.jsonl` và số liệu từ `voice-agent latency` vào `docs/EVALUATION.md`, ghi nhận 3 lỗi đáng chú ý nhất (nếu có) và phân tích nguyên nhân (STT / retrieval / prompt / TTS).

### 5.5. External User Steps (Pha 2)
1. Chuẩn bị 3 API key: `GEMINI_API_KEY`, `DEEPGRAM_API_KEY` (free \$200 credit), `CARTESIA_API_KEY` (free tier) + chọn 1 `TTS_VOICE` UUID hỗ trợ tiếng Việt trên Cartesia.
2. Điền vào `.env` (tạo từ `.env.example`, không commit) và chạy `voice-agent check --online`.
3. Chạy `voice-agent run`, mở `http://localhost:7860/client` (Chrome/Edge, đeo tai nghe), thực hiện đo CP4 (4 cấu hình) & CP5 (20 câu).
4. Quay video demo 1–2 phút có tiếng (trả lời đúng, từ chối ngoài phạm vi, ngắt lời bot), upload Google Drive chế độ công khai link, kiểm tra bằng cửa sổ ẩn danh và dán link vào `report/README.md`.
5. Push lên GitHub, xác nhận tab Actions CI xanh, nộp link repo lên LMS.
