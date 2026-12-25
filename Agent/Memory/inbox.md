# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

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


### Script đo gọi model chạy trên GPU rất chậm và ăn gần hết bộ nhớ máy, trông như script giữ quá nhiều dữ liệu
`2026-12` · vấp 1 · đã đo · đúng với `onnxruntime-gpu` (provider CUDA), model có lớp cần khối nhớ gần nghìn MB
**Thấy:** một lượt đo ảnh mất hơn hai phút, chiếm tới 18 GB; nghi cache ảnh của script. Đo theo từng chặng thì bộ nhớ riêng của tiến trình nhảy từ 1,6 lên 14,6 GB ngay ở lần gọi model đầu tiên, trên card 12 GB. **Vì:** vùng nhớ CUDA của `onnxruntime` mặc định không có trần và nở gấp đôi mỗi lần thiếu, vượt VRAM thì chiếm bộ nhớ của máy.
**Làm:** đo bộ nhớ và thời gian theo chặng (nạp model, lần gọi đầu, phần tính của script) trước khi nghi cache. Vùng nhớ nở quá card thì đặt `gpu_mem_limit` cho phiên: thử vài trần, lấy mức trên trần thấp nhất còn chạy, so đầu ra từng pixel với bản khác trần. Script đo tự dừng khi bộ nhớ còn trống của máy xuống dưới vài GB; không đo lại cấu hình không trần, không chuyển sang CPU để so (cùng model chiếm hơn 17 GB). Phần tính còn lại đo theo hàm: hay gặp là tính cả bộ số trên cả ảnh rồi chỉ dùng một số.

### Bản ghi mang giá trị hay nguyên nhân không nguồn nào cho biết, việc sau đọc như đã đo
`2026-12` · vấp 1 · đã đo · đúng với script tự ghi bản ghi làm bằng chứng cho việc sau: nhật ký, số đo, kết quả nhập liệu
**Thấy:** bản ghi mới tự lấy số phiên bản của bản ghi trước, nên phép so hai lần đo báo "cùng phiên bản" khi chưa ai xác nhận; một số đo tụt được ghi luôn là "do máy khác", trong khi dữ liệu chỉ cho thấy nó tụt. Mọi phép kiểm xanh vì chúng canh đúng cách điền ấy. **Vì:** ô trống trông như thiếu sót, giá trị gần nhất trông như mặc định hợp lý; ghi xong thì không còn dấu nào phân biệt đo được với điền hộ.
**Làm:** không nguồn nào cho biết thì để trống; giá trị đã biết gần nhất chỉ hiện cạnh câu hỏi kèm nơi lấy, không ghi vào bản ghi. Phép so có một bên trống trả "chưa rõ", không trả đúng hay sai. Chữ kết luận nói điều đã đọc được; nguyên nhân là câu hỏi. Miền: `data-integrity`, memory đó sát trần nên chờ ở đây.

### Mục vừa tạo đã mang lịch sử, trạng thái của một mục cũ đã xoá
`2026-12` · vấp 1 · đã đo · đúng với tên hay id do code sinh, vừa đặt tên thư mục, file vừa làm khoá trong sổ ghi nối, save hay hệ ngoài
**Thấy:** việc mới nhận lại tên của một việc đã xong mà thư mục đã xoá; bước sau tra tên trong sổ ra "đã xong", lấy danh sách chưa ai duyệt của chính việc mới làm kết quả cũ; không lỗi nào báo. Đo trên 96 mục thật: 64 mục sẽ nhận lại tên cũ. **Vì:** hàm đặt tên chỉ tránh thứ đang có; thư mục xoá được, dòng sổ thì ở lại.
**Làm:** tên mới tránh cả mọi tên sổ còn giữ; bên đọc sổ soát dấu hoàn tất trên chính mục đó, không tin riêng chuyện trùng tên. Ca kiểm: tạo, xong, xoá, tạo lại. Miền: `data-integrity`, memory đó sát trần nên chờ ở đây.
