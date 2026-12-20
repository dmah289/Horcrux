# workflow — kinh nghiệm

### Lệnh kiểm nối qua `| tail`, `| grep` báo như xanh trong khi có ca đỏ
`2026-12` · vấp 2 · đã đo
**Thấy:** `check_agent.py all | tail -1 && git commit …` commit file vượt trần. Vấp 2: `selftests.py run | grep -v "^ok"` chỉ in `Binary file … matches`, che ca đỏ. **Vì:** mã thoát của pipeline là của lệnh cuối · output có một byte NUL thì `grep` coi là nhị phân, giấu dòng khớp, vẫn thoát 0 (chữ Việt UTF-8 thì không).
**Làm:** ghi output ra file, đọc mã thoát của lệnh kiểm, lọc file bằng `grep -a`; commit ở lệnh khác. Đề xuất nâng ②: hook nhắc khi lệnh kiểm nối vào `tail`, `grep`.

### `git status` sạch của dự án chủ che submodule đang bẩn
`2026-11` · vấp 1 · đã đo · đúng với công cụ là submodule của dự án chủ
**Thấy:** `git status` đầu phiên ở dự án chủ báo sạch trong khi submodule có 36 file sửa, 10 file chưa track từ hai phiên trước; sửa của phiên này rơi vào cùng các file. **Vì:** dự án chủ chỉ báo submodule khi commit đang checkout đổi, không báo khi cây làm việc của nó đổi.
**Làm:** chạy `git status --short` trong submodule trước khi sửa; file phiên khác để bẩn thì nêu trong báo cáo, không quét vào commit của phiên này (`workflow` › tra cứu › Git).

### Subagent tìm kiếm dừng sớm khi brief đặt trần số lệnh
`2026-11` · vấp 1 · đã đo · đúng với brief giao subagent tìm web
**Thấy:** ba brief ghi "tối đa khoảng 25–30 lệnh" kết thúc sau 11–15 lệnh với báo cáo mỏng; một brief ghi "ít nhất 15 lượt tìm khác nhau, tối đa 45 lệnh" chạy 39 lệnh và tìm ra nguồn tốt nhất của đợt. **Vì:** trần được đọc như ngân sách phải ở xa bên dưới *(suy luận)*.
**Làm:** đặt sàn số truy vấn khác nhau kèm dạng truy vấn mẫu, trần chỉ là cận trên.

### Cùng một câu hỏi đã hỏi ở hai phiên chạy song song
`2026-12` · vấp 1 · đã đo · đúng với một phiên điều phối cùng các phiên con đều hỏi developer
**Thấy:** phiên điều phối ghi một quyết định là đã chốt theo câu trả lời trong phiên mình và báo các phiên con; cùng câu đó developer đã trả lời khác ở một phiên con, câu sau mới có hiệu lực — phải sửa lại tài liệu ba nơi và báo lại các phiên. **Vì:** mỗi phiên chỉ thấy câu trả lời trong phiên của nó; developer trả lời ở nơi câu hỏi hiện ra. **Làm:** một câu hỏi chỉ hỏi ở một phiên, phiên giữ ngữ cảnh của nó; brief cho phiên khác ghi câu đó đang chờ ở đâu và dặn không hỏi lại. Trước khi ghi một quyết định là đã chốt, đọc câu trả lời ở mọi phiên đã hỏi; hai câu chọi nhau thì hỏi lại đúng chỗ va (`workflow` › Dừng và hỏi).

### Ghi chú bàn giao của phiên con mất khi archive phiên đó
`2026-11` · vấp 1 · đã đo · đúng với Claude Desktop, phiên con ghi vào thư mục ghi chú của app
**Thấy:** hai thư mục ghi chú bàn giao của phiên con mất sau khi archive hai phiên đó; chỉ còn thư mục của phiên chính. **Vì:** app xoá thư mục ghi chú mang id của phiên khi archive phiên ấy. **Làm:** phiên con ghi bàn giao vào repo (một file một phiên, trong thư mục của đợt việc), không vào thư mục ghi chú của app; ghi chú cần giữ thì chép vào repo trước khi archive. Gom việc dở của nhiều phiên: đọc các file bàn giao trước, mở `list_events` chỉ khi chúng chưa đủ.

### Commit theo danh sách `git diff --name-only` thiếu phần xoá của file dời
`2026-12` · vấp 1 · đã đo · đúng với danh sách đường dẫn dựng từ `git diff` cho `git commit -- <paths>` hay `--pathspec-from-file`
**Thấy:** gộp commit bằng `reset --soft` rồi commit theo danh sách `git diff --cached --name-only`: commit gộp còn giữ một `.meta` mà cụm đã xoá; chỉ `git diff <đỉnh cũ> <đỉnh mới>` lộ ra. **Vì:** `git diff` mặc định dò rename; file xoá giống ≥ 50% một file mới hiện thành một dòng chỉ mang tên mới, tên cũ không vào pathspec. **Làm:** danh sách đường dẫn cho pathspec lấy bằng `partial_commit.py changed` (đã `--no-renames`); gộp commit dùng `merge_audit.py squash` (ghi từ cây, không qua danh sách); mọi lần viết lại lịch sử so cây đỉnh cũ với đỉnh mới trước khi báo xong.

