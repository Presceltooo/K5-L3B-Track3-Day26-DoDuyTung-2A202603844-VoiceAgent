# Voice Agent Architecture Record

Tài liệu kiến trúc cho bài lab cá nhân Day 26 — **Đỗ Duy Tùng (`2A202603844`, lớp `L3B`)**.
Mọi số liệu latency và kết quả đánh giá đều đo trực tiếp từ các phiên chạy thật trong `logs/transcript-*.jsonl`.

## 1. System overview

Hệ thống sử dụng kiến trúc **cascade pipeline** trên framework **Pipecat (`pipecat-ai 1.18.0`)** truyền âm thanh thời gian thực qua WebRTC (`http://localhost:7860/client`), tích hợp **Bài nâng cao C** (`LatencyObserver`) để tự động đo độ trễ từng lượt hội thoại (`UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame`) và ghi vào JSONL.

```text
Mic ─► WebRTC ─► Silero VAD ─► Deepgram STT ─► User Aggregator ─► Groq LLM ◄──► search_knowledge (knowledge/faq.md)
                                                                       │
Loa ◄── WebRTC ◄─────────────────────────────── Cartesia TTS ◄─────────┘
                                                      │
        LatencyObserver (UserStopped → BotStarted) ───┴──► logs/transcript-<session>.jsonl
```

