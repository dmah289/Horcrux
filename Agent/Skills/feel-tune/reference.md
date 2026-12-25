# feel-tune — tra cứu

## Chọn công cụ

| Câu hỏi | Công cụ | Vào Play | Tài liệu (`docs/Editor/`) |
|---|---|---|---|
| vị trí, cỡ, sorting, bounds, override trong prefab | `PrefabDump` | không | `Probe.md` |
| refactor có giữ nguyên chuyển động | FeelTrace quay mốc → sửa → quay lại → `diff` | có | `FeelTrace.md` |
| chuyển động cao, lâu, vọt lố bao nhiêu | FeelTrace `stat` | có | `FeelTrace.md` |
| hiệu ứng nhịp chạy mấy nhịp, đỉnh tới đâu, scale và màu có cùng pha không | `SignalMeter` trong script `PlayProbe` | có | `Probe.md` |
| GC, batches, renderer bật mà không vẽ lúc diễn | FeelTrace | có | `FeelTrace.md` |
| một đoạn code tốn bao nhiêu ms, ở khâu nào, cấp phát mấy lần, giữ bao nhiêu bộ nhớ | `CostMeter` trong script đo | có | `Probe.md` |
| một hàm có cấp phát nhỏ | test PlayMode `Is.Not.AllocatingGCMemory`, không đọc GC theo frame (Editor có nền nhiễu) | có | `FeelTrace.md` |
| trạng thái nội bộ sau chuỗi thao tác; kiểm kịch bản nhiều ca; tái hiện luồng sau khi sửa | `PlayProbe` qua `playrun.sh` | có | `Probe.md` |
| một núm nên để bao nhiêu mà không hỏng hành vi đã chốt | kịch bản đo của dự án, mỗi biến thể in đủ mọi số canh, qua `playrun.sh --cmd` | có | `Probe.md` |
| luồng dừng giữa chừng, Play còn giữ nguyên | `console_digest.py` + `PlayProbe.Field` | đang Play | `Probe.md` |
| mất hình, lệch lớp, nháy ở một frame | `FrameSheet` | có | `Probe.md` |
| vật này lúc đè lúc bị che bởi vật kia; cặp nào trên màn có thứ tự vẽ không cố định | `SortTies`, chốt bằng `FrameSheet.CompareAsync` | có | `Probe.md` |
| vật đứng đâu trên màn, cách mép bao nhiêu, ở nhiều cỡ màn, nhiều máy | `ScreenBox` | có | `Probe.md` |
| màn đang hiện những chữ gì | `TextDump` | có | `Probe.md` |
| trên màn thật chữ nào không đến từ bảng dịch | `LocalizationProbe` | có | `LocalizationAudit.md` |
| một look ở vài giá trị thông số | `UICapture.Variants` | không | `UIReskin.md` |
| tiếng "không phát", to nhỏ lệch nhau | nguồn đang phát chưa (`PlayProbe.Field`), rồi audit độ to của catalog audio — file nhỏ hơn mặt bằng hàng chục dB nghe như không phát: sửa file, không sửa code | không | tài liệu hệ audio |
| FPS, giật, nóng máy chỉ thấy trên máy thật; build đang cài có bản sửa chưa | DeviceProbe | trên máy | `DeviceProbe.md` |
| chơi lại đúng chuỗi thao tác developer báo lỗi | DeviceProbe `record` rồi `play` | trên máy | `DeviceProbe.md` |
| event analytics, doanh thu quảng cáo của build thật | DeviceProbe `events` | trên máy | `DeviceProbe.md` |
| cảm giác, nhịp, "đã tay" | developer chơi thử | — | — |

Lệnh, cờ, mẫu script, hợp đồng đường tắt `*Probe` và cách đọc kết quả ở `docs/Editor/`.

## Công cụ hình, bố cục

