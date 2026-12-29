# localize — tra cứu

## Trình tự cho một game

**Sổ tay** — thứ tự đã chạy trọn. Bước nào game đã có thì bỏ; cột phải là giá của việc làm sai thứ tự.

| # | Làm | Vì sao ở chỗ này |
|---|---|---|
| 1 | Hỏi gom một lượt: ngôn ngữ phát hành · nội dung còn thêm không · font từng ngôn ngữ là bản chốt hay tạm (chọn font đủ bộ chữ phổ thông, ký hiệu tiền, độ đậm/rộng cạnh font gốc, rõ quyền nhúng) · có màn chọn ngôn ngữ không | câu trả lời đổi cả font, bộ chữ lẫn phạm vi; hỏi ở cuối đợt thì dựng lại |
| 2 | Kiểm kê chữ build mang; chụp mọi màn và lưu chữ đang hiện làm bản "trước" | sửa code rồi thì không còn gì để chứng minh câu gốc không đổi. Mở ảnh xem trước khi tin: lớp phủ như quảng cáo thử che mất màn |
| 3 | Trình danh sách ba nhóm: có key · không dịch, kèm lý do · người chơi không thấy | phạm vi là của developer, duyệt một lần trên danh sách rẻ hơn gỡ key |
| 4 | Chốt thuật ngữ, câu dùng chung key, và khung hẹp nhất của từng câu | key chung mà một khung hẹp hơn hẳn thì cả các màn kia phải chịu câu ngắn: tách key lúc này rẻ |
| 5 | Soát câu gốc trên ảnh màn, nhờ cả người kiểm mù đọc bản gốc | một câu gốc sai nhân lên theo số ngôn ngữ |
| 6 | Viết phép soát ô key trước, rồi mới gắn key hàng loạt | gắn sai, gắn sót lộ ngay từng đợt; scene nạp qua bundle không nằm trong danh sách scene của build, phải quét theo thư mục |
| 7 | Dịch; đo cỡ cả gói ở mọi khung; kiểm mù; soát từng màn cạnh bản gốc | đo trước kiểm mù: câu phải rút ngắn thì lượt kiểm mù trước đó bỏ đi |
| 8 | Báo đủ điều kiện kèm thứ chưa kiểm được; developer bật phát hành | |

Font còn tạm thì ghi ngay ngôn ngữ nào dùng nó: thay font là làm lại phần đo của bước 7 cho các ngôn ngữ ấy.

## Quy ước từng ngôn ngữ

**Sổ tay** — bộ quy ước cho game phổ thông, giọng thân mật, đã qua kiểm mù. Game khác giọng thì đổi cột xưng hô, giữ các cột còn lại.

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

Số nhiều chỉ khi ngôn ngữ đó gọi nhóm vật bằng số nhiều (`Schuhe`, `Gafas`). Từ mượn tiếng Anh chỉ giữ khi người bản ngữ dùng hằng ngày.

## Rút ngắn cho vừa khung

**Sổ tay** — nhãn tự co thì **từ dài nhất** quyết định cỡ, không phải tổng độ dài. Mặc định là để từ liền trên một dòng và cho chữ co,
tới sàn đọc được. Chữ đã nhỏ đi thấy rõ mà chưa tới sàn thì chỉ ngắt khi hai nửa đều là từ quen, ghép lại vẫn ra đúng vật (`Regen-⏎schirm`,
`Video-⏎juegos`); nửa nào thành thứ khác (`Porte-⏎feuille` ra *mang* và *lá*) hay không thành từ (`Inter-⏎ruptor`) thì vẫn để liền.

Dưới sàn thì thử theo thứ tự:

1. Từ thông dụng ngắn hơn, khi không tên nào khác tranh nghĩa: `Schreibtischlampe` → `Lampe`.
2. Bỏ phần hình đã nói: `Sportbälle` → `Bälle`.
3. Ngắt ở ranh từ ghép: `Klima-⏎anlage`.
4. Ngắt ở âm tiết mà dòng đầu đã đủ đoán ra cả từ và không mảnh nào đọc thành từ khác; ghi ngoại lệ.

Ngắt là gõ dấu gạch thật rồi xuống dòng trong ô. Từ vốn viết có gạch thì không gõ xuống dòng, nhãn tự ngắt ở gạch đó khi cần: nhờ vậy `-⏎` trong
bảng chỉ còn một nghĩa là *mình đã chẻ từ này*, máy soát được chỗ chẻ thừa. Tên được chèn vào giữa câu thì không ngắt: dấu gạch hiện nguyên.

Không gõ dấu gạch ở tiếng Nhật, Hàn. Tiếng Hàn không ngắt trong từ. Tiếng Nhật không có dấu cách nên hết chỗ là nhãn **tự bẻ ở gần như mọi ký tự,
không báo gì** (trừ trước `ー`, kana nhỏ, dấu câu): `ラジ⏎オ`. Nối các ký tự của từ bằng U+2060 thì chữ co lại thay vì bẻ; tên hai từ thì tự xuống
dòng ở ranh từ rồi nối riêng từng dòng. Từ gần vừa khít bề ngang thì nối rồi vẫn bị bẻ, ở mọi ngôn ngữ: thêm U+00A0 và U+2060 ở cuối từ, rồi đo lại
`SplitsWord`. Lần đầu dùng thì chụp một ảnh, xem U+2060 không vẽ ra gì.

Giữ hai từ trên một dòng: nối bằng U+00A0. Tiếng Pháp dùng U+202F trước dấu câu: dấu cách thường thì `!` rơi một mình xuống dòng sau.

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

**Số lượt:** tính sẵn hai lượt kiểm mù, lượt ba chỉ cho câu vừa sửa. Gom mọi chỗ muốn sửa, đo cỡ xong cả gói, rồi mới kiểm một lượt: sửa
lẻ từng câu thì mỗi câu lại tốn một lượt với người mới.
