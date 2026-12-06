# workflow — kinh nghiệm

### Cảnh báo "key remote đặt giá trị X thì SDK hỏng" dựa trên giá trị thấy trên console
`2026-12` · vấp 1 · đã đo · đúng với SDK bên thứ ba đọc remote qua cổng provider của chính nó (service locator, adapter)
**Thấy:** đường code hỏng có thật khi key mang giá trị X, giá trị X có trên console, nhưng build hiện tại không chạm được đường đó. **Vì:** SDK chỉ đọc key khi dự án đăng ký provider cho cổng remote của SDK; thiếu thì SDK dùng mặc định, chỉ để lại một dòng log lúc đọc. Giá trị trên console không chứng minh code nào đọc nó.
**Làm:** trước khi lần hậu quả, lần đường đọc: SDK lấy key qua đâu · provider có ai cài và đăng ký không (grep cả `Assets` lẫn package cache) · đọc một lần lúc khởi tạo hay mỗi lần dùng. Kết luận tách hai ý: *đường hỏng có thật* và *bản hiện tại có chạm được không*. Lỗi tiềm ẩn thì đặt `LogError` ở mốc sau khi SDK đã đọc (kiểm lúc dựng service là quá sớm), và ghi vào tài liệu module.

### Một check nối qua `| tail` rồi `&&` không chặn được lệnh sau nó
`2026-11` · vấp 1 · đã đo · đúng với check và commit chung một chuỗi `&&`
**Thấy:** `check_agent.py all | tail -1 && git commit …` commit một file vượt trần trong khi check in `lỗi: 1`. **Vì:** exit status của pipeline là của lệnh cuối (`tail`, luôn 0), mà check in lỗi chứ không thoát khác 0.
**Làm:** chạy check riêng, đọc dòng `lỗi:`, rồi commit ở lệnh khác.

### Tiến trình con `&` trong một lệnh shell nền chết cùng lệnh
`2026-11` · vấp 1 · đã đo
**Thấy:** `(job A &); job B` trong một lệnh nền: B xong, A để lại log rỗng. **Vì:** lệnh kết thúc thì kết thúc luôn nhóm tiến trình của nó.
**Làm:** mỗi việc dài một lệnh `run_in_background` riêng.

### `claude -p` chạy trong thư mục dưới thư mục tạm bỏ qua `CLAUDE.md` của nó
`2026-11` · vấp 1 · đã đo · đúng với Claude Code 2.1 trên Windows
**Thấy:** kiểm headless một import trong `CLAUDE.md` trả NONE khi chạy dưới scratchpad của phiên, còn cùng các file đó đặt dưới một thư mục thường thì import nạp được. **Vì:** thư mục tạm không phải dự án tin cậy nên file memory bị bỏ qua, không báo gì.
**Làm:** kiểm việc nạp `CLAUDE.md` (import, ca hành vi, `agent_evals.py`) trong thư mục ngoài thư mục tạm, xong thì xoá.

### `git status` sạch của dự án chủ che submodule đang bẩn
`2026-11` · vấp 1 · đã đo · đúng với công cụ là submodule của dự án chủ
**Thấy:** `git status` đầu phiên ở dự án chủ báo sạch trong khi submodule có 36 file sửa, 10 file chưa track từ hai phiên trước; sửa của phiên này rơi vào cùng các file. **Vì:** dự án chủ chỉ báo submodule khi commit đang checkout đổi, không báo khi cây làm việc của nó đổi.
**Làm:** chạy `git status --short` trong submodule trước khi sửa; file phiên khác để bẩn thì nêu trong báo cáo, không quét vào commit của phiên này (`workflow` › tra cứu › Git).

### Subagent tìm kiếm dừng sớm khi brief đặt trần số lệnh
`2026-11` · vấp 1 · đã đo · đúng với brief giao subagent tìm web
**Thấy:** ba brief ghi "tối đa khoảng 25–30 lệnh" kết thúc sau 11–15 lệnh với báo cáo mỏng; một brief ghi "ít nhất 15 lượt tìm khác nhau, tối đa 45 lệnh" chạy 39 lệnh và tìm ra nguồn tốt nhất của đợt. **Vì:** trần được đọc như ngân sách phải ở xa bên dưới *(suy luận)*.
**Làm:** đặt sàn số truy vấn khác nhau kèm dạng truy vấn mẫu, trần chỉ là cận trên.
