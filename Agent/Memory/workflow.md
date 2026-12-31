# workflow — kinh nghiệm

### `git status` sạch của dự án chủ che submodule đang bẩn
`2026-11` · vấp 1 · đã đo · đúng với công cụ là submodule
**Thấy:** `git status` ở dự án chủ sạch dù submodule còn file sửa dở. **Vì:** dự án chủ chỉ báo khi mã commit checkout của submodule đổi.
**Làm:** kiểm riêng cây làm việc bên trong từng submodule (`git -C <submodule> status --short`) trước khi sửa để khoanh đúng file chạm (`workflow` › tra cứu › Git).

### Ca mẫu mới lấy từ dữ liệu thật đỏ dưới một phép kiểm cũ từng được miễn
`2026-12` · vấp 1 · đã đo · đúng với bộ phép kiểm có lịch sử miễn
**Thấy:** mẫu trích từ dữ liệu thật đỏ ở phép kiểm cũ; gọt mẫu cho qua sẽ làm giả mẫu. **Vì:** phép kiểm cũ từng đỏ oan trên dữ liệu đó và đã được miễn.
**Làm:** giữ nguyên dữ liệu thật; tra lịch sử miễn để sửa phép kiểm cũ hoặc hỏi chọn mẫu khác.

### File mới tạo bằng lệnh shell ghi đè mất file cùng tên đang được git theo dõi
`2026-12` · vấp 1 · đã đo · đúng với tạo file qua shell/Python
**Thấy:** ghi file mới từ shell đè mất file sẵn có (`git status` hiện `M` thay vì `??`). **Vì:** shell ghi thẳng không qua cổng đọc-trước-khi-ghi.
**Làm:** kiểm `git ls-files <đường>` trước; thấy `M` thì khôi phục `HEAD` ngay.

### Phép kiểm vừa viết đỏ nhẹ trên một ca thật, tự hạ mức chặn thành cảnh báo
`2026-12` · vấp 1 · đã đo · đúng với ngưỡng/mức báo đã chốt thiết kế
**Thấy:** gặp ca thật lố ngưỡng 2%, agent tự hạ từ chặn xuống cảnh báo cho xanh. **Vì:** quên mức nghiêm đã duyệt sau compact.
**Làm:** đối chiếu thiết kế đã duyệt trước khi đổi ngưỡng/mức; đã chốt thì giữ và báo developer (`workflow` › Dừng và hỏi).

### Bản cũ của script đo ra nhanh hơn bản mới vì chết ngay lúc nạp
`2026-12` · vấp 1 · đã đo · đúng với bấm giờ tiến trình con
**Thấy:** bản cũ chép lẻ chạy nhanh hơn vì nổ lỗi import thoát sớm mã 1. **Vì:** bấm giờ bỏ qua mã thoát và `stderr`.
**Làm:** kiểm mã thoát = 0 và `stderr` khi bấm giờ, lấy bản cũ theo trọn cây (`git worktree` / `archive`).

### Lỗi xuất hiện ngay sau khi đổi cách chạy bị quy nhầm cho chính cách chạy mới
`2026-12` · vấp 1 · đã đo · đúng với lỗi có mã riêng trong log
**Thấy:** vừa bật chạy song song gặp lỗi GPU liền vội bỏ, dù chạy lẻ đường cũ vẫn nổ y hệt do cỡ ảnh. **Vì:** quy cho thay đổi gần nhất mà không đối chứng đường cũ.
**Làm:** tra mã lỗi và chạy đúng input đó trên đường cũ trước khi kết luận.

### Việc do script tự mở nằm chờ nhiều ngày mà mọi bảng trạng thái đều báo đang chạy
`2026-12` · vấp 1 · đã đo · đúng với luồng tự sinh việc kế tiếp
**Thấy:** việc tự sinh nằm chết vì bảng hiển thị chung là "đang chạy". **Vì:** thiếu chủ khởi động và không tách trạng thái "chưa bắt đầu".
**Làm:** gắn chủ khởi động khi sinh việc kế và tách riêng trạng thái "chưa bắt đầu".

### Developer hỏi "sao lâu vậy", câu trả lời nêu một nguyên nhân chỉ đo ở một quãng
`2026-12` · vấp 1 · đã đo · đúng với việc chậm kéo qua nhiều lượt, nhiều lệnh
**Thấy:** lệnh chạy lâu gấp nhiều lần bình thường mà agent chờ im, tới khi được hỏi lại quy cho số bất thường đo ở quãng khác dù hơn nửa thời gian là chờ trả lời hoặc kẹt ở bước trước đó. **Vì:** gán con số lạ đầu tiên làm nguyên nhân mà không xếp giờ từng quãng của cả việc và thiếu mốc báo sớm khi lệnh kéo dài.
**Làm:** lệnh chạy quá ba lần lượt trước thì báo ngay đã chạy bao lâu và đang đứng ở đâu; khi tìm nguyên nhân chậm thì xếp giờ trước (`workflow` › tra cứu › Học cách triển khai) để nguyên nhân phủ đúng quãng chậm, phần chưa phủ ghi "chưa rõ".

### RAM máy cạn dần qua nhiều giờ làm với agent, cộng mọi tiến trình vẫn thiếu hàng chục GB
`2026-12` · vấp 1 · đã đo · đúng với Windows 10.0.26300.10251, Claude desktop bản MSIX 20.3155.2.0
**Thấy:** 77 giờ mất 35 GB; giảm RAM của test, của tiến trình không đụng tới phần này, chỉ khởi động lại máy mới trả. **Vì:** Windows giữ lại bộ nhớ nhân mỗi lần tiến trình do app mở chạm file qua thư mục nối trong `AppData`, mà môi trường uv dựng bằng `--python 3.14` chạy qua đúng loại thư mục nối đó.
**Làm:** chạy `memory_audit.py report` xem RAM nằm ở tiến trình hay ở nhân trước khi tối ưu; dựng môi trường, đặt thư mục nối theo `docs/Editor/MemoryAudit.md` › Nguồn rò đã biết; Windows hay app lên bản mới thì chạy `repro`, hết rò thì xoá khối này.

### Số trước–sau tốt lên hẳn ngay sau khi đổi cả cách làm lẫn thang chấm
`2026-12` · vấp 1 · đã đo · đúng với tỉ lệ đạt, tỉ lệ lỗi do người hay model chấm
**Thấy:** tỉ lệ hàng bị chấm sai giảm từ 21% xuống 7%, suýt thành kết luận "bản nháp tốt gấp ba". **Vì:** cùng đợt đó thang chấm có thêm mức "đúng nhưng nên sửa", lỗi nhẹ rời khỏi cột "sai"; gộp lại thì còn 17%.
**Làm:** trước khi báo số tốt lên, xem thang chấm, mẫu, loại hàng có đổi theo không; quy hai bên về cùng thang rồi mới so (`workflow` › tra cứu › Đo trước–sau).

### Phép chạy lại trên dữ liệu thật vẫn xanh khi một bước ghi hỏng file khác
`2026-12` · vấp 1 · đã đo · đúng với bộ kiểm so đầu ra với bản mốc
**Thấy:** cấy lỗi cho một bước ghi sai sổ chung, 167 lượt chạy lại vẫn xanh. **Vì:** bộ kiểm chỉ so những nơi nó biết bước ấy ghi vào; file ngoài danh sách sai thì không ai so.
**Làm:** kê đủ nơi một bước ghi ra, cấy một lỗi vào từng nơi và đòi đỏ trước khi tin bộ kiểm (`workflow` › tra cứu › Nghiệm thu).
