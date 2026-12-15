# ui-reskin — kinh nghiệm

### Đổi màu viền chữ phải sửa từng prefab
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** Đổi màu viền chữ phải sửa từng prefab. **Vì:** viền, bóng đặt thẳng trên component.
**Làm:** kiểu chữ là `StylePreset` dùng chung gắn vào Style Presets, như material preset của TMP.

### Cần nhìn một popup trong Play mà game boot hỏng hay bị màn loading che
`2026-12` · vấp 1 · đã đo · đúng với popup mở qua service, container do boot đăng ký
**Thấy:** vào Play qua công cụ nhiều lần mà service mở popup chưa đăng ký (lỗi khởi tạo hàng loạt, màn loading kẹt); lần mở được thì màn loading của scene khởi động vẫn đè lên popup. **Vì:** đường mở popup đi qua cả chuỗi boot, hỏng ở khâu nào cũng không tới popup; canvas loading vẽ trên cùng.
**Làm:** chỉ cần nhìn hình, hiệu ứng thì không chờ boot: trong Play `Instantiate` prefab vào canvas Overlay tạm (`sortingOrder` cao, Canvas Scaler giống canvas game), gán data, gọi hàm vào màn của popup (qua reflection nếu không public), chụp rồi huỷ canvas. Kiểm luồng mở thật (thứ tự, chờ đóng) thì vẫn đi đường boot.

### Hỏi font có glyph không thì ký tự nào cũng "có"
`2026-12` · vấp 1 · đã đo · đúng với font động của UI Text cũ (`Font.dynamic`)
**Thấy:** cần mũi tên, dấu đặc biệt trên chữ; `Font.HasCharacter` trả `true` cho cả chữ Hán trên font Latin. **Vì:** font động trả lời theo cả font dự phòng của hệ điều hành trên máy Editor; máy người chơi có thể không có font đó, glyph thành ô trống.
**Làm:** không dùng `HasCharacter` làm phép kiểm glyph; icon (mũi tên, dấu) vẽ bằng sprite, ví dụ sprite dựng sẵn `UI/Skin/DropdownArrow.psd` (`AssetDatabase.GetBuiltinExtraResource<Sprite>`), xoay để đổi hướng.


### Thêm con vào hàng do LayoutGroup xếp, lưu xong chữ cạnh nó biến mất
`2026-12` · vấp 1 · đã đo · đúng với UI Text cũ tràn dọc `Truncate`, cha có LayoutGroup điều khiển cỡ con
**Thấy:** thêm icon vào hàng tiêu đề, prefab lưu sạch, wiring đúng; trong Play tiêu đề trống. **Vì:** đoán hàng xếp ngang theo hình, thật ra là `VerticalLayoutGroup` điều khiển cao con: icon thành một dòng nữa, chữ còn ~17 px, dưới cỡ một dòng, Text `Truncate` không vẽ dòng nào. Phép kiểm sau lưu chỉ in thứ tự con và wiring, không đo rect.
**Làm:** trước khi thêm, dump loại LayoutGroup và cờ `childControl…`, `childForceExpand…` của cha; icon trang trí không chiếm chỗ thì `LayoutElement.ignoreLayout`, neo tay, nới padding; sau lưu nạp lại prefab, `LayoutRebuilder.ForceRebuildLayoutImmediate` rồi in rect mọi con anh em — chữ thấp hơn một dòng là hỏng. Chạm tới nút không: `PlayProbe.ClickReceiver` (`docs/Editor/Probe.md`).

### Tắt `CanvasGroup.interactable` mà nút vẫn bấm được
`2026-12` · vấp 1 · đã đo · đúng với nút tự viết nhận `IPointerClickHandler` thẳng, không kế thừa `Selectable`
**Thấy:** thiết kế làm mờ một popup để nhìn xuyên định chặn nút bằng `interactable = false`; lớp nút của dự án nhận `IPointerClickHandler` thẳng, nên nút vô hình vẫn bấm được. **Vì:** chỉ `Selectable` (Button, Toggle…) đọc `interactable`; EventSystem vẫn raycast và gửi sự kiện tới mọi handler, chỉ `blocksRaycasts` cắt raycast.
**Làm:** chặn bằng `blocksRaycasts = false` trên nhóm; vùng con vẫn phải nhận chạm (vùng giữ, nút đóng) mang CanvasGroup riêng `ignoreParentGroups = true` — nó cũng bỏ qua alpha của cha, nên vùng đó trong suốt sẵn (Image alpha 0, raycast bật). Kiểm bằng `PlayProbe.HitAt` tại tâm nút lúc đang chặn (`docs/Editor/Probe.md`).
