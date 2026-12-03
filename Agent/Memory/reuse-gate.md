# reuse-gate — kinh nghiệm


### Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu
`2026-12` · vấp 1 · đọc tài liệu · đúng với collection quét field bằng reflection trên type thật (`GetType().GetFields(NonPublic | Instance)`)
**Thấy:** Plan chép nguyên field `private` từ partial lớp con (bản tạm) sang partial lớp gốc abstract; compile sạch, `plan_check` xanh, nhưng sau khi dời entry không được nạp: `Value` null, hệ ném ở lần dùng đầu. Gặp ở hai Plan liền nhau. **Vì:** reflection trên type con không trả field `private` của lớp cha; ở bản tạm field nằm ngay type con nên chạy. **Làm:** dời member từ lớp con lên lớp gốc thì soát mọi chỗ đọc nó bằng reflection, serialize, `SerializedObject` theo tên; field lưu ở lớp gốc dùng đúng mức truy cập các partial gốc có sẵn đang dùng (`protected internal`), comment vì sao. Đang nâng ① sửa gốc: `Plans/Horcrux_PersistenceBaseScan_Plan.md`; gõ xong thì xoá khối.

### Grep tìm mã nguồn package chạy quá giờ, hoặc không thấy
`2026-12` · vấp 1 · đã đo · đúng với package Unity cài qua UPM
**Thấy:** `grep -r` gộp `Packages Library/PackageCache Assets` để tìm chữ ký API của một package chạy quá hai phút, phải dừng; package cần tìm lại nằm ở `Packages/<tên>` (gói nhúng). **Vì:** `Library/PackageCache` chứa mọi package đã giải nén (108 thư mục ở dự án đo); gói nhúng và gói `file:` không nằm ở đó.
**Làm:** xác định thư mục package trước rồi grep đúng thư mục đó: `ls -d Packages/<tên> Library/PackageCache/<tên>@*`, đường `file:` đọc ở `Packages/manifest.json`. Cần quét nhiều package thì chạy nền.
