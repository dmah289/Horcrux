# reuse-gate — kinh nghiệm


### Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu
`2026-12` · vấp 1 · đọc tài liệu · đúng với collection quét field bằng reflection trên type thật (`GetType().GetFields(NonPublic | Instance)`)
**Thấy:** Plan chép nguyên field `private` từ partial lớp con (bản tạm) sang partial lớp gốc abstract; compile sạch, `plan_check` xanh, nhưng sau khi dời entry không được nạp: `Value` null, hệ ném ở lần dùng đầu. Gặp ở hai Plan liền nhau. **Vì:** reflection trên type con không trả field `private` của lớp cha; ở bản tạm field nằm ngay type con nên chạy. **Làm:** dời member từ lớp con lên lớp gốc thì soát mọi chỗ đọc nó bằng reflection, serialize, `SerializedObject` theo tên; field lưu ở lớp gốc dùng đúng mức truy cập các partial gốc có sẵn đang dùng (`protected internal`), comment vì sao. Đang nâng ① sửa gốc: `Plans/Horcrux_PersistenceBaseScan_Plan.md`; gõ xong thì xoá khối.

### Khảo sát báo chưa có công cụ, sau mới thấy tài liệu tool đã có đúng hàm đó
`2026-12` · vấp 1 · đã đo · đúng với lệnh khảo sát nối `| head -<n>` sau bộ lọc
**Thấy:** grep bảng API của tài liệu tool tìm hàm chụp vật world, nối `head -12`, không thấy nên viết eval chụp tay (preview scene, camera, RenderTexture); hàm cần tìm nằm ở dòng thứ 14 của kết quả. **Vì:** `head` cắt sau khi lọc, kết quả rỗng và kết quả bị cắt trông như nhau.
**Làm:** lệnh khảo sát để kết luận "chưa có" thì không cắt dòng (hoặc in số dòng trước khi cắt); grep đúng tên member cần (`World(`, `Capture`). Nơi giao việc nêu lệnh kèm cờ hay dùng; công cụ in bản rút gọn thì in luôn cờ lấy bản đầy đủ ngay trong output.

### Cả việc đo bằng script tự viết, cuối việc mới mở tài liệu runner đo có sẵn
`2026-12` · vấp 2 · đã đo · đúng với phiên có skill của harness cho sẵn mẫu chạy script trong Editor
**Thấy:** qua năm vòng chỉnh, agent viết khoảng bốn chục script tạm (probe C#, shell vào–thoát Play, ghép ảnh) ở thư mục tạm, tự `sleep` chờ Play, mất một lượt đo vì hết giờ mặc định 60 s của lệnh chạy script; bảng chọn công cụ nêu runner Play của Horcrux đã nằm trong context năm lần, tài liệu của nó không được mở lần nào. **Vì:** skill điều khiển Editor của harness đưa sẵn mẫu "viết file, chạy entry point" nên làm tiếp theo mẫu đó; phép đo tự bước mô phỏng nên không giống dòng nào trong bảng *(suy luận)*. Lần hai: bảy script chụp cửa sổ Editor tự viết reflection, tự bấm nút dù có `PlayProbe.Field`, `WindowProbe.Click`.
**Làm:** trước script đo đầu tiên, mở tài liệu công cụ mà bảng chọn công cụ chỉ và ghi nó thiếu gì cho phép đo này; thiếu thì mở rộng công cụ. Kịch bản đo đặt vào dự án ngay từ script đầu: thư mục tạm bị dọn, và số của vòng sau chỉ so được khi chạy cùng một script.

### Một việc dựng qua nhiều đợt, nhiều phiên sinh bản trùng và hai cách tính một khái niệm lệch nhau
`2026-12` · vấp 2 · đã đo · đúng với việc chia nhiều đợt hay phiên, mỗi đợt khảo sát phần nó chạm
**Thấy:** bảy đợt xong, selftest xanh đủ ca; lượt soát chéo cuối ra 35 điều: vòng đọc một file sự kiện chép ở sáu file (đợt sau thêm hai bản khi bốn bản đã có), ba bản hàm giờ, hai hàm màu giống hệt, một khoá cấu hình không ai đọc; hai module tính phạm vi của một màn khác nhau (một theo phần đầu, một theo chủ đề màn); năm lỗi chỉ lộ khi đọc chéo. Lần 2: một tầng dựng trong một phiên, có bảng khảo sát, vẫn chép hai vòng lặp và ba dáng hàng dữ liệu từ chính module nó import; mọi phép kiểm xanh. **Vì:** khảo sát của mỗi đợt dừng ở module nó chạm; phép kiểm và đột biến của một đợt hỏi nó có bắt khi bỏ một bước, không hỏi hai nơi có tính cùng một điều không.
**Làm:** trước khi đọc, ghi một định dạng hay tính một khái niệm đã có tên (tên file, khoá), grep tên đó cả repo; có bản khác thì dùng hoặc gộp về module sở hữu nó (`horcrux.md` › Phân xử NT6 × NT2). Việc nhiều đợt kết bằng một lượt soát chéo trùng lặp, xung đột (`workflow` › tra cứu › Subagent). Máy canh cho nửa bản trùng: `repo_audit.py dupes --py` trên thư mục vừa chạm, chạy trước lượt soát chéo (`docs/Editor/RepoAudit.md`); trên ca lần 2 nó ra vòng chép file và ba dáng hàng, không ra hai vòng tìm id viết khác nhau — một khái niệm tính hai cách vẫn là grep tên và đọc chéo.

### `Select-String -Path ".../**/*.cs"` trên PowerShell 5.1 bỏ sót file ở thư mục sâu hơn một tầng
`2026-12` · vấp 1 · đã đo · đúng với Windows PowerShell 5.1
**Thấy:** khảo sát tìm chuỗi bằng `Select-String -Path "dir/**/*.cs"` chỉ trả kết quả ở độ sâu 1, bỏ lọt file đúng ở độ sâu 2+ mà không báo lỗi. **Vì:** PowerShell 5.1 không có globstar `**`; nó mở rộng `**` như `*` một tầng thư mục.
**Làm:** duyệt đệ quy bằng `Get-ChildItem -Path <thư mục> -Recurse -Filter "*.cs" | Select-String -Pattern <mẫu>` trước khi kết luận chưa có.

### Hai kho ở hai repo cùng giữ một loại tri thức, mỗi lần đổi phải sửa cả hai
`2026-12` · vấp 1 · đã đo · đúng với hai hệ khác repo mà một bên đọc, trích hay trỏ vào bên kia
**Thấy:** bên đọc chép nguyên văn câu của bên kia rồi dựng phép kiểm đỏ khi lệch, giữ selftest "hợp đồng đọc" trên kho thật của bên kia, trỏ sang bằng tiêu đề khối, soi lại tên vai trò và tên nhóm; hơn 40 file của bên đọc nhắc tới bên kia. Developer: *"mất công phải đồng bộ với nhau mà đây là điều tối kỵ, không nên làm cho các hệ thống"*. **Vì:** lúc thiết kế chọn "một bộ đọc, hai chỗ ghi" để khỏi dời tri thức; giá đồng bộ trả ở mọi lần đổi sau. **Làm:** phép kiểm canh hai bản khớp nhau là dấu hiệu đang có hai bản. Ở Thiết kế hỏi *kho nào giữ loại tri thức này*, chọn một, dời phần kia vào rồi xoá; không dựng bộ đọc chung hay phép kiểm khớp để giữ cả hai. Hai bản code buộc khớp ở runtime là ca khác (`horcrux.md` › Phân xử NT6 × NT2).
