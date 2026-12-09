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
