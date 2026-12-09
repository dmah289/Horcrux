# reuse-gate — kinh nghiệm


### Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu
`2026-12` · vấp 1 · đọc tài liệu · đúng với collection quét field bằng reflection trên type thật (`GetType().GetFields(NonPublic | Instance)`)
**Thấy:** Plan chép nguyên field `private` từ partial lớp con (bản tạm) sang partial lớp gốc abstract; compile sạch, `plan_check` xanh, nhưng sau khi dời entry không được nạp: `Value` null, hệ ném ở lần dùng đầu. Gặp ở hai Plan liền nhau. **Vì:** reflection trên type con không trả field `private` của lớp cha; ở bản tạm field nằm ngay type con nên chạy. **Làm:** dời member từ lớp con lên lớp gốc thì soát mọi chỗ đọc nó bằng reflection, serialize, `SerializedObject` theo tên; field lưu ở lớp gốc dùng đúng mức truy cập các partial gốc có sẵn đang dùng (`protected internal`), comment vì sao. Đang nâng ① sửa gốc: `Plans/Horcrux_PersistenceBaseScan_Plan.md`; gõ xong thì xoá khối.

### Grep tìm mã nguồn package chạy quá giờ, hoặc không thấy
`2026-12` · vấp 2 · đã đo · đúng với package Unity cài qua UPM
**Thấy:** `grep -r` gộp `Packages Library/PackageCache Assets` để tìm chữ ký API của một package chạy quá hai phút, phải dừng; package cần tìm lại nằm ở `Packages/<tên>` (gói nhúng). Lần 2: `ls -d Packages/<tên> Library/PackageCache/<tên>@*` không ra gì vì gói nhúng nằm ở `Packages/<tên>@<hash>`; biến thư mục rỗng nên `grep -r <mẫu> $d` quét cả thư mục hiện tại, quá 120 s. **Vì:** `Library/PackageCache` chứa mọi package đã giải nén (108 thư mục ở dự án đo); gói nhúng là bất kỳ thư mục con nào của `Packages/` có `package.json`, tên thư mục tuỳ người chép; gói `file:` nằm ngoài cả hai.
**Làm:** xác định thư mục trước, theo glob chứ không theo tên đúng: `ls -d Packages/*<tên>* Library/PackageCache/*<tên>*` (mã 2 khi một vế không khớp là bình thường), đường `file:` đọc ở `Packages/manifest.json`; chặn biến rỗng trước khi grep (`: "${d:?không thấy package}"`). Cần quét nhiều package thì chạy nền. Đang đề xuất nâng ① sửa gốc: lệnh tra thư mục package theo `name` trong `package.json`.

### Phép đo lặp lại được viết tay mỗi lượt, trong khi Horcrux có thước cho đúng câu hỏi đó
`2026-12` · vấp 1 · đã đo · đúng với công cụ khác ngôn ngữ với việc đang làm (thước C# Editor, pipeline Python)
**Thấy:** nghiệm thu một prefab so với ảnh đã duyệt được viết tay bằng Python ba lượt (trung bình theo kênh, tự dò lề ảnh chụp 0–8 px), trong khi `DemoCompare.Diff` theo khối đã có và đã ghi lề đó; số hai cách không so được với nhau. Cùng phiên, đối chứng "selftest có đỏ khi bỏ bước" làm bằng `sed` ra bản sao, trong khi `MutateCheck` có sẵn. **Vì:** khảo sát dừng ở công cụ cùng ngôn ngữ với pipeline đang sửa; tài liệu công cụ xếp theo tên tool, không theo câu hỏi.
**Làm:** trước một phép đo, đối chứng hay chụp, grep `docs/Editor/*.md` theo *câu hỏi* (lệch ảnh, đột biến, chụp), không theo ngôn ngữ; phép đo lặp lần hai thì thành một lệnh dựng trên thước sẵn có.
