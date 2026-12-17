# localize — tra cứu

## Quy ước từng ngôn ngữ

**Sổ tay** — bộ quy ước cho game phổ thông, giọng thân mật. Game khác giọng thì đổi cột xưng hô, giữ các cột còn lại. Cả tám dòng
đã qua kiểm mù trên một game.

| | Tên vật | Xưng hô, nút | Dấu câu | Câu chèn tên |
|---|---|---|---|---|
| `de` | danh từ viết hoa, số ít, không mạo từ; từ ghép dài thì gạch ở ranh ghép | du | như tiếng Anh | né mạo từ theo giống; tên luôn viết hoa |
| `fr` | hoa chữ đầu, số ít, không mạo từ | tu | U+202F trước `!` `?` `:` | né mạo từ, tính từ hợp giống |
| `es` | như trên; bản chung thì chọn từ cả Tây Ban Nha và Mỹ Latin hiểu | tú | mở bằng `¡` `¿` | như trên |
| `pt` | như trên, theo Brazil | você, động từ mệnh lệnh | như tiếng Anh | như trên |
| `ru` | nguyên cách, số ít trừ từ chỉ có số nhiều; viết đủ `ё` | ты | như tiếng Anh | tên trong `«»`, nguyên cách, đứng sau một danh từ chung đã chia đúng (thẻ, ô); hoặc sau dấu hai chấm, `3×` |
| `ja` | chữ người thường viết, từ mượn katakana | rủ rê, không kính ngữ nặng; nút là danh từ hay động từ nguyên dạng | dấu rộng `！` `？`, không dấu cách | tên + `の` + danh từ chung, để từ đếm luôn là `つ` thay vì đổi theo vật |
| `ko` | danh từ trần, từ mượn theo chuẩn Hangul | đuôi `-요`; nút là danh từ hay đuôi `-기` | dấu Latin, có dấu cách | thêm danh từ chung hay số đếm `개` sau tên rồi mới tới trợ từ: trợ từ đổi theo âm cuối |
| `vi` | hoa chữ đầu, không "cái", "con"; từ cả hai miền hiểu | bỏ đại từ | như tiếng Anh | không vướng |

**Ngân sách chữ khi chưa đo được** — nhãn vừa một từ Latin 8 chữ ở 80% cỡ thì cùng cỡ ấy vừa khoảng 6 chữ Nga, 4 âm tiết Hàn, 4 ký tự Nhật mỗi dòng
(đo trên một nhãn chữ đậm). Một từ dùng lại ở nhiều nhãn thì tính theo nhãn hẹp nhất: thử vài từ ứng viên trong mọi nhãn đó một lượt rồi mới chọn.

## Brief

**Sổ tay** — mỗi ngôn ngữ một agent mới. Tài liệu phát và những thứ làm lượt kiểm mất giá trị: `docs/Editor/LocalizationImport.md` ›
Kiểm mù. Brief của người kiểm mù nói thêm:

- File nào được mở; cấm mở file khác kể cả khi hướng dẫn của repo bảo đọc trước; không dùng subagent.
- Xem hết hình, nghĩ ra từ của mình cho từng hình, rồi mới nhận danh sách tên.
- Chỗ hiện của câu tả bằng vị trí và hình trên màn (*hàng ô trống dưới bàn chơi*), không bằng chữ của câu gốc: câu gốc gọi nhầm thì cả người dịch
  lẫn người kiểm nhầm theo.
- "Số khác cũng hợp" chỉ ghi khi người chơi thật, thấy **một** hình và vài lựa chọn, sẽ lưỡng lự; không ghi vì hai thứ cùng loại.
- Vấn đề kèm câu tốt hơn, cùng cỡ độ dài. Đừng lịch sự, đừng bịa lỗi để tỏ ra chăm, đừng ghi sở thích.
- Không nói số lỗi mong đợi, không nói lượt trước ra gì.

Người soát màn nhận ảnh từng màn cạnh bản gốc, trả bảng *màn · chữ · lỗi · cỡ đo được so với bản gốc · nặng nhẹ*. Đo trên ảnh phóng, không
ước bằng mắt; khác biệt do trạng thái game (số, đồng hồ, pha hiệu ứng) thì bỏ qua.

Ghi xong và kiểm file tài liệu phát là có rồi mới mở agent, không cùng một lượt lệnh: lệnh chuẩn bị hỏng thì agent chạy trên thư mục trống.

**Số lượt:** tính sẵn hai lượt kiểm mù, lượt ba chỉ cho câu vừa sửa. Đo trên năm ngôn ngữ, khoảng 200 tên và 90 câu mỗi ngôn ngữ: lượt đầu không tên
nào ghép sai nhưng 16–21 câu có ghi chú; lượt hai với người mới còn 0–4. Ba ngôn ngữ sau, mỗi lần nghĩ ra câu hay hơn lại sửa một hai câu: thành
khoảng mười lượt nhỏ, lượt nào cũng cần người mới. Gom mọi chỗ muốn sửa, đo cỡ xong cả gói, rồi mới kiểm một lượt.
