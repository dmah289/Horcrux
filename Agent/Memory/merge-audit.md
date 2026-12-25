# merge-audit — kinh nghiệm

### Hai mốc cách xa không so được vì diff thô ngập đổi tên
`2026-10` · vấp 1 · đã đo
**Thấy:** cần chứng minh refactor không đổi thuật toán giữa hai commit cách xa; diff thô hàng chục nghìn dòng vì nhiều đợt đổi tên và dời thư mục. **Vì:** đổi tên và dời file che mọi thay đổi thật.
**Làm:** ghép cặp file bằng `git diff -M20%` rồi ghép tay phần còn lại · áp bảng đổi tên (lấy lại từ git history nếu Plan đổi tên đã xoá) lên bản cũ · diff bỏ `using` và khoảng trắng · **so riêng tập chuỗi ký tự** để đổi tên không che chuỗi · đọc tay mọi cặp còn lệch · hàm trùng tên ở hai namespace thì soát `using` từng file xem resolve về bản nào · prefab lọc guid, fileID nhưng **không** lọc `m_IsActive`, `m_Enabled`, `m_LocalPosition` (`workflow` › tra cứu › Nghiệm thu).

### Conflict dồn vào một nhóm file vì hai máy cùng tự sửa một sự cố
`2026-12` · vấp 1 · đã đo · đúng với repo dùng chung nhiều máy, mỗi máy có agent tự sửa công cụ khi nó hỏng
**Thấy:** bốn trong sáu file conflict (một script, ba tài liệu) và hai khối memory mới cùng kể một vụ: công cụ ngoài lên bản mới làm hỏng script. Mỗi máy tự chẩn đoán, sửa script, sửa tài liệu, ghi memory; bản sửa của máy kia đã nằm trong lần fetch 41 phút trước khi máy này commit bản của mình. **Vì:** khảo sát "có sẵn chưa" nhìn cây đang checkout, không nhìn commit remote đã fetch mà chưa merge.
**Làm:** tránh từ đầu theo `reuse-gate` › Có sẵn chưa; remote đã có commit sửa thì kéo về dùng. Lúc merge gặp dạng này: code lấy trọn một bản, không gộp hai hàm cùng việc, chỉ giữ thêm nhánh xử lý một bên có; tài liệu viết một câu bao cả hai số đo; hai khối memory cùng vụ thì tổng hợp ngay (`lessons` › Cổng ghi). Hai máy cùng nâng một bài học thành luật thì hai bản hay nằm ở hai file, hai mục khác nhau: git ghép sạch, `lines` không báo. Đọc cạnh nhau phần luật mỗi bên thêm (`git diff <base> <cha> -- <thư mục luật>`), xếp theo chủ đề chứ không theo file (đo 2026-12: bốn luật có hai bản, một bản không nằm trong khối conflict nào).

### Hai bên cùng sửa một lỗi của cùng công cụ, ghép xong chạy được mà ca của một bên hỏng
`2026-12` · vấp 1 · đã đo · đúng với conflict ở công cụ có selftest, mỗi bên tự sửa cùng triệu chứng
**Thấy:** hai nhánh cùng chống đếm trùng một bản ghi; bản ghép giữ cách của phía mình (khoá theo id), selftest phía kia đỏ ở ca hai bản ghi cùng id khác nội dung. **Vì:** mỗi bên chỉ thấy ca của mình; chọn một cách sửa là bỏ ca mà cách kia sinh ra để giữ.
**Làm:** lấy phía sửa rộng hơn làm nền rồi ghép phần riêng của phía còn lại; giữ ca selftest của **cả hai** bên và chạy trên bản ghép. Khoá cuối phải thoả mọi ca (ở đây: id kèm nội dung), không chọn theo bên.