| Câu hỏi | Công cụ | Tài liệu (`docs/Editor/`) |
|---|---|---|
| cây, override, wiring của prefab trước và sau khi sửa | `PrefabDump`, `PrefabAudit` | `Probe.md`, `UIReskin.md` |
| sửa, thay khối, tạo variant prefab | `PrefabEdit` | `UIReskin.md` |
| bố cục ngoài Play; một look ở vài giá trị; vật world | `UICapture` | `UIReskin.md` |
| dò dải màu, vùng chữ được phép nằm, lớp của chữ art, số lệch với demo, ghép ảnh cạnh nhau, fit vầng sáng | `DemoCompare` | `UIReskin.md` |
| chữ có tràn khung không, cả thư mục | `PrefabAudit.TextFit` | `UIReskin.md` |
| khung hay cỡ chữ vừa đổi: nhãn nào, chuỗi nào nhỏ đi, chỗ ngắt nào bỏ được | `TextFrameDiff` | `UIReskin.md` |
| chuyển chữ TMP sang UniText giữ kiểu viền bóng | `TmpToUniText` | `TmpToUniText.md` |
| atlas thiếu, trùng, trang thưa; art cũ object tắt còn giữ | `AtlasAudit`, `SpriteAtlasBuilder`, `HiddenArt` | `UIReskin.md`, `SpriteAtlasBuilder.md` |
| màn cần service, nhiều cỡ màn, nhiều máy; chọn, thêm máy Simulator; khung object trên màn | `playrun.sh` với `SIZES`, `ScreenBox` | `Probe.md` |
| video demo: lưới khung, đoạn động, bám vật ra thời lượng và ease, mốc từng lớp, so nhịp với bản quay Unity | `video_demo.py`; quay bản Unity bằng `FrameRecorder` | `VideoDemo.md`, `Probe.md` |
| hạt, Spine trên canvas (khi dự án dùng) | UIParticle, Spine | `docs/ToolUsage/UIParticle.md`, `Spine.md` |

## Tối ưu giữ nguyên hành vi

Cho hệ tất định (mô phỏng, thuật toán) có hành vi đã được developer chốt: nghiệm thu bằng trùng từng bit, không bằng
"trông giống". Chuyển động do tween, Animator thì dùng FeelTrace.

**Sổ tay** —

1. **Khoá mốc trước khi sửa:** mỗi bước ghi một dòng hash của toàn trạng thái theo đúng thứ tự (`Hash128.Compute`), qua
   nhiều kịch bản gồm cả ca hiếm và tải lớn nhất. Code gốc chạy hai lượt phải trùng nhau, không thì mốc chưa dùng được:
   thứ tự nạp, thứ tự lệnh đo trước đó cũng làm lệch, kể cả một object tắt rồi bật lại nên xuống cuối danh sách đăng ký.
   Script đổi tuỳ chọn Burst (như tắt kiểm tra an toàn) thì đặt `BurstCompiler.Options.EnableBurstCompileSynchronously =
   true` ngay trước đó, đo xong trả lại: không đặt thì lượt đầu chạy C# thường trong lúc Burst biên dịch lại, chậm hơn
   hơn 30 lần và lệch 315/320 bước vì làm tròn khác; đặt rồi thì lệch 0 (đo 2026-12).
2. **Đo cả khung rồi mới chọn chỗ sửa** (`CostMeter`): khâu chính, phần không marker nào bọc, phần vẽ, bước đột biến
   (sinh, xoá hàng loạt), lúc đứng yên. Hệ đã chạy Burst thì phần lợi lớn thường nằm ngoài lõi: vòng C# thường duyệt
   `NativeArray` để ghi dữ liệu vẽ hay xoá, sinh vật (đã đo: vòng ấy giảm 10–37 lần, lõi chỉ giảm 15–24%).
3. **Mỗi lần một ứng viên**, chạy lại phép so ngay; lệch thì bỏ hoặc xếp vào đề xuất kèm số, không giải thích là "sai số nhỏ".
   Đổi thứ tự cộng, gộp phép nhân, `-x` thay `0 - x` (số 0 âm) đều đổi bit. Ít phép tính hơn chưa chắc nhanh hơn
   (memory `math-physics`).
4. **Bỏ việc khi dữ liệu không đổi** (bản đếm sửa đổi, cờ bẩn) thì hash trạng thái không canh được: thêm phép kiểm dựng lại
   kết quả rồi so với thứ đang giữ ở mỗi khung thật, qua các ca đứng yên, đổi config, dời object, pause, chơi lại.
5. **Số trước–sau lấy ở cuối, hai bản xen kẽ** cùng lệnh, ít nhất hai vòng; không ghép số cũ đo hôm trước. Cùng code đã
   lệch tới 1,5 lần giữa hai lượt cách xa nhau.
6. **Số trong Editor chỉ xếp hạng ứng viên:** C# thường chạy Mono kèm kiểm tra an toàn nên phần lợi khi chuyển sang Burst
   có thể lớn hơn trên build IL2CPP *(suy luận)*. Kết luận về FPS chờ DeviceProbe trên máy thật, có bản gốc để so.
