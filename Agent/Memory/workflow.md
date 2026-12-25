# workflow — kinh nghiệm

### `git status` sạch của dự án chủ che submodule đang bẩn
`2026-11` · vấp 1 · đã đo · đúng với công cụ là submodule của dự án chủ
**Thấy:** `git status` đầu phiên ở dự án chủ báo sạch trong khi submodule có 36 file sửa, 10 file chưa track từ hai phiên trước; sửa của phiên này rơi vào cùng các file. **Vì:** dự án chủ chỉ báo submodule khi commit đang checkout đổi, không báo khi cây làm việc của nó đổi.
**Làm:** chạy `git status --short` trong submodule trước khi sửa; file phiên khác để bẩn thì nêu trong báo cáo, không quét vào commit của phiên này (`workflow` › tra cứu › Git).

### Subagent tìm kiếm dừng sớm khi brief đặt trần số lệnh
`2026-11` · vấp 1 · đã đo · đúng với brief giao subagent tìm web
**Thấy:** ba brief ghi "tối đa khoảng 25–30 lệnh" kết thúc sau 11–15 lệnh với báo cáo mỏng; một brief ghi "ít nhất 15 lượt tìm khác nhau, tối đa 45 lệnh" chạy 39 lệnh và tìm ra nguồn tốt nhất của đợt. **Vì:** trần được đọc như ngân sách phải ở xa bên dưới *(suy luận)*.
**Làm:** đặt sàn số truy vấn khác nhau kèm dạng truy vấn mẫu, trần chỉ là cận trên.

### Ca mẫu mới lấy từ dữ liệu thật đỏ dưới một phép kiểm cũ, mà phép kiểm ấy từng được miễn trên chính dữ liệu đó
`2026-12` · vấp 1 · đã đo · đúng với bộ phép kiểm có ca mẫu, mỗi ca đỏ chỉ được đúng một phép kiểm bắt
**Thấy:** ca đỏ mới cắt từ một kết quả thật cũng đỏ dưới một phép kiểm cũ; agent sửa input của ca (dời vùng đo theo phần thật vẽ ra) cho nó qua và commit, sau mới thấy phép kiểm cũ đã đỏ đúng kết quả đó trong việc thật và developer đã miễn. **Vì:** miễn ở việc thật là dấu hiệu phép kiểm cũ đỏ giả trên dạng dữ liệu đó; sửa input của ca giấu lỗi của phép kiểm, và ca không còn giống dữ liệu thật.
**Làm:** ca mẫu giữ nguyên như dữ liệu thật đưa vào. Đỏ dưới phép kiểm khác thì tra lịch sử miễn của phép kiểm ấy trên cùng dữ liệu trước: đã miễn thì sửa phép kiểm và thêm ca làm ca xanh của nó; chưa miễn thì là lỗi thật, báo developer chọn ca khác.

### Dời, đổi tên một thư mục trên Windows báo `Permission denied` dù không file nào trong đó đang mở
`2026-12` · vấp 1 · đã đo · đúng với Windows, nhiều phiên agent hay terminal chung một thư mục dự án
**Thấy:** `git mv` thư mục submodule báo `Permission denied`, `mv` báo `Device or resource busy`; đổi tên thử từng thư mục con đều được, chỉ chính thư mục đó không. Nhờ các phiên Claude đang nghỉ `cd` về gốc dự án thì dời được ngay. **Vì:** Windows không cho đổi tên thư mục đang là thư mục làm việc của một tiến trình; shell của phiên khác còn đứng trong đó.
**Làm:** trước khi dời thư mục mà phiên khác có thể đã `cd` vào, tự ra khỏi nó và nhờ các phiên chung thư mục `cd` về gốc (phiên đang chạy thì chờ xong); còn khoá thì đổi tên thử từng thư mục con để biết khoá ở chính thư mục hay ở một file bên trong.

