---
name: localize
description: Dùng khi đưa chữ của game vào bảng dịch (kiểm kê chữ viết cứng, gắn key), khi dịch sang ngôn ngữ khác, soát hay sửa bản dịch, đổi tên vật hay câu giao diện đã dịch, thêm ngôn ngữ hay font.
---

# localize — bản dịch đúng khi người chơi làm đúng

Không có người bản ngữ duyệt thì người dịch không tự chấm được bài mình: đọc lại chỉ thấy ý đã biết. Bản dịch đạt khi **một
người không thấy câu gốc hiểu ra đúng việc phải làm**, không phải khi người dịch thấy ổn.

## Tư tưởng

### Đưa chữ vào bảng dịch

- **Kiểm kê từ thứ build kéo theo**, không từ màn đã mở: prefab, scene, config, câu ghép trong code, chữ vẽ trong ảnh. Màn chưa mở là màn sót.
- **Mỗi chữ có một nơi quyết định:** nhãn cố định thì key nằm trên nhãn; chữ theo dữ liệu thì dữ liệu giữ key; câu có số thì code điền. Hai nơi
  cùng ghi một nhãn thì một nơi thắng mà không gì báo.
- **Tên gửi ra ngoài tách khỏi tên hiển thị:** tracking, save, khoá tra cứu giữ giá trị cũ, không đổi theo ngôn ngữ.
- **Xong khi có đủ hai bằng chứng:** chữ ngôn ngữ gốc ở mọi màn giống hệt trước khi gắn, và mọi chữ trên màn đều đến từ bảng dịch. Có một thì chưa
  xong: chữ viết cứng sót lại vẫn giống hệt bản cũ.

### Dịch từ thứ người chơi thấy

- **Nguồn dịch là màn hình, hình và hậu quả khi bấm**, không phải câu gốc. Tên của vật có hình thì dịch từ mô tả viết khi nhìn
  mọi hình của nó; cột ngữ cảnh, tên file hình là lời người khác viết, đối chiếu với hình trước khi tin.
- **Từ người thường nói khi thấy vật**, không phải từ điển. Va nhau thì ưu tiên: đúng với mọi hình → không lẫn với tên khác →
  thường nói → vừa khung. Ngắn mà sai hay gây lẫn thì không dùng.
- **Soát câu gốc trên màn thật trước khi nhân ra các ngôn ngữ:** câu gọi nhầm thứ trên màn, hay hiểu được hai cách, thì mọi bản dịch sai theo.
  Báo developer sửa gốc trước; lộ ra khi đã dịch thì dịch theo màn và soát lại mọi ngôn ngữ.
- **Chốt danh sách ngôn ngữ và font trước khi dịch:** ngân sách chữ đo bằng chính font sẽ phát hành. Lấy font tạm thì
  nói trước cái giá: đổi font là đo lại mọi câu, câu không còn vừa thì dịch lại.
- **Chốt thuật ngữ và giọng trước câu đầu tiên:** một khái niệm một từ, một lối xưng hô cho cả ngôn ngữ.
- **Câu có chỗ chèn phải đúng với mọi giá trị chèn vào**, ở dạng gốc của nó: viết câu né giống, cách, trợ từ.
- **Biết khung rộng bao nhiêu trước khi dịch**, thành ngân sách chữ cho từ dài nhất và số dòng; dịch xong mới đo thì phải dịch lại.
- **Hiểu ngay trước, to sau.** Người ta nhận ra một từ bằng hình của cả từ: từ liền nhỏ hơn mà còn đọc được thì hơn từ to bị chẻ đôi. Chỉ ngắt
  ở chỗ mỗi nửa tự nó là từ quen và ghép lại vẫn ra đúng vật; không có chỗ đó thì để chữ co tới sàn đọc được, dưới sàn mới đổi từ hay ngắt gượng.
- **Cỡ chữ tính ở nơi người chơi đọc lần đầu;** nơi nhắc lại chỉ cần đủ nhận ra. Sàn đọc được do người chơi thử trên máy chốt. Nới sàn thì xét lại
  cả những tên từng phải chịu một từ kém rõ vì sàn cũ.

### Mỗi vòng kiểm bắt một loại lỗi

| Vòng | Bắt | Ai |
|---|---|---|
| **Kiểm mù** | sai nghĩa, hai nghĩa, hai tên cùng hợp một hình | người mới, không thấy câu gốc |
| **Nhìn hình** | tên không đúng với một hình nào đó | người dịch, ở tên trượt và mọi cặp dễ lẫn |
| **Máy và màn thật** | trùng, thiếu, ký tự font không có, chữ co, tràn, xuống dòng xấu | công cụ, rồi ảnh chụp từng màn cạnh bản gốc |

- **Chữ chỉ có lúc chạy** (giá trong store, tên, ngày giờ) không nằm trong bảng nên không phép kiểm bảng nào thấy: đặt mẫu của nhiều nước
  lên đúng nhãn sẽ hiện nó.
- **Sửa rồi thì đo lại cỡ, kiểm mù lại**, với người mới, kèm các tên dễ lẫn với tên vừa sửa: sửa một tên có thể làm tên khác sai.
- **So việc người chơi sẽ làm, không so chữ.** Câu đúng ngữ pháp mà người kiểm hiểu ra việc khác là câu trượt; sửa câu, không
  giải thích cho người kiểm.
- **Đọc lại như một người chơi bình thường:** ảnh đúng cỡ trên máy, liếc một lần. Phải ghép mảnh, đọc lại hay nghĩ tới từ khác trước là trượt, dù
  mọi số đo đều đạt.
- **Người kiểm nêu, người dịch phân xử:** ghi chú sở thích thì bác được, kèm lý do. Nhiều ngôn ngữ cùng nhầm một hình thì lỗi ở
  hình: báo developer, không đổi tên để vá.
- **Dừng khi lượt kiểm mù mới không còn lỗi làm người chơi hiểu sai**, không phải khi hết ghi chú.

### Thứ không đạt được thì ghi ra

Không có cách nói vừa đúng vừa đủ chỗ, hay buộc phải ngắt giữa một từ, thì giữ bản đúng, ghi ngoại lệ kèm số đo và phương án thứ hai; không cắt cụt từ, không viết
tắt thứ người ta không viết tắt. Các vòng này không chắc bắt được từ đúng nghĩa mà lạ tai theo vùng: nói rõ điều đó khi báo đủ điều
kiện phát hành. Bật phát hành một ngôn ngữ là việc của developer.

Công cụ: dựng hệ trong game mới `docs/Runtime/Localization/Localization.md` · nhập, sửa ô, kiểm mù `docs/Editor/LocalizationImport.md` · kiểm kê chữ
build mang, soát ô key và font, đo mọi nhãn ở mọi ngôn ngữ, tìm chữ trên màn không đến từ bảng `docs/Editor/LocalizationAudit.md` · màn cạnh màn
`docs/Editor/VideoDemo.md` (`images --pair`). Khung hay cỡ chữ trên màn đổi khi đã có bản dịch: `ui-reskin` › tra cứu › Đổi khung chữ.

## Tra cứu — `localize/reference.md`

| Chạm | Mục |
|---|---|
| đưa bản dịch vào một game từ đầu, hoặc nhận việc giữa chừng và cần biết còn thiếu gì | Trình tự cho một game |
| bắt đầu một ngôn ngữ; viết câu có chỗ chèn tên | Quy ước từng ngôn ngữ |
| bản dịch không vừa khung, ngắt dòng trong ô | Rút ngắn cho vừa khung |
| giao người kiểm mù, người soát màn; định số lượt kiểm | Brief |
