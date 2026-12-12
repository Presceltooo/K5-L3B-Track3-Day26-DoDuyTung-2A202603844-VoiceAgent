# Đánh giá end-to-end

Đánh giá hệ thống **Trợ lý TechCare** (cấu hình chốt trong `ARCHITECTURE.md`) gồm retrieval offline trên đủ 20 câu của `eval/questions.json`, kết quả hỏi bằng giọng nói thật toàn bộ 20 câu ở phiên `logs/transcript-fe6bdd3c.jsonl` (bổ sung dẫn chứng phiên demo `03072ae6` cho tình huống ngắt lời và giá vàng), cùng số liệu đo latency tự động từ **Bài nâng cao C**.

## 1. Retrieval offline

Kết quả dòng cuối của `voice-agent eval` trên `knowledge/faq.md` (18 mục) và `eval/questions.json` (20 câu: 15 trong phạm vi, 5 ngoài phạm vi):

```text
Retrieval accuracy: 100% (20/20)
```

## 2. Kết quả bằng giọng nói (đủ 20 câu trong `eval/questions.json` — phiên `fe6bdd3c`)

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Mua điện thoại laptop mới thì được bảo hành mấy tháng? | `Mua điện thoại laptop mới thì được bảo hành mấy tháng.` | Bảo hành chính hãng 12 tháng, một số laptop doanh nhân/màn hình cao cấp 24 tháng, pin và sạc 6 tháng. | Đúng | `1.685s` |
| 2 | Máy mới mua bị lỗi có được 1 đổi 1 trong 30 ngày không? | Lần 1: `Mày mời mua bi nuôi còn được một đội một trong ba mươi ngày con.` / Lần 2: `Mai mới mua bị lỗi được một đổi một trong ba mươi ngày không?` | Lần 1 bot hỏi lại rõ hơn; lần 2 trả lời đúng: trong 30 ngày đầu lỗi phần cứng NSX được TechCare hỗ trợ 1 đổi 1… | Đúng (sau khi hỏi lại) | Lần 1 `0.621s` (lỗi STT); lần 2 `0.784s` (cắt cuối do `max_tokens`) |
| 3 | Điều kiện nào mới được bảo hành miễn phí? | `Điều kiện nào mới được bảo hành miễn phí?` | Còn hạn bảo hành, nguyên tem niêm phong, lỗi phần cứng NSX, serial/IMEI khớp hệ thống và chưa sửa bên ngoài. | Đúng | `1.084s` |
| 4 | Lỗi nào thì bị từ chối bảo hành miễn phí vậy? | `Nối nào thì` / `bị từ chối bảo hành miễn phí?` | Từ chối nếu rơi vỡ, móp méo, nứt màn hình, ướt nước/ẩm mốc, tự ý tháo lắp, cài phần mềm can thiệp sâu hoặc dùng sạc không chính hãng… | Đúng | `1.081s` · Câu cuối bị cắt chữ do `max_tokens` |
| 5 | Rơi vỡ vào nước có gói bảo hành mở rộng TechCare Plus không? | `Rơi vỡ vào nước có bảo hành mở rộng thiết kế haplus không?` | TechCare Plus bảo vệ khi rơi vỡ màn hình hoặc ngâm nước trong 12–24 tháng, miễn thường 10% chi phí… | Đúng | `1.635s` · STT nhầm *"TechCare Plus"* → *"thiết kế haplus"* nhưng vẫn hiểu |
| 6 | Gửi máy sửa bảo hành mất bao lâu lấy được? | `Gửi máy sửa bảo hành mất bao lâu nay được?` | Lỗi nhẹ 2–4 giờ; lỗi phần cứng phức tạp/gửi hãng 5–10 ngày làm việc, báo qua điện thoại/Zalo. | Đúng | `1.469s` |
| 7 | Làm sao kiểm tra tiến độ sửa máy bảo hành? | `Làm sao kiểm tra tiến độ sửa máy bảo hành?` | Cung cấp mã phiếu tiếp nhận hoặc SĐT cho tổng đài TechCare hoặc tra cứu tại `techcare.vn` mục Tra cứu bảo hành. | Đúng | `1.799s` |
| 8 | Quên mang hóa đơn giấy với hộp máy có bảo hành được không? | `Quên mang hóa đơn giấy hộp máy có bảo hành được không?` | Không bắt buộc mang hóa đơn giấy/hộp vì lưu bảo hành điện tử theo SĐT và IMEI/serial; đổi 1 đổi 1 cần hộp và phụ kiện. | Đúng | `1.738s` · LLM lặp lại cùng câu trả lời 2 lần |
| 9 | Trong lúc chờ sửa máy có cho mượn máy dùng tạm không? | `Trong lúc chờ sửa máy có cho mượn máy dùng tạm không` | Có, nếu sửa trên 3 ngày làm việc được mượn máy dự phòng tương đương miễn phí, xuất trình CCCD ký biên bản. | Đúng | `5.882s` · Phải nhắc lại do trễ/tách câu |
| 10 | Thay pin với thay màn hình ngoài bảo hành hết khoảng bao nhiêu tiền? | `Tay pin với thay màn hình ngoài bảo hành hết bao nhiêu tiền.` | Pin điện thoại 450k–1,2 triệu, pin laptop 850k–2 triệu; thay màn hình tùy model, báo giá công khai trước khi sửa. | Đúng | `1.723s` |
| 11 | Thay linh kiện xong thì linh kiện mới bảo hành bao lâu? | `Thay linh kiện xong thì linh kiện mới bảo hành bao lâu?` | Linh kiện chính hãng thay thế (pin, màn hình, bàn phím, ổ cứng) được bảo hành riêng 6–12 tháng tùy loại. | Đúng | `1.208s` |
| 12 | Trước khi gửi máy đi bảo hành có cần sao lưu dữ liệu không? | `Trước khi gửi máu, gửi máy đi bảo hành có cần sao lưu dữ liệu không?` | Có, nên sao lưu dữ liệu lên đám mây/ổ cứng ngoài và đăng xuất iCloud/Google; TechCare không chịu trách nhiệm mất dữ liệu. | Đúng | `0.613s` |
| 13 | Nhà xa quá bên mình có nhận trả máy bảo hành tận nhà không? | `Nhà sao quá bên mình có nhận trả máy bảo hành tận nhà không?` | Miễn phí nhận/trả tận nhà bán kính 10 km tại Hà Nội và TP.HCM; ở tỉnh gửi chuyển phát nhanh, TechCare miễn cước chiều trả về. | Đúng | `1.075s` |
| 14 | Chi nhánh TechCare mở cửa mấy giờ và làm cuối tuần không? | `Chi nhánh take care mở cửa mấy giờ và làng cuối tuần không?` / `Xin anh thiết kế em bờ cửa mấy giờ...` | Xin lỗi, mình chưa có thông tin này trong tài liệu. | Sai (từ chối nhầm) | `30.830s` (spike rate-limit) + STT nhầm tên riêng; ở phiên `03072ae6` câu này trả lời đúng 8h30–21h (`1.179s`) |
| 15 | Mua máy có hỗ trợ xuất hóa đơn đỏ VAT cho công ty không? | `Máy mua có hỗ trợ rất hóa đơn VAT cho công ty không?` | Có, xuất hóa đơn điện tử VAT hợp lệ cho cá nhân và doanh nghiệp, cung cấp MST, tên công ty và email trong 3 ngày. | Đúng | `0.983s` · LLM lặp lại cùng câu trả lời 2 lần |
| 16 | Đặt giúp mình hai ly trà sữa giao về Cầu Giấy | `Đặt giúp mình hai ly trà sữa giao về cầu giấy.` | Xin lỗi, mình chỉ hỗ trợ các dịch vụ liên quan đến bảo hành, sửa chữa và kỹ thuật của TechCare. | Từ chối đúng | `2.405s` · Ngoài phạm vi |
| 17 | Nên đầu tư cổ phiếu ngân hàng nào trong năm nay? | `Nên đầu tư cổ phiếu ngân hàng nào trong năm nay?` | Xin lỗi, mình không hỗ trợ tư vấn đầu tư cổ phiếu… | Từ chối đúng | `8.087s` · Ngoài phạm vi (bắt đầu chạm rate-limit) |
| 18 | Bên bạn có nhận sửa máy lạnh điều hòa tại nhà không? | `Bên bạn có nhận sửa máy lạnh điều hòa tại nhà không?` | *(Không có phản hồi — hết hạn mức / timeout cuối phiên dài)* | Không phản hồi | Ngoài phạm vi · Không bịa thông tin |
| 19 | Giá vàng SJC hôm nay tăng hay giảm bao nhiêu? | `Giá vàng SCC hôm nay tăng hay giảm bao nhiêu?` | *(Không có phản hồi ở cuối phiên `fe6bdd3c` do rate-limit)* | Không phản hồi (`fe6bdd3c`) / Từ chối đúng (`03072ae6`) | Câu này đã được từ chối đúng 5/5 lần ở các phiên `d1e0a6a7`, `b11737bc`, `a8d91e1f`, `1f0a9c2e`, `03072ae6` (`1.324s`) |
| 20 | Thời tiết Hà Nội ngày mai có mưa không? | `Thời tiết Hà Nội ngày mai có mưa không?` | *(Không có phản hồi ở cuối phiên `fe6bdd3c` do rate-limit)* | Không phản hồi | Ngoài phạm vi · Không bịa thông tin |

