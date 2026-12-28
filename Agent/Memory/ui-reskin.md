# ui-reskin — kinh nghiệm

### Đổi màu viền chữ phải sửa từng prefab
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** đổi màu viền chữ phải sửa tay từng prefab. **Vì:** viền và bóng đặt trực tiếp trên từng component.
**Làm:** gom kiểu chữ thành `StylePreset` dùng chung gắn vào Style Presets.

### Cần nhìn một popup trong Play mà game boot hỏng hay bị màn loading che
`2026-12` · vấp 1 · đã đo · đúng với popup mở qua service do chuỗi boot đăng ký
**Thấy:** vào Play không mở được popup do kẹt boot hoặc bị canvas loading đè lên. **Vì:** đường mở thật phụ thuộc trọn chuỗi khởi tạo và canvas loading có `sortingOrder` cao nhất.
**Làm:** chỉ kiểm hình/hiệu ứng thì `Instantiate` thẳng prefab vào canvas Overlay tạm (`sortingOrder` cao, cùng `CanvasScaler`), bơm data chụp rồi huỷ; kiểm luồng mở thật vẫn đi qua boot.

### Hỏi font có glyph không thì ký tự nào cũng "có"
`2026-12` · vấp 1 · đã đo · đúng với font động của UI Text cũ (`Font.dynamic`)
**Thấy:** `Font.HasCharacter` trả `true` cho cả chữ Hán trên font Latin. **Vì:** font động hỏi lan sang font dự phòng của hệ điều hành máy Editor (máy người chơi không có sẽ hiện ô trống).
**Làm:** không tin `HasCharacter` của font động; vẽ mũi tên/ký hiệu bằng sprite, còn chữ UniText kiểm thiếu glyph qua `PrefabAudit.FitTexts` (`docs/Editor/UIReskin.md`).

### Thêm con vào hàng do LayoutGroup xếp, lưu xong chữ cạnh nó biến mất
`2026-12` · vấp 1 · đã đo · đúng với UI Text `Truncate` nằm dưới `LayoutGroup` ép cỡ con
**Thấy:** thêm icon vào hàng tiêu đề làm chữ biến mất khi Play dù wiring sạch. **Vì:** cha là `VerticalLayoutGroup` chia lại chiều cao làm rect chữ thấp hơn một dòng nên `Truncate` ẩn hẳn.
**Làm:** dump loại `LayoutGroup` và các cờ `childControl…` trước khi thêm; gắn `LayoutElement.ignoreLayout` cho icon trang trí, rồi `ForceRebuildLayoutImmediate` kiểm chiều cao chữ và `PlayProbe.ClickReceiver` (`docs/Editor/Probe.md`).

### Tắt `CanvasGroup.interactable` mà nút vẫn bấm được
`2026-12` · vấp 1 · đã đo · đúng với nút cài `IPointerClickHandler` trực tiếp không kế thừa `Selectable`
**Thấy:** đặt `interactable = false` trên `CanvasGroup` nhưng nút con vẫn nhận chạm. **Vì:** chỉ `Selectable` đọc `interactable`; EventSystem vẫn bắn sự kiện raycast tới `IPointerClickHandler`.
**Làm:** chặn bằng `blocksRaycasts = false` (nhánh con cần nhận chạm thì gắn `CanvasGroup` riêng bật `ignoreParentGroups = true`), kiểm bằng `PlayProbe.HitAt` (`docs/Editor/Probe.md`).

### Ảnh Game view chụp ngoài Play không có thay đổi vừa làm
`2026-12` · vấp 1 · đã đo · đúng với chụp Game view qua MCP khi Editor không focus
**Thấy:** sửa canvas bằng eval rồi chụp Game view vẫn ra khung hình cũ. **Vì:** Game view ngoài Play không vẽ lại khi Editor mất focus.
**Làm:** ngoài Play chụp qua `UICapture.Canvas` (`docs/Editor/UIReskin.md`), xong nạp lại scene từ đĩa.