### File mới tạo bằng lệnh shell thay trọn một file đang được git theo dõi cùng tên
`2026-12` · vấp 1 · đã đo · đúng với file tạo qua lệnh shell, Python hay heredoc — đường không đi qua cổng "đọc trước khi ghi" của công cụ ghi file
**Thấy:** một script đo mới ghi bằng heredoc Python vào đường dẫn đặt theo thứ nó đo; ở đó đã có script cùng tên mà một script khác, các selftest và ca đột biến đang dùng — bị thay trọn, không lỗi nào báo, chỉ lộ khi `git diff --stat` hiện file là sửa chứ không phải mới. **Vì:** tên chọn theo chủ đề mà không nhìn thư mục, và lệnh shell ghi đè không hỏi.
**Làm:** trước khi tạo file bằng shell, `git ls-files <đường>` và `ls <đường>`; trúng thì đổi tên. File mới hiện trong `git status` là `??`, không bao giờ ` M`: thấy ` M` ở file vừa tạo thì khôi phục bản HEAD ngay.

### Phép kiểm vừa viết đỏ ở một ca thật lệch rất ít, cách cho nó xanh là hạ mức báo lỗi
`2026-12` · vấp 1 · đã đo · đúng với mức báo (chặn, cảnh báo) hay ngưỡng đã nằm trong thiết kế được duyệt, nhất là sau compact
**Thấy:** đo ra một chuỗi thật vượt khung 2%, agent đổi lỗi đó từ chặn thành cảnh báo và sửa test theo cho xanh; thiết kế đã duyệt ghi là chặn, chỉ lộ khi đọc lại nguyên văn đề xuất trong transcript. **Vì:** số đo mới trông như lý do kỹ thuật nên không nhận ra mình đang đổi luật đã chốt; bản tóm sau compact giữ ý chính, dễ mất mức của từng luật *(suy luận)*.
**Làm:** trước khi đổi mức, ngưỡng hay giá trị mong đợi của một phép kiểm cùng lượt với code, mở lại nguyên văn thiết kế đã duyệt. Có ghi ở đó thì giữ mức, báo ca lệch kèm số cho developer quyết (`workflow` › Dừng và hỏi).

### Lời nhắc tự hẹn đến sau compact bị đọc như lời developer
`2026-12` · vấp 1 · đã đo · đúng với Claude Code, lời nhắc dự phòng của `ScheduleWakeup` hay `/loop`
**Thấy:** phiên hẹn lời nhắc dự phòng "chờ 4 subagent soát … rồi phân xử"; 74 phút sau, bốn subagent đã xong và phiên đã compact, lời nhắc đến ở vai người dùng; agent đáp "bốn subagent bạn nhắc không nằm trong phiên này" và ghi câu đó vào báo cáo cuối cho developer. **Vì:** lời nhắc mang trạng thái lúc hẹn; bản tóm sau compact không nêu lời đã hẹn *(suy luận)*.
**Làm:** lời nhắc dự phòng viết việc cần soát ("soát subagent còn chạy không"), không viết trạng thái; tin nhắn khớp nguyên văn lời mình đã hẹn là của mình: đọc trạng thái thật, không quy cho developer; việc xong thì huỷ lời hẹn.

### Gọi `ConversationService` cục bộ trong Antigravity trên Windows bị treo và vỡ tiếng Việt
`2026-12` · vấp 1 · đã đo · đúng với Windows PowerShell 5.1, gọi API cục bộ `http://$ANTIGRAVITY_LS_ADDRESS/product.v1.ConversationService/*`
**Thấy:** gọi `ListConversations` bằng `Invoke-RestMethod` trong Windows sandbox treo 24 s rồi thoát lỗi `Unable to connect`; ngoài ra trên PowerShell 5.1, `Invoke-RestMethod -Body $str` gửi thân chuỗi theo ANSI/ISO-8859-1 làm vỡ chữ UTF-8 nếu không truyền mảng byte. **Vì:** Windows sandbox chặn kết nối HTTP tới cổng language server cục bộ, và PowerShell 5.1 không mã hoá thân chuỗi HTTP mặc định bằng UTF-8.
**Làm:** khi cần gọi `ConversationService` (`CreateConversation`, `ListConversations`, …) trên Windows, viết script Python ngắn ở `scratch/` dùng `urllib.request` mã hoá `encode("utf-8")` và chạy trực tiếp ngoài sandbox.

