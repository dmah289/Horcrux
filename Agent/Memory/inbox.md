# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Câu hỏi có–không gửi model chấm trộn chiều: "có" lúc là lỗi, lúc là tốt
`2026-12` · vấp 1 · đã đo · đúng với một lượt gửi nhiều câu hỏi có–không cho model chấm ảnh hay chữ
**Thấy:** trong 151 ca, model trả "có" (lỗi) cho 5 ảnh tốt ở câu "mọi nút còn đủ viền chưa?", trong khi dòng bằng chứng của chính nó nói viền còn nguyên; viết lại để "có" là lỗi thì còn 0. **Vì:** các câu khác trong lượt đều hỏi "có lỗi không", câu lạc chiều bị đọc theo số đông *(suy luận)*.
**Làm:** mọi câu có–không trong một lượt hỏi cùng chiều, "có" luôn là lỗi và bắt kể tên ("có … nào không? kể tên"); khi chấm, đối chiếu câu trả lời với bằng chứng model đưa, hai bên chọi nhau là dấu hiệu câu hỏi sai chiều.

### File trong git sắp xoá còn sửa chưa commit
`2026-12` · vấp 1 · đã đo · đúng với dọn repo theo luật "xoá trong git thì lịch sử giữ"
**Thấy:** hai file của dự án thử sắp `git rm` mang sửa chưa commit của phiên trước (12 và 39 dòng: quyết định developer, bảng màu đã duyệt); `git rm -f` thì mất hẳn, lịch sử chỉ giữ bản commit cuối. **Vì:** "lịch sử giữ" chỉ đúng với bản đã commit; phần sửa dở nằm ngoài git như mọi dữ liệu máy.
**Làm:** trước khi `git rm`, `git status --short` các đường dẫn sẽ xoá; file `M` thì commit trạng thái hiện tại thành một commit riêng rồi mới xoá ở commit sau, hoặc đưa vào danh sách xoá ngoài git cho developer duyệt.

### Lượt đối chứng bỏ một phép kiểm làm selftest gọi dịch vụ thật
`2026-12` · vấp 1 · đã đo · đúng với selftest chạy chính CLI của nó trong tiến trình con, mà CLI ấy gọi model hay dịch vụ ngoài
**Thấy:** `MutateCheck` bỏ bước kiểm khung ảnh của một script gọi model sinh ảnh; selftest chạy CLI trong tiến trình con, trước đó dừng ở bước kiểm, nay đi tới lệnh gọi model thật trên PATH: hai lượt gọi thật (một ra ảnh), tốn hạn mức gói. **Vì:** đối chứng xoá đúng chặn đứng giữa selftest và provider; tiến trình con thừa kế PATH của máy.
**Làm:** selftest nào chạy CLI có gọi ngoài thì bịt môi trường tiến trình con (PATH chỉ thư mục Python) và tự đỏ khi vẫn thấy provider; trước một lượt đối chứng, soát ca nào xoá chặn đứng trước lệnh gọi ngoài.

### Selftest chép cả cây cho mỗi ca chạy chậm trên Windows, chuyển ca vào trong tiến trình không nhanh hơn
`2026-12` · vấp 1 · đã đo · đúng với Windows có quét chống virus lúc mở file, selftest dựng bản chép mới cho mỗi ca
**Thấy:** một selftest 24 ca, mỗi ca chép `Agent/` và `docs/` (~110 file) rồi chạy CLI, mất 17 s; chạy ca trong tiến trình thay CLI chỉ bớt dưới 1 s. cProfile: 6,5 s nằm ở `open`, ~1,7 ms mỗi lần, gần hết là lần mở đầu của file vừa chép; cùng file mở lại thì nhanh. **Vì:** file vừa ghi bị quét ở lần mở đầu *(suy luận từ số đo)*; mỗi ca có cây mới nên mọi lần mở đều là lần đầu.
**Làm:** đo bằng profiler trước khi chọn cách tăng tốc; ca chỉ sửa vài file thì dùng chung một bản chép, sửa rồi trả các file đó về bản gốc sau mỗi ca (so cỡ và mtime, xoá file mới), chỉ ca cần cây riêng (git, CLI thật) mới chép lại; đối chứng bỏ bước trả file phải làm selftest đỏ. Một lượt đọc cùng file nhiều lần thì nhớ nội dung trong lượt đó.
