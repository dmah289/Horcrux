# merge-audit — kinh nghiệm

### Hai mốc cách xa không so được vì diff thô ngập đổi tên
`2026-10` · vấp 1 · đã đo
**Thấy:** cần chứng minh refactor không đổi thuật toán giữa hai commit cách xa; diff thô hàng chục nghìn dòng vì nhiều đợt đổi tên và dời thư mục. **Vì:** đổi tên và dời file che mọi thay đổi thật.
**Làm:** ghép cặp file bằng `git diff -M20%` rồi ghép tay phần còn lại · áp bảng đổi tên (lấy lại từ git history nếu Plan đổi tên đã xoá) lên bản cũ · diff bỏ `using` và khoảng trắng · **so riêng tập chuỗi ký tự** để đổi tên không che chuỗi · đọc tay mọi cặp còn lệch · hàm trùng tên ở hai namespace thì soát `using` từng file xem resolve về bản nào · prefab lọc guid, fileID nhưng **không** lọc `m_IsActive`, `m_Enabled`, `m_LocalPosition` (`workflow` › tra cứu › Nghiệm thu).

### Hai bên cùng sửa một lỗi của cùng công cụ, ghép xong chạy được mà ca của một bên hỏng
`2026-12` · vấp 1 · đã đo · đúng với conflict ở công cụ có selftest, mỗi bên tự sửa cùng triệu chứng
**Thấy:** hai nhánh cùng chống đếm trùng một bản ghi; bản ghép giữ cách của phía mình (khoá theo id), selftest phía kia đỏ ở ca hai bản ghi cùng id khác nội dung. **Vì:** mỗi bên chỉ thấy ca của mình; chọn một cách sửa là bỏ ca mà cách kia sinh ra để giữ.
**Làm:** lấy phía sửa rộng hơn làm nền rồi ghép phần riêng của phía còn lại; giữ ca selftest của **cả hai** bên và chạy trên bản ghép. Khoá cuối phải thoả mọi ca (ở đây: id kèm nội dung), không chọn theo bên.
