# lessons — kinh nghiệm

### Script tự đếm transcript `.jsonl` ra gấp rưỡi tới gấp đôi số lời gọi thật
`2026-12` · vấp 2 · đã đo · đúng với transcript `.jsonl` của Claude Code
**Thấy:** tự đếm dòng có khoá `message` trong `.jsonl` làm số lượt gọi và phút vọt gấp rưỡi–gấp đôi. **Vì:** transcript lưu cả `api-request-blob`, `prompt_snapshot` và lặp cùng `id` ở nhiều bản ghi phụ.
**Làm:** luôn đo qua `context_audit.py`; buộc đọc thô thì chỉ lọc `user`/`assistant` và khử trùng theo `id`.

### Câu trỏ thẳng tới một rule trong file cửa vào dự án làm agent bỏ đọc memory nền
`2026-11` · vấp 1 · đã đo · đúng với `CLAUDE.md` / `AGENTS.md` chỉ thẳng sang một rule
**Thấy:** agent nhảy thẳng vào rule được gọi tên mà bỏ qua nạp memory nền của quy trình. **Vì:** chỉ dẫn trực tiếp ở cửa vào bị hiểu nhầm là lối tắt thay bảng chỉ dẫn.
**Làm:** ghi rõ chỉ dẫn ở cửa vào dự án là cộng thêm *sau* bước nạp ngữ cảnh của `horcrux.md` và kiểm lại bằng `agent_evals.py`.

### `claude -p` chạy dưới thư mục `%TEMP%` âm thầm bỏ qua `CLAUDE.md`
`2026-11` · vấp 1 · đã đo · đúng với Claude Code 2.1 trên Windows
**Thấy:** kiểm nạp `CLAUDE.md` dưới `%TEMP%` trả rỗng dù cùng bộ file ở thư mục thường nạp đủ. **Vì:** harness không coi `%TEMP%` là workspace tin cậy nên bỏ qua im lặng.
**Làm:** đặt thư mục thử nghiệm nạp `CLAUDE.md` và `agent_evals.py` ngoài `%TEMP%`, xong dọn sạch.

### Gửi lô câu hỏi có–không ngược chiều nhau làm model chấm nhầm ảnh tốt thành lỗi
`2026-12` · vấp 1 · đã đo · đúng với prompt gom nhiều câu hỏi có–không để chấm ảnh/chữ
**Thấy:** xen câu *"còn đủ viền chưa?"* giữa loạt câu *"có lỗi X không?"* làm model đáp *"có"* (bị chấm thành lỗi) dù giải thích là viền đủ. **Vì:** câu ngược chiều bị kéo theo quán tính của loạt câu tìm lỗi xung quanh.
**Làm:** đồng nhất toàn bộ câu có–không cùng một chiều (*"có lỗi … không?"*) và đối chiếu nhãn với câu bằng chứng trích ra.

### `agy -p` không tương tác thoát non ở `invoke_subagent` và treo hết giờ ở `ask_question`
`2026-12` · vấp 1 · đã đo · đúng với Antigravity CLI chế độ `--print` (`-p`)
**Thấy:** gọi `agy -p` mà agent mở `invoke_subagent` thì thoát non ở lượt 1, còn gọi `ask_question` thì treo tới timeout. **Vì:** `-p` không giữ vòng đánh thức bất đồng bộ và `stdin` đã đóng.
**Làm:** dặn rõ cuối prompt `-p` không gọi `invoke_subagent` hay `ask_question`; khi bắt `TimeoutExpired` luôn lưu `ex.stdout` trước khi xử lý.

### Script gọi `agy -p` trong cây dự án bị nhiễm luôn luật always-on và hook của phiên phát triển
`2026-12` · vấp 1 · đã đo · đúng với Antigravity CLI 1.6.1 khi thư mục cha có `AGENTS.md`, `.agents/`
**Thấy:** gọi `agy -p` từ thư mục con tự nạp luôn mọi rule và hook của repo gốc (`GIT_CEILING_DIRECTORIES` không chặn được). **Vì:** `agy` quét ngược từ `cwd` lên gốc git gần nhất.
**Làm:** chạy qua junction tạm đặt trong thư mục tạm của máy, ngoài cây git (chỗ khác trong `AppData` làm Windows rò bộ nhớ — `docs/Editor/MemoryAudit.md`; xong gỡ bằng `os.rmdir`, không xoá đệ quy) và kiểm bằng `agent_evals.py load` khi nâng bản.

### Cờ siết quyền truyền qua `--settings` cho `agy -p` hiện trong log nhưng vẫn bị cấu hình máy ghi đè
`2026-12` · vấp 1 · đã đo · đúng với Antigravity CLI 1.6.4 khi máy bật `allow` cho *Non-Workspace File Access*
**Thấy:** truyền `allowNonWorkspaceAccess: false` qua `--settings` vẫn đọc/ghi được ngoài thư mục việc, còn `toolPermission: strict` chặn cả đọc bên trong. **Vì:** cấu hình toàn cục `~/.gemini/config/config.json` đè cờ theo lượt.
**Làm:** kiểm chứng sandbox bằng ca thử vượt rào thực tế trên đĩa thay vì tin dòng log; agent không tự sửa cấu hình toàn cục của máy.

### Câu khái quát qua hết phép kiểm tự động nhưng người soát độc lập vẫn chỉ ra ca ngược
`2026-12` · vấp 2 · đã đo · đúng với luật/kết luận tổng hợp từ nhiều bản ghi
**Thấy:** câu tổng hợp xanh hết cổng kiểm nhưng người đọc độc lập vẫn bác được bằng phản ví dụ hoặc chỉ ra vế rào đón gượng ép. **Vì:** đọc dữ liệu trước khi lập giả thuyết dễ sót chiều phản chứng.
**Làm:** rà ngược toàn bộ bản ghi tìm phản ví dụ, bỏ vế rào đón lẻ một ca, mở vật gốc khi đối chiếu và nhờ soát chéo độc lập trước khi chốt.
