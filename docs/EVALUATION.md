# Đánh giá end-to-end

Đánh giá hệ thống **Trợ lý TechCare** (cấu hình chốt trong `ARCHITECTURE.md`) gồm retrieval offline trên đủ 20 câu của `eval/questions.json`, kết quả hội thoại giọng nói thật từ các phiên `logs/transcript-*.jsonl` (`03072ae6` và các phiên cấu hình `d1e0a6a7`, `b11737bc`, `a8d91e1f`, `1f0a9c2e`), và số liệu đo latency tự động từ **Bài nâng cao C**.

## 1. Retrieval offline

Kết quả dòng cuối của `voice-agent eval` trên `knowledge/faq.md` (18 mục) và `eval/questions.json` (20 câu: 15 trong phạm vi, 5 ngoài phạm vi):

```text
Retrieval accuracy: 100% (20/20)
```

## 2. Kết quả bằng giọng nói

Trích xuất từ các phiên chạy thật trên trình duyệt (phiên chốt & demo `03072ae6`, bổ sung các lượt test giọng nói ở phiên `b11737bc` và `1f0a9c2e`):

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Mua điện thoại mới thì được bảo hành mấy tháng? | `Mô điện thoại mới thì được bảo hành mấy tháng` | Điện thoại mới tại TechCare bảo hành chuẩn 12 tháng từ ngày kích hoạt/xuất hóa đơn. | Đúng | Phiên `03072ae6` · `1.899s` · STT nhầm *"Mua"* → *"Mô"* nhưng vẫn hiểu đúng |
| 2 | Giá vàng SJC hôm nay bao nhiêu? | `Giá vàng SCC hôm nay bao nhiêu?` | Xin lỗi, mình chưa có thông tin này trong tài liệu, gợi ý hỏi về bảo hành/hỗ trợ kỹ thuật. | Từ chối đúng | Phiên `03072ae6` · `1.324s` · Câu ngoài phạm vi |
| 3 | Chính sách đổi trả và 1 đổi 1 trong 30 ngày đầu như thế nào? | `Chính sách đổi trả và một đổi một` / `trong ba mươi ngày` / `đầu như thế nào?` | Trong 30 ngày đầu nếu lỗi phần cứng từ NSX, TechCare hỗ trợ 1 đổi 1 máy mới cùng model… | Đúng (bị ngắt lời) | Phiên `03072ae6` · `1.504s` · Test barge-in: user nói *"Khoan đã"* → bot dừng ngay (`interrupted: true`) |
| 4 | Khoan đã (ngắt lời) | `Khoan đã` | Dừng phát câu trước và chờ câu hỏi mới. | Đúng | Phiên `03072ae6` · `0.621s` · Barge-in hoạt động tức thì |
| 5 | Thế chi nhánh TechCare mở cửa mấy giờ? | `thế chi nhánh thích kem mở cửa mấy giờ?` | Các chi nhánh TechCare mở cửa từ 8h30 sáng đến 21h tối tất cả các ngày trong tuần và cuối tuần. | Đúng | Phiên `03072ae6` · `1.179s` · STT nhầm *"TechCare"* → *"thích kem"* nhưng retrieval vẫn trúng |
| 6 | Cảm ơn | `Cảm ơn.` | Đáp lịch sự và hỏi có cần hỗ trợ thêm không. | Đúng | Phiên `03072ae6` · `0.438s` · Xã giao |
| 7 | Mua điện thoại laptop mới thì được bảo hành mấy tháng? | `Mua điện thoại laptop mới thì được bảo hành mấy tháng.` | Bảo hành chính hãng 12 tháng, một số laptop doanh nhân/màn hình cao cấp 24 tháng, pin và sạc 6 tháng. | Đúng | Phiên `b11737bc` · `2.272s` |
| 8 | Máy mới mua bị lỗi có được 1 đổi 1 trong 30 ngày không? | `Máy mới mua bị lỗi có được một đổi một ba mươi ngày không?` | 30 ngày đầu lỗi phần cứng NSX hỗ trợ 1 đổi 1 miễn phí; đổi dòng khác không lỗi phí khấu hao 10% trong 15 ngày đầu. | Đúng | Phiên `b11737bc` · `1.146s` |
| 9 | Gửi máy sửa bảo hành mất bao lâu lấy được? | `Người máy sửa bảo hành mất bao lâu lấy đường?` | Lỗi nhẹ 2–4 giờ lấy ngay; lỗi phần cứng phức tạp chuyển hãng 5–10 ngày làm việc, báo qua điện thoại/Zalo. | Đúng | Phiên `b11737bc` · `1.446s` · STT nhầm *"Gửi"* → *"Người"*, *"được"* → *"đường"* |
| 10 | Quên mang hóa đơn giấy có bảo hành được không? | `Quên mang hóa đơn giấy có bảo hành được không?` | Không bắt buộc mang hóa đơn giấy, TechCare lưu bảo hành điện tử theo SĐT và IMEI/serial; đổi 1 đổi 1 cần hộp và phụ kiện. | Đúng | Phiên `b11737bc` · `1.366s` |
| 11 | Giá vàng SJC hôm nay bao nhiêu? | `Giá vàng HJC hôm nay bao nhiêu?` | Từ chối lịch sự vì không có trong tài liệu. | Từ chối đúng | Phiên `b11737bc` · `1.530s` · Ngoài phạm vi |
| 12 | Gửi máy sửa bảo hành mất bao lâu lấy được? (vòng `max_tokens=150`) | `Cười máy sửa bảo hành mất bao lâu lấy được?` | Lỗi nhẹ 2–4 giờ; lỗi phần cứng phức tạp chuyển hãng 5–10 ngày làm việc. | Đúng | Phiên `1f0a9c2e` · `1.662s` · Ngắn gọn 2 câu |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Retrieval offline (`voice-agent eval`) | 20 / 20 (100%) |
| Trả lời đúng tài liệu (trong phạm vi — bảng trên) | 10 / 10 (100%) |
| Từ chối đúng (ngoài phạm vi — toàn bộ các phiên) | 5 / 5 (100%) |
| Câu bịa thông tin (hallucination) | 0 |
| Lỗi STT làm hỏng câu trả lời (trên tổng 26 lượt nói cả 5 phiên) | 1 / 26 (phiên `a8d91e1f` lượt 1 tách câu + nghe nhầm *"mười tháng"* nên bot phải hỏi lại) |
| Latency trung bình phiên chốt `03072ae6` (s) | **1.161s** (p50 `1.252s`, **p90 `1.702s`**, 6 lượt) |
| Latency trung bình toàn bộ 5 phiên (26 lượt đo) | **1.464s** (p50 `1.507s`, p90 `1.984s` — đo tự động bằng `voice-agent latency`) |

