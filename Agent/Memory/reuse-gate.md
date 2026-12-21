# reuse-gate — kinh nghiệm


### Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu
`2026-12` · vấp 1 · đọc tài liệu · đúng với collection quét field bằng reflection trên type thật (`GetType().GetFields(NonPublic | Instance)`)
**Thấy:** Plan chép nguyên field `private` từ partial lớp con (bản tạm) sang partial lớp gốc abstract; compile sạch, `plan_check` xanh, nhưng sau khi dời entry không được nạp: `Value` null, hệ ném ở lần dùng đầu. Gặp ở hai Plan liền nhau. **Vì:** reflection trên type con không trả field `private` của lớp cha; ở bản tạm field nằm ngay type con nên chạy. **Làm:** dời member từ lớp con lên lớp gốc thì soát mọi chỗ đọc nó bằng reflection, serialize, `SerializedObject` theo tên; field lưu ở lớp gốc dùng đúng mức truy cập các partial gốc có sẵn đang dùng (`protected internal`), comment vì sao. Đang nâng ① sửa gốc: `Plans/Horcrux_PersistenceBaseScan_Plan.md`; gõ xong thì xoá khối.

### Grep tìm mã nguồn package chạy quá giờ, hoặc không thấy
`2026-12` · vấp 2 · đã đo · đúng với package Unity cài qua UPM
**Thấy:** `grep -r` gộp `Packages Library/PackageCache Assets` để tìm chữ ký API của một package chạy quá hai phút, phải dừng; package cần tìm lại nằm ở `Packages/<tên>` (gói nhúng). Lần 2: `ls -d Packages/<tên> Library/PackageCache/<tên>@*` không ra gì vì gói nhúng nằm ở `Packages/<tên>@<hash>`; biến thư mục rỗng nên `grep -r <mẫu> $d` quét cả thư mục hiện tại, quá 120 s. **Vì:** `Library/PackageCache` chứa mọi package đã giải nén (108 thư mục ở dự án đo); gói nhúng là bất kỳ thư mục con nào của `Packages/` có `package.json`, tên thư mục tuỳ người chép; gói `file:` nằm ngoài cả hai.
**Làm:** xác định thư mục trước, theo glob chứ không theo tên đúng: `ls -d Packages/*<tên>* Library/PackageCache/*<tên>*` (mã 2 khi một vế không khớp là bình thường), đường `file:` đọc ở `Packages/manifest.json`; chặn biến rỗng trước khi grep (`: "${d:?không thấy package}"`). Cần quét nhiều package thì chạy nền. Đang đề xuất nâng ① sửa gốc: lệnh tra thư mục package theo `name` trong `package.json`.

### Khảo sát báo chưa có công cụ, sau mới thấy tài liệu tool đã có đúng hàm đó
`2026-12` · vấp 1 · đã đo · đúng với lệnh khảo sát nối `| head -<n>` sau bộ lọc
**Thấy:** grep bảng API của tài liệu tool tìm hàm chụp vật world, nối `head -12`, không thấy nên viết eval chụp tay (preview scene, camera, RenderTexture); hàm cần tìm nằm ở dòng thứ 14 của kết quả. **Vì:** `head` cắt sau khi lọc, kết quả rỗng và kết quả bị cắt trông như nhau.
**Làm:** lệnh khảo sát để kết luận "chưa có" thì không cắt dòng (hoặc in số dòng trước khi cắt); grep đúng tên member cần (`World(`, `Capture`) trước khi viết tay.

### Một việc dựng qua nhiều đợt, nhiều phiên sinh bản trùng và hai cách tính một khái niệm lệch nhau
`2026-12` · vấp 1 · đã đo · đúng với việc chia nhiều đợt hay phiên, mỗi đợt khảo sát phần nó chạm
**Thấy:** bảy đợt xong, selftest xanh đủ ca; lượt soát chéo cuối ra 35 điều: vòng đọc một file sự kiện chép ở sáu file (đợt sau thêm hai bản khi bốn bản đã có), ba bản hàm giờ, hai hàm màu giống hệt, một khoá cấu hình không ai đọc; hai module tính phạm vi của một màn khác nhau (một theo phần đầu, một theo chủ đề màn); năm lỗi chỉ lộ khi đọc chéo. **Vì:** khảo sát của mỗi đợt dừng ở module nó chạm; phép kiểm và đột biến của một đợt hỏi nó có bắt khi bỏ một bước, không hỏi hai nơi có tính cùng một điều không.
**Làm:** trước khi đọc, ghi một định dạng hay tính một khái niệm đã có tên (tên file, khoá), grep tên đó cả repo; có bản khác thì dùng hoặc gộp về module sở hữu nó (`horcrux.md` › Phân xử NT6 × NT2). Việc nhiều đợt kết bằng một lượt soát chéo trùng lặp, xung đột (`workflow` › tra cứu › Subagent). Đề xuất nâng ①: `repo_audit.py dupes` thêm chế độ tìm hàm Python trùng thân.
