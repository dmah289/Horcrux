# reuse-gate — kinh nghiệm

### Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu
`2026-12` · vấp 2 · đọc tài liệu · đúng với collection quét `GetType().GetFields(NonPublic | Instance)`
**Thấy:** dời field `private` từ con lên `abstract` base thì compile xanh nhưng runtime không nạp. **Vì:** `GetFields(NonPublic)` trên type con không thấy `private` của cha.
**Làm:** soát reflection/serialize trước khi nâng lên base; dùng `protected internal` như các partial gốc sẵn có (`Plans/Horcrux_PersistenceBaseScan_Plan.md`).

### Khảo sát báo chưa có công cụ, sau mới thấy tài liệu tool đã có đúng hàm đó
`2026-12` · vấp 1 · đã đo · đúng với lệnh khảo sát nối `| head -<n>`
**Thấy:** grep tài liệu nối `head -12` không thấy nên viết lại hàm chụp đã có ở dòng 14. **Vì:** `head` cắt bớt làm đầu ra trông như không có.
**Làm:** không cắt đuôi lệnh khảo sát khi tìm công cụ và grep theo động từ/tên member (`World(`, `Capture`).

### `Select-String -Path ".../**/*.cs"` trên PowerShell 5.1 bỏ sót file ở thư mục sâu hơn một tầng
`2026-12` · vấp 1 · đã đo · đúng với Windows PowerShell 5.1
**Thấy:** `Select-String -Path "dir/**/*.cs"` bỏ lọt file từ tầng sâu ≥ 2. **Vì:** PowerShell 5.1 không hỗ trợ globstar `**` mà coi như `*`.
**Làm:** dùng `Get-ChildItem -Path <thư mục> -Recurse -Filter "*.cs" | Select-String -Pattern <mẫu>`.

### Hai kho ở hai repo cùng giữ một loại tri thức, mỗi lần đổi phải sửa cả hai
`2026-12` · vấp 1 · đã đo · đúng với hai repo chép tri thức kèm test canh khớp
**Thấy:** chép tri thức sang repo thứ hai kèm test canh khớp làm hơn 40 file dính chéo, tốn công đồng bộ mãi. **Vì:** giữ hai nơi ghi thay vì một chủ sở hữu.
**Làm:** cần test canh hai kho khớp là dấu hiệu nhân bản — chọn một kho duy nhất rồi xoá bản kia (khác code buộc khớp runtime ở `horcrux.md` › Phân xử NT6 × NT2).

### Công cụ mới dính đúng giới hạn mà một bên gọi khác đã biết và né từ trước
`2026-12` · vấp 1 · đã đo · đúng với hàm/công cụ dùng chung nhiều caller
**Thấy:** một caller tự lách lỗi VFR của công cụ đọc video ở chỗ riêng, để ba caller khác vẫn ghi sai giây. **Vì:** vá cục bộ làm tưởng xong mà quên rà caller chung giả định.
**Làm:** thấy giới hạn ở công cụ chung thì kê ngay mọi caller để đo mức sai; chạm nặng thì sửa tận gốc và gỡ đoạn né cũ (`workflow` › tra cứu › Đo trước–sau).