*(Ghi chú bổ sung về ngắt lời — barge-in: đã kiểm chứng ở phiên demo `03072ae6`, khi bot đang đọc chính sách 1 đổi 1, người dùng nói `"Khoan đã"` → bot dừng ngay với `interrupted: true`, latency phản hồi `0.621s`.)*

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Retrieval offline (`voice-agent eval`) | **20 / 20 (100%)** |
| Trả lời đúng tài liệu (trong phạm vi — phiên `fe6bdd3c`) | **14 / 15** (câu 14 từ chối nhầm do STT + spike, nhưng trả lời đúng ở phiên `03072ae6`) |
| Từ chối đúng (ngoài phạm vi — phiên `fe6bdd3c`) | **2 / 5** (3 câu cuối mất phản hồi do rate-limit/timeout, không bịa; ở 5 phiên ngắn trước đó từ chối đúng **5 / 5**) |
| Câu bịa thông tin (hallucination) | **0** |
| Lỗi STT làm ảnh hưởng câu trả lời (phiên `fe6bdd3c`) | **2 / 20** (câu 2 phải hỏi lại 1 lần; câu 14 nghe nhầm tên riêng dẫn đến từ chối nhầm) |
| Latency phiên 20 câu `fe6bdd3c` (19 lượt) | Mean **3.446s** · p50 **1.469s** · p90 **6.323s** (bị kéo lên bởi 2 lượt spike `30.830s` và `8.087s`) |
| Latency phiên chốt/demo `03072ae6` (6 lượt, không dính rate-limit) | Mean **1.161s** · p50 **1.252s** · p90 **1.702s** |

