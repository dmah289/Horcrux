# reuse-gate — kinh nghiệm


### Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu
`2026-12` · vấp 1 · đọc tài liệu · đúng với collection quét field bằng reflection trên type thật (`GetType().GetFields(NonPublic | Instance)`)
**Thấy:** Plan chép nguyên field `private` từ partial lớp con (bản tạm) sang partial lớp gốc abstract; compile sạch, `plan_check` xanh, nhưng sau khi dời entry không được nạp: `Value` null, hệ ném ở lần dùng đầu. Gặp ở hai Plan liền nhau. **Vì:** reflection trên type con không trả field `private` của lớp cha; ở bản tạm field nằm ngay type con nên chạy. **Làm:** dời member từ lớp con lên lớp gốc thì soát mọi chỗ đọc nó bằng reflection, serialize, `SerializedObject` theo tên; field lưu ở lớp gốc dùng đúng mức truy cập các partial gốc có sẵn đang dùng (`protected internal`), comment vì sao. Đang nâng ① sửa gốc: `Plans/Horcrux_PersistenceBaseScan_Plan.md`; gõ xong thì xoá khối.

### Khảo sát báo chưa có công cụ, sau mới thấy tài liệu tool đã có đúng hàm đó
`2026-12` · vấp 3 · đã đo · đúng với lệnh khảo sát nối `| head -<n>` sau bộ lọc, và với công cụ được nêu tên mà không nêu cờ
**Thấy:** grep bảng API của tài liệu tool tìm hàm chụp vật world, nối `head -12`, không thấy nên viết eval chụp tay (preview scene, camera, RenderTexture); hàm cần tìm nằm ở dòng thứ 14 của kết quả. **Vì:** `head` cắt sau khi lọc, kết quả rỗng và kết quả bị cắt trông như nhau.
Lần 2: yêu cầu của bước việc có nêu lệnh liệt kê hàng đo, không nêu cờ lọc; agent viết tay script lọc theo field và cột mà lệnh ấy đã có đủ cờ. **Vì:** tên lệnh trần trông như chỉ in tất cả, nên không ai mở `-h`.
Lần 3: bản tóm của một công cụ cắt mỗi mục còn một dòng; agent viết hai script lục file nguồn để đọc trọn mục, trong khi công cụ có cờ in trọn mục theo số. **Vì:** output không nói cờ đó; đã sửa gốc ở công cụ ấy: bản tóm in cờ ở dòng cuối.
**Làm:** lệnh khảo sát để kết luận "chưa có" thì không cắt dòng (hoặc in số dòng trước khi cắt); grep đúng tên member cần (`World(`, `Capture`), chạy `-h` của lệnh gần nhất trước khi viết tay. Nơi giao việc nêu lệnh kèm cờ hay dùng; công cụ in bản rút gọn thì in luôn cờ lấy bản đầy đủ ngay trong output. Đề xuất nâng ③: `reuse-gate` › Có sẵn chưa, dòng "Script dùng một lần cũng là code" thêm "chạy `-h` của công cụ đang dùng trước".

### Một việc dựng qua nhiều đợt, nhiều phiên sinh bản trùng và hai cách tính một khái niệm lệch nhau
`2026-12` · vấp 1 · đã đo · đúng với việc chia nhiều đợt hay phiên, mỗi đợt khảo sát phần nó chạm
**Thấy:** bảy đợt xong, selftest xanh đủ ca; lượt soát chéo cuối ra 35 điều: vòng đọc một file sự kiện chép ở sáu file (đợt sau thêm hai bản khi bốn bản đã có), ba bản hàm giờ, hai hàm màu giống hệt, một khoá cấu hình không ai đọc; hai module tính phạm vi của một màn khác nhau (một theo phần đầu, một theo chủ đề màn); năm lỗi chỉ lộ khi đọc chéo. **Vì:** khảo sát của mỗi đợt dừng ở module nó chạm; phép kiểm và đột biến của một đợt hỏi nó có bắt khi bỏ một bước, không hỏi hai nơi có tính cùng một điều không.
**Làm:** trước khi đọc, ghi một định dạng hay tính một khái niệm đã có tên (tên file, khoá), grep tên đó cả repo; có bản khác thì dùng hoặc gộp về module sở hữu nó (`horcrux.md` › Phân xử NT6 × NT2). Việc nhiều đợt kết bằng một lượt soát chéo trùng lặp, xung đột (`workflow` › tra cứu › Subagent). Đề xuất nâng ①: `repo_audit.py dupes` thêm chế độ tìm hàm Python trùng thân.

### `Select-String -Path ".../**/*.cs"` trên PowerShell 5.1 bỏ sót file ở thư mục sâu hơn một tầng
`2026-12` · vấp 1 · đã đo · đúng với Windows PowerShell 5.1
**Thấy:** khảo sát tìm chuỗi bằng `Select-String -Path "dir/**/*.cs"` chỉ trả kết quả ở độ sâu 1, bỏ lọt file đúng ở độ sâu 2+ mà không báo lỗi. **Vì:** PowerShell 5.1 không có globstar `**`; nó mở rộng `**` như `*` một tầng thư mục.
**Làm:** duyệt đệ quy bằng `Get-ChildItem -Path <thư mục> -Recurse -Filter "*.cs" | Select-String -Pattern <mẫu>` trước khi kết luận chưa có.
