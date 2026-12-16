---
name: feel-tune
description: Dùng khi chỉnh, refactor hay dò lỗi feeling của game Unity — tween, trình diễn, hiệu ứng, nhịp, juice — hoặc đo GC, batches trong lúc trình diễn, hoặc dò một luồng runtime trong Play (treo, không chuyển màn, quảng cáo, popup kẹt) bằng trạng thái nội bộ, hoặc đo FPS, giật, CPU và chơi qua kịch bản trên máy Android thật đang cắm cáp. Chọn công cụ đo dựng sẵn trong Horcrux theo câu hỏi, thay vì viết script chạy ngầm mới mỗi lần.
---

# feel-tune — chỉnh feeling với công cụ dựng sẵn

Khi nào được vào Play, khi nào giao developer chơi thử:
`workflow` › Nghiệm thu. Số tinh chỉnh là nháp: `workflow` › tra cứu › Config nháp. Sửa theo `async-presentation`.

## Luật

- **Đo bằng công cụ dựng sẵn, chọn theo câu hỏi** (bảng dưới); thiếu thì mở rộng công cụ Horcrux, hoặc class đường tắt
  `*Probe` của dự án cho phần đưa game tới trạng thái cần đo (NT6). Dữ liệu thô không vào ngữ cảnh: trace đọc qua bản tóm,
  kết quả probe vài KB, ảnh là một sheet đã cắt và thu nhỏ (`horcrux.md` › Nạp ngữ cảnh › Ngân sách).
- **Refactor phải giữ chuyển động thì chứng minh bằng trace**, không bằng mắt — quay mốc **trước** khi sửa, frame rate
  khoá, kịch bản gõ qua đúng đường input thật, ghi mọi thuộc tính nhìn thấy của mọi entity. Chứng minh trace **tất định**
  trước (hai lần quay mốc 0 chênh) rồi mới so trước–sau. Trace chứng minh "không đổi", không thay chơi thử.
- **Luồng kẹt giữa chừng thì không dừng Play:** đọc console tới dòng cuối trước khi im, rồi đọc trạng thái hai bên chỗ đứt
  (hệ ngoài đã trả chưa, bên chờ còn sống không) — dừng Play là mất chính thứ cần nhìn.
- **Lỗi bố cục thì dump prefab trước**, không vào Play. Báo cáo số đo kèm tên file; phần cảm giác giao kịch bản chơi thử.

## Chọn công cụ theo câu hỏi

| Câu hỏi | Công cụ | Vào Play | Tài liệu |
|---|---|---|---|
| vị trí, cỡ, sorting, bounds, override trong prefab | `PrefabDump` | không | `Probe.md` |
| refactor có giữ nguyên chuyển động | FeelTrace quay mốc → sửa → quay lại → `diff` | có | `FeelTrace.md` |
| chuyển động cao, lâu, vọt lố bao nhiêu | FeelTrace `stat` | có | `FeelTrace.md` |
| một hiệu ứng nhịp có chạy đúng không: mấy nhịp, đỉnh tới đâu, scale và màu có cùng pha không | `SignalMeter` trong script `PlayProbe` | có | `Probe.md` |
| GC, batches, renderer bật mà không vẽ lúc diễn | FeelTrace `--gc` | có | `FeelTrace.md` |
| một hàm có cấp phát nhỏ | test PlayMode `Is.Not.AllocatingGCMemory`, không đọc GC theo frame (Editor có nền nhiễu) | có | `FeelTrace.md` |
| trạng thái nội bộ sau một chuỗi thao tác; kiểm kịch bản hành vi nhiều ca; tái hiện một luồng sau khi sửa | `PlayProbe` qua `playrun.sh` | có | `Probe.md` |
| luồng dừng giữa chừng, Play còn giữ nguyên | `console_digest.py` + `PlayProbe.Field` | đang Play | `Probe.md` |
| mất hình, lệch lớp, nháy ở một frame | `FrameSheet` | có | `Probe.md` |
| vật đứng đâu trên màn, cách mép bao nhiêu, ở nhiều cỡ màn, nhiều máy | `ScreenBox` | có | `Probe.md` |
| màn đang hiện những chữ gì, chữ nào không qua bảng dịch | `TextDump` | có | `Probe.md` |
| một look ở vài giá trị thông số | `UICapture.Variants` | không | `UIReskin.md` |
| tiếng "không phát", to nhỏ lệch nhau | nguồn đang phát chưa (`PlayProbe.Field`), rồi audit độ to của catalog audio — file nhỏ hơn mặt bằng hàng chục dB nghe như không phát: sửa file, không sửa code | không | tài liệu hệ audio |
| FPS, giật, nóng máy chỉ thấy trên máy thật; build đang cài có bản sửa chưa | DeviceProbe `play --fps-out`, `summary`, `threads` | trên máy | `DeviceProbe.md` |
| chơi lại đúng chuỗi thao tác developer báo lỗi | DeviceProbe `record` rồi `play` | trên máy | `DeviceProbe.md` |
| event analytics, doanh thu quảng cáo của build thật | DeviceProbe `events` | trên máy | `DeviceProbe.md` |
| cảm giác, nhịp, "đã tay" | developer chơi thử | — | — |

Tài liệu ở `docs/Editor/`: lệnh, cờ, mẫu script, hợp đồng của đường tắt `*Probe`, cách đọc kết quả.