- **Domain đã chọn:** **TechCare** — Trung tâm Chăm sóc Khách hàng & Bảo hành điện thoại, laptop.
- **Người dùng mục tiêu:** Khách hàng đã hoặc chuẩn bị mua điện thoại/laptop tại TechCare cần hỏi nhanh bằng giọng nói về bảo hành, đổi trả, thời gian sửa chữa, chi phí linh kiện, trả góp, hóa đơn VAT và chi nhánh.
- **Phạm vi câu hỏi:** Chỉ trả lời 18 chủ đề có trong `knowledge/faq.md` (bảo hành tiêu chuẩn, 1 đổi 1 30 ngày, điều kiện/từ chối bảo hành, gói TechCare Plus, thời gian sửa, tra cứu tiến độ, hóa đơn/hộp, mượn máy dùng tạm, giá thay pin/màn hình, bảo hành linh kiện, sao lưu dữ liệu, giao nhận tận nhà, giờ mở cửa/chi nhánh, trả góp 0%, xuất VAT, vệ sinh/nâng cấp RAM SSD, hotline). Mọi câu hỏi ngoài phạm vi (giá vàng, thời tiết, sửa máy lạnh, chứng khoán, đặt đồ ăn…) đều bị từ chối lịch sự.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram (`nova-3`) | `AGENT_LANGUAGE=vi` | Streaming STT tốc độ cao, hỗ trợ tiếng Việt tốt, có free credit phù hợp bài lab |
| LLM | Groq qua OpenAI-compatible (`openai/gpt-oss-120b` @ `https://api.groq.com/openai/v1`) | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=150` | Tốc độ suy luận nhanh, hỗ trợ function calling chuẩn OpenAI, `temperature=0.3` bám sát tài liệu, `max_tokens=150` giữ câu trả lời gọn cho giọng nói |
| TTS | Cartesia (`sonic-3`) | `TTS_VOICE=b8cd71e3-bc14-4538-a530-d6314731c036`, `TTS_SPEED=1.0` | TTS streaming độ trễ thấp, giọng đọc tiếng Việt tự nhiên |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | `0.6s` giảm hẳn lỗi cắt câu khi người dùng ngập ngừng so với `0.2s`, vẫn hỗ trợ ngắt lời (barge-in) mượt |
| Knowledge base | `knowledge/faq.md` (18 mục tự soạn cho domain TechCare) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Retrieval IDF unigram + bigram bỏ dấu tiếng Việt đạt **100% (20/20)** trên `eval/questions.json` |
| Latency Observer (Bài nâng cao C) | `src/voice_agent/latency.py` (`LatencyObserver` + `voice-agent latency`) | Tự động gắn vào `PipelineWorker(..., observers=[...])` | Đo chính xác độ trễ từng lượt (mean, p50, p90) không cần bấm giờ thủ công, có 9 unit test trong `tests/test_latency.py` |

## 3. Grounding và an toàn

- **System prompt (`src/voice_agent/prompts.py`):** Bắt buộc LLM trả lời ngắn gọn như hội thoại giọng nói (không dùng markdown, ký tự đặc biệt hay danh sách dài), luôn gọi tool `search_knowledge` cho câu hỏi kiến thức và chỉ sử dụng thông tin trả về từ tool.
- **Khi nào gọi tool & xử lý `found=false`:** Mọi câu hỏi thực tế về chính sách/dịch vụ TechCare đều đi qua `search_knowledge(query)`. Nếu không có mục nào đạt `score >= KB_MIN_SCORE (0.2)`, tool trả `{"found": false, "results": []}` và LLM từ chối lịch sự (*"Xin lỗi, mình chưa có thông tin này trong tài liệu..."*) kèm gợi ý chủ đề liên quan.
- **Kiểm soát chống bịa:** Kết hợp `LLM_TEMPERATURE=0.3`, ngưỡng `KB_MIN_SCORE=0.2` (IDF phạt nặng từ khoá lạ nên 5/5 câu ngoài phạm vi đều có điểm `0.00`), và kiểm thử hồi quy bằng `voice-agent eval`.
- **Bảo mật log & secret:** File `.env` và `logs/*` nằm trong `.gitignore`; `TranscriptLogger` chỉ ghi văn bản lượt hội thoại và sự kiện `turn_latency`, tuyệt đối không ghi audio hay API key; `tests/test_release_safety.py` quét secret trên toàn bộ source/markdown.

## 4. Thí nghiệm tuning

Đo latency tự động bằng `LatencyObserver` (từ `UserStoppedSpeakingFrame` đến `BotStartedSpeakingFrame`) và tổng hợp bằng lệnh `voice-agent latency logs/transcript-<session>.jsonl`. Mỗi cấu hình thử trên cùng bộ câu hỏi thực tế về bảo hành TechCare và câu ngoài phạm vi (giá vàng).

| # | Thay đổi so với baseline | Session log | Latency TB / p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=300`) | `d1e0a6a7` (6 lượt) | 1.370 / 1.865 | 3 | 5 / 6 | Nhanh nhất nhưng `0.2s` quá nhạy, cắt cụt câu *"Máy mới mua bị lỗi có được..."* làm bot trả lời lệch sang bảo hành chung |
| 1 | Tăng `VAD_STOP_SECS=0.6` (`LLM_MAX_TOKENS=300`) | `b11737bc` (5 lượt) | 1.552 / 1.975 | 0 | 5 / 5 | Hết hoàn toàn lỗi cắt lời, 5/5 câu trả lời chính xác (kể cả từ chối giá vàng); latency tăng +0.182s |
| 2 | `VAD_STOP_SECS=0.6`, giảm `LLM_MAX_TOKENS=150` | `a8d91e1f` (5 lượt) | 1.631 / 1.993 | 2 | 4 / 5 | Câu trả lời gọn hơn nhưng có 1 lượt tách câu + STT nhầm *"mười tháng"* nên bot hỏi lại và 1 lượt lặp câu |
| 3 | `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=150`, đổi model LLM nhẹ hơn trên Groq | `1f0a9c2e` (4 lượt) | 1.744 / 2.034 | 1 | 4 / 4 | Câu trả lời ngắn gọn (1–2 câu), grounding 4/4, latency TB 1.744s (chậm hơn nhẹ so với `#1`) |

**Kết luận cấu hình chốt và trade-off:**
Chọn cấu hình **`VAD_STOP_SECS=0.6`**, **`LLM_MAX_TOKENS=150`**, **`LLM_TEMPERATURE=0.3`**, **`KB_MIN_SCORE=0.2`**, **`ALLOW_INTERRUPTIONS=true`** (trên phiên demo/đánh giá `03072ae6`, latency đạt **TB 1.161s / p90 1.702s** trên 6 lượt). Trade-off cốt lõi là giữa **tốc độ phản hồi** và **độ tự nhiên không bị cắt lời**: tăng `VAD_STOP_SECS` từ `0.2s` lên `0.6s` làm chậm thêm ~0.18s nhưng giảm mạnh tình trạng cắt ngang khi người dùng nói chậm hoặc ngắt nhịp, giúp chất lượng hiểu câu hỏi ổn định hơn nhiều.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề bảo hành/dịch vụ TechCare | Đã kiểm tra (5/5 lượt hỏi giá vàng SJC ở các phiên `d1e0a6a7`, `b11737bc`, `a8d91e1f`, `1f0a9c2e`, `03072ae6` và câu trà sữa, cổ phiếu ở phiên `fe6bdd3c` đều từ chối đúng) |
| STT nghe sai / câu mơ hồ | Vẫn trả lời nếu từ khoá chính còn đúng, hoặc hỏi lại 1 câu ngắn nếu mơ hồ | Đã kiểm tra (`a8d91e1f` lượt 1 và `fe6bdd3c` lượt 2 nghe nhầm → bot hỏi lại ngắn gọn; `03072ae6` lượt 4 *"thích kem"* thay vì *"TechCare"* vẫn trả lời đúng giờ mở cửa) |
| Người dùng ngắt lời (barge-in) | Bot dừng phát ngay lập tức, chuyển sang lắng nghe câu mới (`interrupted: true`) | Đã kiểm tra (`03072ae6` lượt 3 người dùng nói *"Khoan đã"* → bot dừng ngay, latency phản hồi `0.621s`) |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo lỗi rõ trước khi chạy; khi runtime lỗi log rõ HTTP status từ Pipecat | Đã kiểm tra qua `voice-agent check --online`, `test_config.py`, và quan sát thực tế rate-limit/timeout ở cuối phiên dài 20 câu `fe6bdd3c` (spike `30.83s` và mất phản hồi 3 câu cuối) |
| Người dùng im lặng lâu | PipelineWorker giữ phiên đến `idle_timeout_secs=300` rồi tự động hủy gọn | Kiểm tra qua tham số mặc định của `PipelineWorker` (`idle_timeout_secs=300`) |

## 6. Reproducibility

- **Môi trường:** Linux, Python `3.12.16`, `pipecat-ai 1.18.0`, `pytest 8.4.2`, `ruff 0.17.7`.
- **Cài đặt & kiểm tra offline:**
  ```bash
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python -e ".[dev]"
  .venv/bin/ruff check . && .venv/bin/pytest -q
  .venv/bin/voice-agent eval
  ```
- **Chạy online & đo latency tự động (Bài nâng cao C):**
  ```bash
  .venv/bin/voice-agent check --online
  .venv/bin/voice-agent run
  # Mở http://localhost:7860/client bằng Chrome/Edge (đeo tai nghe)
  .venv/bin/voice-agent latency logs/transcript-*.jsonl
  ```
- **Điều kiện đo:** Chạy cục bộ trên máy cá nhân Linux, kết nối mạng Wi-Fi gia đình tại Việt Nam, đeo tai nghe để tránh vọng loa.
