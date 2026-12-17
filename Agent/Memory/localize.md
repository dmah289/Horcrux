# localize — kinh nghiệm

### Soát ảnh chụp ghi "vừa khung, khoảng 75–80%", đo ra 61%
`2026-12` · vấp 1 · đã đo · đúng với chữ autosize: khung hẹp thì chữ tự nhỏ đi, không tràn
**Thấy:** người dịch xem ảnh từng màn cạnh bản gốc, ước một nhãn nút còn 75–80% cỡ câu gốc; đo trong khung prefab ra 61%. Cùng đợt, một câu sửa cho rõ nghĩa qua được kiểm mù, hiện đẹp ở popup cho xuống dòng, nhưng còn 70% ở màn khác dùng chung key mà khung chỉ một dòng. **Vì:** autosize giấu lỗi: không chữ nào bị cắt nên mắt chỉ thấy "vừa"; chữ của font dự phòng có bề rộng khác font gốc nên khó ước; một key nằm ở nhiều khung.
**Làm:** sau mỗi lần đổi chữ, chạy `FitProblems` (`docs/Editor/UIReskin.md`) ở mọi khung mà key đó xuất hiện; ảnh chụp để bắt chữ bị cắt, đè, xuống dòng xấu, không để ước cỡ.

### Đổi ô chữ trong config thành ô key, nhánh thiếu config từ chữ trống thành ném lỗi
`2026-12` · vấp 1 · suy luận · đúng với bảng dịch tra bằng `Dictionary`, config có giá trị dự phòng dựng bằng code
**Thấy:** hàm lấy config trả `new Config { … }` khi không tìm thấy; soát code trước khi biên dịch mới thấy các ô key trong đó là `null`. **Vì:** gán chữ `null` cho nhãn thì chỉ ra nhãn trống, còn `Dictionary.TryGetValue(null)` ném `ArgumentNullException`, màn dừng giữa lúc mở. Test soát ô key trên asset không thấy vì giá trị này không nằm trong asset nào.
**Làm:** đổi nghĩa một ô từ chữ sang key thì tìm mọi chỗ code tự dựng kiểu đó (`new`, `default`), đặt key rỗng để lỗi thành một dòng log và màn vẫn mở. Đang nâng ① sửa gốc: `Plans/Horcrux_Localization_Plan.md` coi key `null` như key lạ; dự án chuyển sang bản đó thì xoá khối.

### Danh sách chữ trình duyệt ghi "giữ nguyên", developer hiểu là không dịch
`2026-12` · vấp 1 · đã đo · đúng với bước chốt danh sách key trước khi gắn
**Thấy:** bốn câu gốc sai chính tả ghi "giữ nguyên"; developer trả lời "vẫn phải được dịch chứ", dù cả bốn đã có key. **Vì:** "giữ nguyên" vừa chỉ câu gốc không sửa, vừa chỉ chữ không đưa vào bảng.
**Làm:** danh sách chia theo việc sẽ xảy ra: có key (câu gốc sửa hay không là cột riêng) · không dịch, kèm lý do · không gắn vì người chơi không thấy. Câu gốc sai vẫn có key như mọi câu.

### Font ngôn ngữ mới đã chạy, ảnh không còn ô vuông, mà phần vừa dựng vẫn phải làm lại
`2026-12` · vấp 1 · đã đo · đúng với game thêm ngôn ngữ mà font gốc không có chữ, khi danh sách ngôn ngữ và font còn là giả định
**Thấy:** trong một đợt: font cắt theo chữ đang dùng, đủ test và tài liệu, rồi đổi sang bộ chữ phổ thông vì developer còn thêm nội dung; một ngôn ngữ giả định "chỉ nội bộ" được dựng hẳn tuỳ chọn miễn cảnh báo, rồi xoá vì developer cho phát hành; một font chọn vì có đủ chữ cái, vào game mới thấy mảnh, rộng hơn font gốc và không có ký hiệu tiền của chính nước đó, đành giữ làm bản tạm. **Vì:** ba câu hỏi nền chỉ được hỏi khi báo cáo cuối đợt; ảnh chụp chỉ nói về câu đang hiện, lúc đó là câu mẫu.
**Làm:** hỏi gom một lượt trước khi chạm font: ngôn ngữ nào phát hành · nội dung còn thêm không (còn thì khai bộ chữ phổ thông) · font của từng ngôn ngữ là bản chốt hay bản tạm. Chọn font theo thứ tự: đủ bộ chữ phổ thông và ký hiệu tiền (khai vào `Fonts` rồi **Kiểm lại**, `docs/Editor/LocalizationImport.md` › Font cắt) → đặt cạnh font gốc trên cùng một nhãn thật, so độ đậm và bề rộng → quyền nhúng vào app, file font không ghi thì hỏi developer → cỡ. Chốt font rồi mới dịch (`localize` › Dịch từ thứ người chơi thấy).
