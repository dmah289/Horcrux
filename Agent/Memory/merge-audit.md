# merge-audit — kinh nghiệm

### Hai mốc cách xa không so được vì diff thô ngập đổi tên
`2026-10` · vấp 1 · đã đo
**Thấy:** diff thô giữa hai mốc xa phình hàng chục nghìn dòng do nhiều đợt đổi tên và dời thư mục. **Vì:** thay đổi định danh che lấp thay đổi thuật toán thật.
**Làm:** ghép cặp bằng `git diff -M20%`, áp bảng đổi tên lên bản cũ rồi diff bỏ `using`/khoảng trắng; so riêng tập chuỗi literal, soát resolve `using` của hàm trùng tên và giữ `m_IsActive`, `m_Enabled`, `m_LocalPosition` khi lọc YAML prefab (`workflow` › tra cứu › Nghiệm thu).

### Conflict dồn vào một nhóm file vì hai máy cùng tự sửa một sự cố
`2026-12` · vấp 1 · đã đo · đúng với repo chung nhiều máy cùng tự sửa công cụ hỏng
**Thấy:** nhiều file conflict và hai khối memory trùng nhau vì hai máy cùng tự vá một lỗi công cụ dù bản vá kia đã nằm sẵn trên upstream sau `fetch`. **Vì:** khảo sát chỉ nhìn cây đang checkout mà bỏ qua commit trên `@{upstream}`.
**Làm:** kiểm upstream trước khi sửa (`reuse-gate` › tra cứu › Khảo sát); khi merge thì chọn trọn một bản code kèm nhánh thiếu của bên kia, gộp gọn memory (`lessons` › Cổng ghi) và so `git diff <base> <cha> -- <thư mục luật>` theo chủ đề để bắt luật nâng trùng ở hai file khác nhau.

### Hai bên cùng sửa một lỗi của cùng công cụ, ghép xong chạy được mà ca của một bên hỏng
`2026-12` · vấp 1 · đã đo · đúng với conflict ở công cụ có selftest
**Thấy:** chọn cách sửa của một nhánh làm đỏ ca selftest mà nhánh kia viết thêm. **Vì:** mỗi nhánh chỉ thấy ca lỗi của mình nên điều kiện khoá của một bên chưa bao hàm ca bên kia.
**Làm:** lấy nhánh sửa tổng quát hơn làm nền, ghép điều kiện riêng của nhánh còn lại và giữ nguyên selftest của **cả hai** bên để chạy xanh trên bản gộp.
