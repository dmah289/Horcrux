# feel-tune — tra cứu

## Chọn công cụ

| Câu hỏi | Công cụ | Vào Play | Tài liệu (`docs/Editor/`) |
|---|---|---|---|
| vị trí, cỡ, sorting, bounds, override trong prefab | `PrefabDump` | không | `Probe.md` |
| refactor có giữ nguyên chuyển động | FeelTrace quay mốc → sửa → quay lại → `diff` | có | `FeelTrace.md` |
| chuyển động cao, lâu, vọt lố bao nhiêu | FeelTrace `stat` | có | `FeelTrace.md` |
| hiệu ứng nhịp chạy mấy nhịp, đỉnh tới đâu, scale và màu có cùng pha không | `SignalMeter` trong script `PlayProbe` | có | `Probe.md` |
| GC, batches, renderer bật mà không vẽ lúc diễn | FeelTrace | có | `FeelTrace.md` |
| một hàm có cấp phát nhỏ | test PlayMode `Is.Not.AllocatingGCMemory`, không đọc GC theo frame (Editor có nền nhiễu) | có | `FeelTrace.md` |
| trạng thái nội bộ sau chuỗi thao tác; kiểm kịch bản nhiều ca; tái hiện luồng sau khi sửa | `PlayProbe` qua `playrun.sh` | có | `Probe.md` |
| một núm nên để bao nhiêu mà không hỏng hành vi đã chốt | kịch bản đo của dự án, mỗi biến thể in đủ mọi số canh, qua `playrun.sh --cmd` | có | `Probe.md` |
| luồng dừng giữa chừng, Play còn giữ nguyên | `console_digest.py` + `PlayProbe.Field` | đang Play | `Probe.md` |
| mất hình, lệch lớp, nháy ở một frame | `FrameSheet` | có | `Probe.md` |
| vật này lúc đè lúc bị che bởi vật kia; cặp nào trên màn có thứ tự vẽ không cố định | `SortTies`, chốt bằng `FrameSheet.CompareAsync` | có | `Probe.md` |
| vật đứng đâu trên màn, cách mép bao nhiêu, ở nhiều cỡ màn, nhiều máy | `ScreenBox` | có | `Probe.md` |
| màn đang hiện những chữ gì, chữ nào không qua bảng dịch | `TextDump` | có | `Probe.md` |
| một look ở vài giá trị thông số | `UICapture.Variants` | không | `UIReskin.md` |
| tiếng "không phát", to nhỏ lệch nhau | nguồn đang phát chưa (`PlayProbe.Field`), rồi audit độ to của catalog audio — file nhỏ hơn mặt bằng hàng chục dB nghe như không phát: sửa file, không sửa code | không | tài liệu hệ audio |
| FPS, giật, nóng máy chỉ thấy trên máy thật; build đang cài có bản sửa chưa | DeviceProbe | trên máy | `DeviceProbe.md` |
| chơi lại đúng chuỗi thao tác developer báo lỗi | DeviceProbe `record` rồi `play` | trên máy | `DeviceProbe.md` |
| event analytics, doanh thu quảng cáo của build thật | DeviceProbe `events` | trên máy | `DeviceProbe.md` |
| cảm giác, nhịp, "đã tay" | developer chơi thử | — | — |

Lệnh, cờ, mẫu script, hợp đồng đường tắt `*Probe` và cách đọc kết quả ở `docs/Editor/`.
