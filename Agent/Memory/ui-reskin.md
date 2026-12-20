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

### Từ dài ngắt ở chỗ đặt ngắt mềm mà cuối dòng không có dấu gạch
`2026-12` · vấp 1 · đã đo · đúng với UniText 3 và U+00AD
**Thấy:** đặt U+00AD giữa từ ghép để chữ không bị co; UniText ngắt đúng chỗ, nhưng ảnh chụp ra hai nửa từ không dấu gạch, đọc như viết sai. Tài liệu đã ghi "gạch chỉ hiện khi ngắt thật" và script đo đã cộng bề rộng dấu gạch. **Vì:** chuẩn chữ quy định vẽ dấu gạch ở đó, nên cả tài liệu lẫn script lấy theo chuẩn mà chưa nhìn hình; bộ dàn chữ chỉ làm nửa "cho phép ngắt" và ẩn ký tự đó.
**Làm:** tính năng chữ lấy từ chuẩn (ngắt mềm, dấu cách không ngắt, chữ ghép) thì chụp một câu có dùng nó bằng `UICapture` trước khi viết vào tài liệu. Khi đo cỡ cho từ sẽ có dấu gạch, thay U+00AD bằng `-` để chừa chỗ. Trong code viết `\u00AD`, không dán ký tự vô hình.

### Tên ngắn hơn lại hiện nhỏ hơn tên dài trong cùng một khung
`2026-12` · vấp 1 · đã đo · đúng với UniText autosize có xuống dòng
**Thấy:** một từ 9 chữ cái bị co còn 80%, trong khi tên ba từ dài 12 ký tự vẫn đủ cỡ; ước theo tổng số chữ thì sai cả hai. **Vì:** autosize co tới khi từ dài nhất nằm nguyên trên một dòng; tổng độ dài chỉ ảnh hưởng số dòng.
**Làm:** muốn chữ to lên thì rút ngắn hay cho ngắt từ dài nhất. Nghiệm thu nhiều chuỗi bằng `PrefabAudit.FitTexts` (cỡ còn lại, từng dòng, tràn), không viết lại thuật toán co và không tự so `MeasureText` với khung: nó làm tròn bề rộng lên số nguyên, nên chữ đặt trong world (rộng một hai đơn vị) thì chuỗi nào cũng thành tràn.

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

### Dấu câu hay một từ ngắn rơi một mình xuống dòng sau
`2026-12` · vấp 1 · đã đo · đúng với UniText, nhãn tự xuống dòng
**Thấy:** câu dịch kết bằng một từ ngắn, xuống dòng ngay trước nó; khung chữ và cỡ đều đạt nên phép đo không báo, chỉ ảnh chụp lộ ra. **Vì:** dấu cách thường là chỗ được ngắt; dấu cách trước `!`, `?` của tiếng Pháp cũng vậy.
**Làm:** thay bằng dấu cách không ngắt: U+202F, vẽ hẹp bằng nửa dấu cách, trước dấu câu; U+00A0, rộng như dấu cách thường, giữa hai từ phải đi cùng nhau. Ký tự không nhìn thấy dễ rơi khi chép ô: bảng dịch CSV thì sửa và soát bằng `sheet_cells.py` (`docs/Editor/LocalizationImport.md`), nó in chúng thành mã.

### Đo chữ ngoài Play ném NullReference ở vài nhãn tắt, nhãn tắt khác vẫn đo được
`2026-12` · vấp 1 · đã đo · đúng với UniText, nhãn nằm trên object tắt trong prefab hay scene mở để đọc
**Thấy:** gán câu rồi đọc cỡ chữ: 553 nhãn tắt đo được với chữ thử, tới câu thật thì `Buffers` null; fixture của test cũng dùng chữ thử nên vẫn xanh khi bỏ bước bật nhãn. **Vì:** nhãn chưa từng bật thì chưa dựng dữ liệu dàn chữ, mà gán lại đúng câu đang ghi trong prefab là UniText không làm gì.
**Làm:** bật nhãn và các cha của nó trước khi đo rồi tắt lại ngay. Fixture của phép đo phải có một nhãn tắt ghi sẵn đúng câu sắp gán.

### Shader vẽ hình theo UV của sprite ra méo hay lệch
`2026-12` · vấp 1 · đọc tài liệu · đúng với sprite nằm trong Sprite Atlas
**Thấy:** shader glow bo góc tính hình từ UV quad. **Vì:** sprite trong atlas mang UV của vùng nó trong texture atlas, không chạy 0..1. **Làm:** sprite cho shader kiểu đó đặt ở thư mục ngoài mọi atlas, Mesh Type Full Rect; in `sprite.uv` để kiểm.
