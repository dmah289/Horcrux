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
**Làm:** không dùng `HasCharacter` làm phép kiểm glyph; icon (mũi tên, dấu) vẽ bằng sprite, ví dụ sprite dựng sẵn `UI/Skin/DropdownArrow.psd` (`AssetDatabase.GetBuiltinExtraResource<Sprite>`), xoay để đổi hướng. Chữ UniText: `PrefabAudit.FitTexts` trả ký tự thiếu ở `Missing`, font hệ điều hành vẽ thay cũng tính là thiếu (`docs/Editor/UIReskin.md`).

### Thêm con vào hàng do LayoutGroup xếp, lưu xong chữ cạnh nó biến mất
`2026-12` · vấp 1 · đã đo · đúng với UI Text cũ tràn dọc `Truncate`, cha có LayoutGroup điều khiển cỡ con
**Thấy:** thêm icon vào hàng tiêu đề, prefab lưu sạch, wiring đúng; trong Play tiêu đề trống. **Vì:** đoán hàng xếp ngang theo hình, thật ra là `VerticalLayoutGroup` điều khiển cao con: icon thành một dòng nữa, chữ còn ~17 px, dưới cỡ một dòng, Text `Truncate` không vẽ dòng nào. Phép kiểm sau lưu chỉ in thứ tự con và wiring, không đo rect.
**Làm:** trước khi thêm, dump loại LayoutGroup và cờ `childControl…`, `childForceExpand…` của cha; icon trang trí không chiếm chỗ thì `LayoutElement.ignoreLayout`, neo tay, nới padding; sau lưu nạp lại prefab, `LayoutRebuilder.ForceRebuildLayoutImmediate` rồi in rect mọi con anh em — chữ thấp hơn một dòng là hỏng. Chạm tới nút không: `PlayProbe.ClickReceiver` (`docs/Editor/Probe.md`).

### Tắt `CanvasGroup.interactable` mà nút vẫn bấm được
`2026-12` · vấp 1 · đã đo · đúng với nút tự viết nhận `IPointerClickHandler` thẳng, không kế thừa `Selectable`
**Thấy:** thiết kế làm mờ một popup để nhìn xuyên định chặn nút bằng `interactable = false`; lớp nút của dự án nhận `IPointerClickHandler` thẳng, nên nút vô hình vẫn bấm được. **Vì:** chỉ `Selectable` (Button, Toggle…) đọc `interactable`; EventSystem vẫn raycast và gửi sự kiện tới mọi handler, chỉ `blocksRaycasts` cắt raycast.
**Làm:** chặn bằng `blocksRaycasts = false` trên nhóm; vùng con vẫn phải nhận chạm (vùng giữ, nút đóng) mang CanvasGroup riêng `ignoreParentGroups = true` — nó cũng bỏ qua alpha của cha, nên vùng đó trong suốt sẵn (Image alpha 0, raycast bật). Kiểm bằng `PlayProbe.HitAt` tại tâm nút lúc đang chặn (`docs/Editor/Probe.md`).

### Ảnh Game view chụp ngoài Play không có thay đổi vừa làm
`2026-12` · vấp 1 · đã đo · đúng với Editor không focus, chụp bằng lệnh chụp Game view của MCP
**Thấy:** eval thêm chữ vào canvas của scene đang mở rồi chụp Game view: ảnh vẫn là hình trước khi thêm, trông như chữ không vẽ được. **Vì:** Game view ngoài Play chỉ vẽ lại khi Editor có focus; lệnh chụp trả khung cũ *(suy luận)*.
**Làm:** ngoài Play chụp bằng `UICapture.Canvas` (`docs/Editor/UIReskin.md`): nó tự vẽ canvas qua camera tạm. Chụp xong mở lại scene từ đĩa, không lưu object thử.

