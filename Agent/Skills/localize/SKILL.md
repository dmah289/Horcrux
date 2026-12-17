---
name: localize
description: Dùng khi đưa chữ của game vào bảng dịch (kiểm kê chữ viết cứng, gắn key), khi dịch sang ngôn ngữ khác, soát bản dịch, đổi tên vật hay câu giao diện đã dịch mà không có người bản ngữ duyệt — kiểm kê từ thứ build kéo theo, dịch theo thứ người chơi thấy, kiểm bằng người không biết câu gốc, đo trên khung chữ thật.
---

# localize — bản dịch đúng khi người chơi làm đúng

Không có người bản ngữ duyệt thì người dịch không tự chấm được bài mình: đọc lại chỉ thấy ý đã biết. Bản dịch đạt khi **một
người không thấy câu gốc hiểu ra đúng việc phải làm**, không phải khi người dịch thấy ổn.

## Đưa chữ vào bảng dịch

- **Kiểm kê từ thứ build kéo theo**, không từ màn đã mở: prefab, scene, config, câu ghép trong code, chữ vẽ trong ảnh. Màn chưa mở là màn sót.
- **Mỗi chữ có một nơi quyết định:** nhãn cố định thì key nằm trên nhãn; chữ theo dữ liệu thì dữ liệu giữ key; câu có số thì code điền. Hai nơi
  cùng ghi một nhãn thì một nơi thắng mà không gì báo.
- **Tên gửi ra ngoài tách khỏi tên hiển thị:** tracking, save, khoá tra cứu giữ giá trị cũ, không đổi theo ngôn ngữ.
- **Xong khi có đủ hai bằng chứng:** chữ ngôn ngữ gốc ở mọi màn giống hệt trước khi gắn, và mọi chữ trên màn đều đến từ bảng dịch. Có một thì chưa
  xong: chữ viết cứng sót lại vẫn giống hệt bản cũ.

## Dịch từ thứ người chơi thấy

- **Nguồn dịch là màn hình, hình và hậu quả khi bấm**, không phải câu gốc. Tên của vật có hình thì dịch từ mô tả viết khi nhìn
  mọi hình của nó; cột ngữ cảnh, tên file hình là lời người khác viết, đối chiếu với hình trước khi tin.
- **Từ người thường nói khi thấy vật**, không phải từ điển. Va nhau thì ưu tiên: đúng với mọi hình → không lẫn với tên khác →
  thường nói → vừa khung. Ngắn mà sai hay gây lẫn thì không dùng.
- **Câu gốc cũng sai được:** nó gọi nhầm thứ trên màn thì dịch theo màn, báo developer, và soát lại mọi ngôn ngữ đã dịch theo nó.
- **Chốt danh sách ngôn ngữ và font trước khi dịch:** ngân sách chữ đo bằng chính font sẽ phát hành; font còn tạm thì ghi ngôn ngữ nào phải
  đo lại khi thay.
- **Chốt thuật ngữ và giọng trước câu đầu tiên:** một khái niệm một từ, một lối xưng hô cho cả ngôn ngữ.
- **Câu có chỗ chèn phải đúng với mọi giá trị chèn vào**, ở dạng gốc của nó: viết câu né giống, cách, trợ từ.
- **Biết khung rộng bao nhiêu trước khi dịch**, thành ngân sách chữ cho từ dài nhất và số dòng; dịch xong mới đo thì phải dịch lại.

## Mỗi vòng kiểm bắt một loại lỗi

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
- **Người kiểm nêu, người dịch phân xử:** ghi chú sở thích thì bác được, kèm lý do. Nhiều ngôn ngữ cùng nhầm một hình thì lỗi ở
  hình: báo developer, không đổi tên để vá.
- **Dừng khi lượt kiểm mù mới không còn lỗi làm người chơi hiểu sai**, không phải khi hết ghi chú.

## Thứ không đạt được thì ghi ra

Không có cách nói vừa đúng vừa đủ chỗ thì giữ bản đúng, ghi ngoại lệ kèm số đo và phương án thứ hai; không cắt cụt từ, không viết
tắt thứ người ta không viết tắt. Các vòng này không chắc bắt được từ đúng nghĩa mà lạ tai theo vùng: nói rõ điều đó khi báo đủ điều
kiện phát hành. Bật phát hành một ngôn ngữ là việc của developer.

Công cụ: kiểm kê chữ build mang, soát ô key `docs/Editor/LocalizationAudit.md` · nhập, sửa ô, kiểm mù `docs/Editor/LocalizationImport.md` · đo chữ trong khung so với câu gốc `docs/Editor/UIReskin.md` (`FitProblems`) ·
chữ nào trên màn không từ bảng dịch `docs/Editor/Probe.md` (`TextDump`) · màn cạnh màn `docs/Editor/VideoDemo.md` (`images --pair`).

## Tra cứu — `localize/reference.md`

| Chạm | Mục |
|---|---|
| bắt đầu một ngôn ngữ; viết câu có chỗ chèn tên | Quy ước từng ngôn ngữ |
| giao người kiểm mù, người soát màn; định số lượt kiểm | Brief |