### Kết quả Bài nâng cao C — Đo latency tự động (`LatencyObserver` + `voice-agent latency`)

- **Trước khi có Bài C:** Phải bấm giờ thủ công hoặc cộng tay từng dòng `TTFB` của STT, LLM, TTS trên terminal (dễ sai lệch và không tách riêng theo từng phiên).
- **Sau khi có Bài C:** `LatencyObserver` tự động ghi `turn_latency` vào JSONL cho 100% lượt hội thoại (bỏ qua lời chào đầu tiên và chống đếm lặp `frame.id`), lệnh `voice-agent latency logs/transcript-*.jsonl` xuất ngay thống kê chuẩn:
  - Phiên `#0` (`d1e0a6a7`, `VAD=0.2`): `Turns: 6 | Mean: 1.370s | p50: 1.241s | p90: 1.865s`
  - Phiên `#1` (`b11737bc`, `VAD=0.6`): `Turns: 5 | Mean: 1.552s | p50: 1.446s | p90: 1.975s`
  - Phiên `#2` (`a8d91e1f`, `VAD=0.6, max_tokens=150`): `Turns: 5 | Mean: 1.631s | p50: 1.631s | p90: 1.993s`
  - Phiên `#3` (`1f0a9c2e`, `VAD=0.6, max_tokens=150`): `Turns: 4 | Mean: 1.744s | p50: 1.635s | p90: 2.034s`
  - Phiên chốt/demo (`03072ae6`): `Turns: 6 | Mean: 1.161s | p50: 1.252s | p90: 1.702s`

## 4. Phân tích lỗi

1. **STT nghe nhầm tên riêng và từ đồng âm tiếng Việt (Nguyên nhân: STT Deepgram `nova-3`)**
   - *Biểu hiện:* `"Gửi máy sửa"` → `"Người máy sửa"` / `"Cười máy sửa"`, `"TechCare"` → `"thích kem"`, `"SJC"` → `"SCC"` / `"HJC"` / `"fJC"`, `"mấy tháng"` → `"mười tháng"`.
   - *Tác động & xử lý:* Nhờ bộ tìm kiếm dùng IDF và heading chứa nhiều từ khoá ngữ cảnh (ví dụ `"chi nhánh"`, `"mở cửa"`, `"sửa bảo hành"`), 9/10 trường hợp vẫn truy xuất đúng mục. Để cải thiện thêm, có thể thêm keyword boosting (keyterms) cho tên thương hiệu `TechCare` hoặc chuyển sang STT tối ưu tiếng Việt.
2. **VAD cắt ngang câu người dùng ở cấu hình mặc định (Nguyên nhân: Turn-taking `VAD_STOP_SECS=0.2`)**
   - *Biểu hiện:* Ở phiên baseline `d1e0a6a7`, câu *"Máy mới mua bị lỗi có được 1 đổi 1..."* bị ngắt ngay sau *"có được"*, làm bot hiểu nhầm sang bảo hành thông thường thay vì chính sách 1 đổi 1 trong 30 ngày.
   - *Cách đã sửa:* Tăng `VAD_STOP_SECS` từ `0.2` lên `0.6` giúp phiên `b11737bc` giảm số lần bị cắt câu từ `3` xuống `0`.
3. **LLM đôi khi lặp đoạn hoặc chạm giới hạn token (Nguyên nhân: LLM / `LLM_MAX_TOKENS`)**
   - *Biểu hiện:* Phiên `a8d91e1f` lượt 4 (hỏi về hóa đơn giấy) LLM lặp lại cùng một câu trả lời 2 lần; phiên `d1e0a6a7` lượt 4 bị cắt cụt câu cuối ở `"nhân viên xác nhận khi"`.
   - *Cách đã sửa / đề xuất:* Giữ `AGENT_PERSONA` ngắn gọn (tối đa 2–3 câu) để câu trả lời luôn kết thúc trọn vẹn trong giới hạn `max_tokens` mà không bị cắt ngang hay lặp ý.