### Đo chữ ngoài Play ném NullReference ở vài nhãn tắt, nhãn tắt khác vẫn đo được
`2026-12` · vấp 1 · đã đo · đúng với UniText trên object đang tắt
**Thấy:** gán câu thật lên nhãn UniText đang tắt bị null `Buffers` dù gán chữ thử vẫn đo được. **Vì:** nhãn chưa từng bật chưa dựng buffer, mà gán chuỗi trùng nguyên chữ lưu sẵn trong prefab bị bỏ qua không rebuild.
**Làm:** bật tạm nhãn và chuỗi cha trước khi đo rồi tắt lại; fixture test phải có nhãn tắt mang sẵn đúng câu sắp đo.

### Một từ gần vừa khít khung bị rớt chữ cuối xuống dòng, từ dài hơn thì co lại bình thường
`2026-12` · vấp 1 · đã đo · đúng với UniText tự co chữ (`TextProcessor.CacheEpsilon` = 0,001)
**Thấy:** từ cần co ở mức 99,8–99,99% cỡ tối đa bị bẻ rớt ký tự cuối thay vì co gọn. **Vì:** cache ngắt dòng gộp cỡ lệch dưới `0,001` nên dùng lại điểm ngắt của cỡ chưa co.
**Làm:** soát bằng `PrefabAudit.SplitsWord` thay vì chỉ nhìn tỉ lệ co; đẩy ra ngoài vùng epsilon bằng `U+00A0` + `U+2060` ở cuối.

### Phép kiểm chữ của một ngôn ngữ xanh hay đỏ mà không liên quan tới chữ thật
`2026-12` · vấp 1 · đã đo · đúng với bộ font chỉ nạp theo cột ngôn ngữ có trong bảng
**Thấy:** nhét chữ Nhật vào cột ngôn ngữ khác để thử thì phép đo tràn chữ vẫn xanh giả. **Vì:** font tiếng Nhật không được nạp nên chuỗi được đo bằng kích thước ô trống.
**Làm:** đặt chữ thử đúng cột ngôn ngữ và bắt buộc số ký tự thiếu bằng 0 trước khi tin kích thước đo.

### Shader vẽ hình theo UV của sprite ra méo hay lệch
`2026-12` · vấp 1 · đọc tài liệu · đúng với sprite đóng vào Sprite Atlas
**Thấy:** shader tính hiệu ứng bo góc/glow từ UV `0..1` bị méo hình. **Vì:** sprite nằm trong atlas mang UV vùng con của trang atlas chứ không phải `0..1`.
**Làm:** đặt sprite ngoài mọi thư mục đóng atlas, bật `Mesh Type = Full Rect` và kiểm `sprite.uv`.

### Trang lướt ngang dừng lệch vài chục pixel khi kéo quá trang đầu hay cuối rồi nhả
`2026-12` · vấp 1 · đã đo · đúng với `HorizontalScrollSnap` (UIExtensions) trên `ScrollRect` Elastic
**Thấy:** kéo quá biên trang đầu/cuối rồi nhả làm trang dừng lệch ~26 px. **Vì:** chỉ số trang không đổi nên snap không kích hoạt, còn quán tính của `ScrollRect` đẩy trôi qua đích.
**Làm:** đặt `ScrollRect.decelerationRate = 0` và kiểm kéo lố cả hai biên bằng `PlayProbe.SwipeAsync` + `SignalMeter.SettleAsync`.

### Số trang lướt ngang đổi lúc chạy, còn một trang thì cả dải biến mất
`2026-12` · vấp 1 · đọc tài liệu · đúng với `HorizontalScrollSnap`, `VerticalScrollSnap` của UIExtensions
**Thấy:** khi lọc còn đúng 1 trang thì toàn bộ dải biến mất vì toạ độ thành `NaN`. **Vì:** lúc bật component chia `trang / (tổng − 1)` sinh `0 / 0`.
**Làm:** tắt sẵn component trong prefab, chỉ bật khi có ≥ 2 trang; còn 1 trang thì tự đặt vị trí content và khoá kéo.