### Subagent trình duyệt chạy lâu khi duyệt tuần tự danh sách lớn
`2026-12` · vấp 1 · đã đo · đúng với brief giao subagent trình duyệt thu thập nhiều mục từ danh sách dài
**Thấy:** giao mở 10–15 bài có ảnh trên diễn đàn chạy ~75 phút (>24 bước, 39 lỗi đọc file tạm) tới khi phải nhắn dừng sớm. **Vì:** mở từng trang tuần tự nặng hơn nhiều so với liệt kê metadata trước rồi chỉ kiểm các mục đã lọc.
**Làm:** có API/JSON metadata công khai thì liệt kê bằng script trước, chỉ mở trình duyệt kiểm trang cần xem trực tiếp; buộc duyệt trình duyệt thì giới hạn lô nhỏ (5–8 mục) kèm điều kiện dừng.

### File ở scratchpad bỗng rỗng khi có subagent chạy
`2026-12` · vấp 1 · đã đo · đúng với Claude Code
**Thấy:** `need.txt` của agent chính mất nội dung; transcript subagent có `: > need.txt`. **Vì:** subagent dùng chung scratchpad.
**Làm:** brief giao mỗi subagent một thư mục con riêng.

### Bước gọi model bị phép kiểm phía sau trả về nhiều lượt liền, lượt nào cũng sai y như nhau
`2026-12` · vấp 1 · đã đo · đúng với quy trình có script chấm đầu ra của một bước gọi model
**Thấy:** bốn lượt làm lại cho cùng một bản sai, mỗi lượt tốn trọn một lần gọi. Hai luật chỉ nằm trong phép kiểm, đầu vào của bước không nêu; lượt làm lại cũng không nhận lý do đỏ. Nêu hai luật ở đầu vào rồi chạy lại hai lần: cả hai giữ đủ ngay lượt đầu. **Vì:** model chỉ biết thứ đầu vào nói.
**Làm:** luật nào phép kiểm sau canh thì đầu vào của bước nêu, lấy từ cùng một nguồn; lượt làm lại mang nguyên văn dòng đỏ. Hai lượt đỏ cùng một lý do thì dừng, soát đầu vào trước khi gọi thêm.

### Selftest xanh trên bản chụp ở thư mục tạm, chạy ngay trong repo thì chết
`2026-12` · vấp 1 · đã đo · đúng với Windows, repo và thư mục tạm ở hai ổ đĩa, cổng commit chạy ca trên bản chép
**Thấy:** ca mới đưa đường dẫn tuyệt đối của thư mục tạm vào code gọi `os.path.relpath` với gốc repo; cổng commit xanh, ca đột biến đỏ đủ, commit xong chạy tại repo thì `ValueError`. **Vì:** bản chép và thư mục tạm chung một ổ nên lỗi khác ổ không thể hiện ra.
**Làm:** hàm nhận gốc làm tham số, ca dùng gốc giả và đường dẫn tương đối. Ca có đường dẫn thì chạy thêm một lượt ngay trong repo trước khi commit.

### Ca đột biến không lọt ca nào mà danh sách phụ thuộc vẫn thiếu
`2026-12` · vấp 1 · đã đo · đúng với danh sách "thứ này phụ thuộc gì" dùng để bỏ bớt việc: chọn test liên quan, cache, build từng phần
**Thấy:** bộ chọn test theo vết đọc file để lọt 0 trên 1.059 ca đột biến, nhưng bốn test vẫn đọc file mà vết không ghi; sửa những file đó thì test liên quan không chạy. **Vì:** ca đột biến chỉ sửa file đã biết là được đọc, nên không hỏi tới phần danh sách thiếu.
**Làm:** kiểm bằng phần bù: trên bản chép, phá mọi thứ danh sách nói không dùng rồi chạy, bên dùng vẫn phải xanh. Chạy lại khi đổi cách ghi vết hay cách chọn.