### Ca mẫu mới lấy từ dữ liệu thật đỏ dưới một phép kiểm cũ, mà phép kiểm ấy từng được miễn trên chính dữ liệu đó
`2026-12` · vấp 1 · đã đo · đúng với bộ phép kiểm có ca mẫu, mỗi ca đỏ chỉ được đúng một phép kiểm bắt
**Thấy:** ca đỏ mới cắt từ một kết quả thật cũng đỏ dưới một phép kiểm cũ; agent sửa input của ca (dời vùng đo theo phần thật vẽ ra) cho nó qua và commit, sau mới thấy phép kiểm cũ đã đỏ đúng kết quả đó trong việc thật và developer đã miễn. **Vì:** miễn ở việc thật là dấu hiệu phép kiểm cũ đỏ giả trên dạng dữ liệu đó; sửa input của ca giấu lỗi của phép kiểm, và ca không còn giống dữ liệu thật.
**Làm:** ca mẫu giữ nguyên như dữ liệu thật đưa vào. Đỏ dưới phép kiểm khác thì tra lịch sử miễn của phép kiểm ấy trên cùng dữ liệu trước: đã miễn thì sửa phép kiểm và thêm ca làm ca xanh của nó; chưa miễn thì là lỗi thật, báo developer chọn ca khác.

### Báo cáo cuối nói đã làm, đã xanh mà không có kết quả tool nào sau thay đổi cuối chống đỡ
`2026-12` · vấp 2 · đã đo
**Thấy:** báo "đã báo phiên điều phối" mà không có lời gọi gửi tin nào. Vấp 2: báo "bộ đột biến đỏ đủ ca" theo lần chạy cũ; sau đó script được kiểm import thêm một file bộ không chép, bộ không chạy được. **Vì:** báo cáo viết từ kế hoạch hay kết quả cũ.
**Làm:** mỗi động từ quá khứ (đã gửi, đã chạy, xanh, đỏ đủ ca) truy về kết quả tool sau thay đổi cuối chạm phần nó nói; không có thì làm lại hoặc viết "chưa". Đọc lý do từng ca đột biến đỏ: lỗi import hay lỗi trong file test là phép kiểm hỏng. Đề xuất nâng ②: bộ chạy đột biến gắn nhãn ca đỏ vì lỗi ngoài file bị đột biến.

### Dời, đổi tên một thư mục trên Windows báo `Permission denied` dù không file nào trong đó đang mở
`2026-12` · vấp 1 · đã đo · đúng với Windows, nhiều phiên agent hay terminal chung một thư mục dự án
**Thấy:** `git mv` thư mục submodule báo `Permission denied`, `mv` báo `Device or resource busy`; đổi tên thử từng thư mục con đều được, chỉ chính thư mục đó không. Nhờ các phiên Claude đang nghỉ `cd` về gốc dự án thì dời được ngay. **Vì:** Windows không cho đổi tên thư mục đang là thư mục làm việc của một tiến trình; shell của phiên khác còn đứng trong đó.
**Làm:** trước khi dời thư mục mà phiên khác có thể đã `cd` vào, tự ra khỏi nó và nhờ các phiên chung thư mục `cd` về gốc (phiên đang chạy thì chờ xong); còn khoá thì đổi tên thử từng thư mục con để biết khoá ở chính thư mục hay ở một file bên trong.

### File mới tạo bằng lệnh shell thay trọn một file đang được git theo dõi cùng tên
`2026-12` · vấp 1 · đã đo · đúng với file tạo qua Bash, Python hay heredoc — đường không đi qua chặn "đọc trước khi ghi" của công cụ Write
**Thấy:** một script đo mới ghi bằng heredoc Python vào đường dẫn đặt theo thứ nó đo; ở đó đã có script cùng tên mà một script khác, các selftest và ca đột biến đang dùng — bị thay trọn, không lỗi nào báo, chỉ lộ khi `git diff --stat` hiện file là sửa chứ không phải mới. **Vì:** tên chọn theo chủ đề mà không nhìn thư mục, và lệnh shell ghi đè không hỏi.
**Làm:** trước khi tạo file bằng shell, `git ls-files <đường>` và `ls <đường>`; trúng thì đổi tên. File mới hiện trong `git status` là `??`, không bao giờ ` M`: thấy ` M` ở file vừa tạo thì khôi phục bản HEAD ngay.

### Phép kiểm vừa viết đỏ ở một ca thật lệch rất ít, cách cho nó xanh là hạ mức báo lỗi
`2026-12` · vấp 1 · đã đo · đúng với mức báo (chặn, cảnh báo) hay ngưỡng đã nằm trong thiết kế được duyệt, nhất là sau compact
**Thấy:** đo ra một chuỗi thật vượt khung 2%, agent đổi lỗi đó từ chặn thành cảnh báo và sửa test theo cho xanh; thiết kế đã duyệt ghi là chặn, chỉ lộ khi đọc lại nguyên văn đề xuất trong transcript. **Vì:** số đo mới trông như lý do kỹ thuật nên không nhận ra mình đang đổi luật đã chốt; bản tóm sau compact giữ ý chính, dễ mất mức của từng luật *(suy luận)*.
**Làm:** trước khi đổi mức, ngưỡng hay giá trị mong đợi của một phép kiểm cùng lượt với code, mở lại nguyên văn thiết kế đã duyệt. Có ghi ở đó thì giữ mức, báo ca lệch kèm số cho developer quyết (`workflow` › Dừng và hỏi).