### Đo chữ ngoài Play ném NullReference ở vài nhãn tắt, nhãn tắt khác vẫn đo được
`2026-12` · vấp 1 · đã đo · đúng với UniText, nhãn nằm trên object tắt trong prefab hay scene mở để đọc
**Thấy:** gán câu rồi đọc cỡ chữ: 553 nhãn tắt đo được với chữ thử, tới câu thật thì `Buffers` null; fixture của test cũng dùng chữ thử nên vẫn xanh khi bỏ bước bật nhãn. **Vì:** nhãn chưa từng bật thì chưa dựng dữ liệu dàn chữ, mà gán lại đúng câu đang ghi trong prefab là UniText không làm gì.
**Làm:** bật nhãn và các cha của nó trước khi đo rồi tắt lại ngay. Fixture của phép đo phải có một nhãn tắt ghi sẵn đúng câu sắp gán.

### Một từ gần vừa khít khung bị rớt chữ cuối xuống dòng, từ dài hơn thì co lại bình thường
`2026-12` · vấp 1 · đã đo · đúng với UniText tự co chữ (`TextProcessor.CacheEpsilon` = 0,001)
**Thấy:** trong vài trăm tên, chỉ hai tên cần cỡ khoảng 99,8–99,99% cỡ lớn nhất bị bẻ giữa từ. **Vì:** kết quả ngắt dòng được nhớ theo cỡ chữ, lệch dưới 0,001 coi là cùng cỡ, nên cỡ vừa co dùng lại chỗ ngắt của cỡ lớn nhất.
**Làm:** so chữ của từng dòng với ranh từ (`PrefabAudit.SplitsWord`), không chỉ nhìn tỉ lệ co. Đẩy từ ra khỏi khoảng đó bằng U+00A0 + U+2060 ở cuối; dấu cách mảnh U+200A thì font thường không có.

### Phép kiểm chữ của một ngôn ngữ xanh hay đỏ mà không liên quan tới chữ thật
`2026-12` · vấp 1 · đã đo · đúng với bộ font chỉ nạp font của các ngôn ngữ có trong bảng đang kiểm
**Thấy:** test đặt chữ Nhật vào cột ngôn ngữ khác để đo: ca phải đỏ lại xanh. **Vì:** bảng không có cột của ngôn ngữ đó nên font của nó không nạp, chữ đo bằng ô trống. **Làm:** chữ thử nằm đúng cột ngôn ngữ của nó; fixture đòi không ký tự nào thiếu trước khi tin số đo.

### Shader vẽ hình theo UV của sprite ra méo hay lệch
`2026-12` · vấp 1 · đọc tài liệu · đúng với sprite nằm trong Sprite Atlas
**Thấy:** shader glow bo góc tính hình từ UV quad. **Vì:** sprite trong atlas mang UV của vùng nó trong texture atlas, không chạy 0..1. **Làm:** sprite cho shader kiểu đó đặt ở thư mục ngoài mọi atlas, Mesh Type Full Rect; in `sprite.uv` để kiểm.

### Trang lướt ngang dừng lệch vài chục pixel khi kéo quá trang đầu hay cuối rồi nhả
`2026-12` · vấp 1 · đã đo · đúng với `HorizontalScrollSnap` của UIExtensions trên `ScrollRect` Elastic
**Thấy:** lướt giữa các trang đều về đúng chỗ, riêng kéo quá trang đầu rồi nhả thì thẻ đứng lệch ~26 px và không tự về. **Vì:** nhả
ở ngoài biên thì trang không đổi nên snap không chạy, còn quán tính của `ScrollRect` trôi tiếp qua đích rồi dừng ở đó.
**Làm:** đặt `ScrollRect.decelerationRate` = 0, để snap lo hết chuyển động sau khi nhả. Kiểm bằng `PlayProbe.SwipeAsync` ở cả hai
biên, đọc vị trí content bằng `SignalMeter.SettleAsync`; chỉ thử lướt giữa trang thì không thấy lỗi.

### Số trang lướt ngang đổi lúc chạy, còn một trang thì cả dải biến mất
`2026-12` · vấp 1 · đọc tài liệu · đúng với `HorizontalScrollSnap`, `VerticalScrollSnap` của UIExtensions
**Thấy:** ẩn bớt trang cho tới khi còn một thì content không hiện, vị trí là NaN. **Vì:** lúc bật, nó đặt vị trí bằng *trang hiện tại /
(số trang − 1)*, còn một trang là 0/0. **Làm:** để component tắt sẵn trong prefab, chỉ bật khi có từ hai trang; còn một trang thì tự đặt vị trí
content và khoá kéo.