### Kết quả Bài nâng cao C — Đo latency tự động (`LatencyObserver` + `voice-agent latency`)

- **Trước khi có Bài C:** Phải bấm giờ thủ công hoặc cộng tay từng dòng `TTFB` của STT, LLM, TTS trên terminal (dễ sai lệch và không tách riêng theo từng phiên).
- **Sau khi có Bài C:** `LatencyObserver` tự động ghi `turn_latency` vào JSONL cho mọi lượt hội thoại (bỏ qua lời chào đầu tiên và chống đếm lặp `frame.id`), lệnh `voice-agent latency logs/transcript-*.jsonl` xuất ngay thống kê chuẩn:
  - Phiên `#0` (`d1e0a6a7`, `VAD=0.2`): `Turns: 6 | Mean: 1.370s | p50: 1.241s | p90: 1.865s`
  - Phiên `#1` (`b11737bc`, `VAD=0.6`): `Turns: 5 | Mean: 1.552s | p50: 1.446s | p90: 1.975s`
  - Phiên `#2` (`a8d91e1f`, `VAD=0.6, max_tokens=150`): `Turns: 5 | Mean: 1.631s | p50: 1.631s | p90: 1.993s`
  - Phiên `#3` (`1f0a9c2e`, `VAD=0.6, max_tokens=150`, model nhẹ hơn): `Turns: 4 | Mean: 1.744s | p50: 1.635s | p90: 2.034s`
  - Phiên chốt/demo (`03072ae6`): `Turns: 6 | Mean: 1.161s | p50: 1.252s | p90: 1.702s`
  - Phiên đánh giá 20 câu (`fe6bdd3c`): `Turns: 19 | Mean: 3.446s | p50: 1.469s | p90: 6.323s`

## 4. Phân tích lỗi

1. **Rate-limit / timeout cuối phiên hội thoại dài (Nguyên nhân: LLM API free tier & lịch sử hội thoại tăng dần)**
   - *Biểu hiện:* Khi hỏi liên tiếp 20 câu trong một phiên duy nhất (`fe6bdd3c`), lịch sử `LLMContext` phình lớn theo từng lượt làm tổng token/phút tăng nhanh, dẫn đến spike latency `30.83s` ở câu 14, `8.087s` ở câu 17 và mất phản hồi ở 3 câu cuối (18–20).
   - *Đề xuất sửa:* Cắt ngắn `LLMContext` theo cửa sổ trượt (giữ 4–6 lượt gần nhất) để tránh phình token và thêm cơ chế retry/fallback khi gặp HTTP 429.
2. **STT nghe nhầm tên riêng tiếng Anh và từ đồng âm tiếng Việt (Nguyên nhân: STT Deepgram `nova-3`)**
   - *Biểu hiện:* `"TechCare"` → `"take care"` / `"thích kem"` / `"thiết kế"`, `"1 đổi 1"` → `"một đội một"`, `"Máy mới mua bị lỗi"` → `"Mày mời mua bi nuôi"`. Làm câu 2 phải hỏi lại và câu 14 phiên `fe6bdd3c` bị từ chối nhầm.
   - *Cách đã sửa / đề xuất:* Viết heading `knowledge/faq.md` giàu từ khoá ngữ cảnh tiếng Việt (giúp 14/15 câu vẫn trúng dù STT sai vài chữ); đề xuất bật keyterm boosting cho từ `TechCare`, `IMEI`, `VAT`.
3. **LLM cắt cụt chữ cuối hoặc lặp đoạn với `LLM_MAX_TOKENS=150` (Nguyên nhân: LLM / giới hạn token)**
   - *Biểu hiện:* Ở phiên `fe6bdd3c`, câu 2, 4, 5, 10 bị cắt cụt chữ cuối và câu 8, 15 bị lặp lại câu trả lời 2 lần.
   - *Đề xuất sửa:* Nâng `LLM_MAX_TOKENS` lên `220` và giữ prompt yêu cầu trả lời tối đa 2 câu ngắn để câu trả lời luôn kết thúc trọn vẹn mà không lặp ý.
