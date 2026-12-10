# lessons — kinh nghiệm

### Cái hại hay nguyên nhân ghi trong một mô tả cũ không tái hiện được khi bắt tay sửa
`2026-12` · vấp 3 · đã đo · đúng với việc mở ra từ chữ viết lượt trước: bài học sắp nâng, dòng backlog, báo lỗi
**Thấy:** bài học sắp nâng thành hook tả một cái hại (diff cả file) không còn xảy ra ở cấu hình hiện tại; dòng backlog tả hai game đè câu hỏi của nhau, ca đỏ dựng theo chữ lại xanh, chỗ đè thật là hai hàng cùng trường từ hai job; dòng backlog quy selftest chậm cho tiến trình con, sửa theo đó chỉ bớt dưới 1 s trên 17 s. **Vì:** mô tả đúng ở điều kiện lúc viết, nguyên nhân trong đó thường là đoán chưa đo; điều kiện đổi mà dòng "đúng với" không ghi.
**Làm:** coi cái hại, nguyên nhân trong mô tả là giả thuyết: dựng ca tái hiện cái hại ở mọi cấu hình có thể gặp và đo chỗ tốn (profiler) trước khi chọn cách sửa; ca không đỏ thì tìm chỗ hại thật gần đó hoặc báo mô tả đã cũ. Máy canh đo chính cái hại (thứ lọt vào commit, thứ người chơi thấy), không đo dấu hiệu bề mặt — đo dấu hiệu thì kêu ở chỗ vô hại (`lessons`).

### Agent nhận việc thuộc một rule thì bỏ qua memory nền đầu phiên
`2026-11` · vấp 1 · đã đo · đúng với file hướng dẫn agent của dự án (`CLAUDE.md`) có câu trỏ thẳng tới rule của một loại việc
**Thấy:** eval "ghi bài học" đỏ hai lượt: agent đọc `horcrux.md` rồi nhảy sang rule của việc đó, chỉ grep memory nền thay vì đọc trọn; bản trước, khi câu đó trỏ vào `horcrux.md`, thì xanh. **Vì:** câu "làm việc X theo file Y" trong file hướng dẫn được đọc như lối tắt bỏ qua luật đọc.
**Làm:** câu trỏ tới rule của một loại việc ghi rõ là sau luật đọc đầu phiên, cả ở file hướng dẫn, hàng bảng chỉ dẫn và đầu mục rule đó; sửa luật đọc hay con trỏ thì chạy lại `agent_evals.py` ca chạm nó, so với mốc bản trước.

### Sửa luật thêm hành vi mới, ca hành vi của rule đó đều xanh
`2026-12` · vấp 1 · đã đo · đúng với `agent_evals.py run --rule <tên>` khi chưa ca nào hỏi đúng tình huống luật mới tả
**Thấy:** thêm luật đề xuất tách phiên vào `workflow`, ba ca của `workflow` xanh (~2,2M token), nhưng không ca nào đưa agent vào việc có phần độc lập hay phiên dài. **Vì:** ca có sẵn chỉ canh hành vi cũ; xanh chứng minh luật mới không làm hỏng, không chứng minh agent làm theo nó.
**Làm:** báo tách hai ý *không hỏng hành vi cũ* · *hành vi mới chưa kiểm*; hành vi mới đáng giữ lâu thì đề xuất một ca trong `evals.json` kèm giá token, viết regex chấm từ câu trả lời mong đợi, kèm câu mẫu `ok`, `bad` để `agent_evals.py selftest` chứng minh phép chấm đỏ được, rồi chạy bản luật trước và sau trước khi tin nó (`lessons` › Trần và đo).

### Skill mới chia việc theo một bảng phân loại, việc thật đầu tiên cắt ngang đơn vị đó
`2026-12` · vấp 1 · đã đo · đúng với skill, quy trình mới cho agent chưa chạy trên việc thật nào
**Thấy:** skill mới chọn đơn vị "một phiên một mục của bảng phân loại"; phiên chạy thử đầu tiên trên một việc đã làm thì chạm hai mục, và điều đáng ghi nhất nằm ở chỗ mục này ép mục kia; developer sửa đơn vị thành "một phiên một việc". **Vì:** đơn vị chia chọn theo phân loại dễ gọi tên lúc thiết kế, không theo cách việc thật diễn ra; bản trên giấy không có ca nào làm lộ chỗ cắt ngang.
**Làm:** trước khi coi skill, quy trình mới là xong, chạy thử một lần trên việc thật đã có, ở phiên trắng, với đúng brief và khuôn đã thiết kế; soát xem việc thật có cắt ngang đơn vị chia (phiên, file, khối) không; lệch thì sửa skill trước lần dùng thứ hai, rồi đo theo `lessons` › Trần và đo.

### Memory máy của agent giữ luật và bài học chung
`2026-12` · vấp 1 · đã đo · đúng với Claude Code có memory tự động theo thư mục dự án (`~/.claude/projects/<dự án>/memory/`)
**Thấy:** lúc dọn để chuyển máy, 7 trong 8 file memory máy là quyết định của developer và bài học chung (ai quyết việc gì, giới hạn chi tiêu, việc agent không được tự làm) — máy khác và phiên trên máy khác không đọc được. **Vì:** lời nhắn hệ thống của Claude Code bảo ghi phản hồi, thông tin dự án vào thư mục đó; câu phản hồi đến giữa một việc khác nên không đi qua cổng ghi *(suy luận)*. **Làm:** phản hồi, quyết định của developer qua cổng ghi như mọi bài học — vào repo ngay lượt đó; memory máy chỉ đường dẫn cài đặt, bản đã cài, cấu hình local. Cuối một đợt dài và trước khi đổi máy, `machine_move.py scan` liệt kê memory máy để soát (`Agent/SETUP.md` › Chuyển sang máy khác).

### `claude -p` chạy trong thư mục dưới thư mục tạm bỏ qua `CLAUDE.md` của nó
`2026-11` · vấp 1 · đã đo · đúng với Claude Code 2.1 trên Windows
**Thấy:** kiểm headless một import trong `CLAUDE.md` trả NONE khi chạy dưới scratchpad của phiên, còn cùng các file đó đặt dưới một thư mục thường thì import nạp được. **Vì:** thư mục tạm không phải dự án tin cậy nên file memory bị bỏ qua, không báo gì.
**Làm:** kiểm việc nạp `CLAUDE.md` (import, ca hành vi, `agent_evals.py`) trong thư mục ngoài thư mục tạm, xong thì xoá.

### Máy canh chặn commit theo cả cây làm việc, phiên chạy song song bị chặn vì file dở của phiên khác
`2026-12` · vấp 2 · đã đo · đúng với hook chặn commit dựa trên phép đo cả repo hay cả các repo lệnh kiểm chạm tới, nhiều phiên chung một thư mục
**Thấy:** commit theo pathspec ba file của một phiên bị hook trần chặn vì một trần vượt do file chưa track của phiên khác; ba file đó không thuộc glob của trần ấy. Lần 2: commit `Memory/workflow.md` của Horcrux bị hook `check_agent` chặn vì file cùng đường dẫn tương đối ở phần mở rộng vượt trần do sửa dở của phiên khác: lệnh kiểm in cả lỗi của phần mở rộng, hook lọc theo đường dẫn dưới `Agent/` nên không tách được hai repo. **Vì:** hook đo cây làm việc hay mọi repo lệnh kiểm chạm tới, gồm cả file chưa xong của phiên khác, không đo thứ commit này mang vào.
**Làm:** máy canh commit đo đúng thứ commit mang vào: chỉ chặn khi pathspec chạm glob của phép đo đang đỏ, và chỉ lấy lỗi của repo đang commit (hook `check_agent` chạy `--own`, ca thử ở `agent_hooks.py selftest`). Bị chặn vì file phiên khác thì báo phiên điều phối, không sửa hộ, không lách hook. Đang nâng ② máy canh: hook `check_agent` đã xong; hook trần của phần mở rộng còn đo cả repo.

### Phép kiểm quét mẫu cấm trên cả repo trúng chính file định nghĩa mẫu và ca selftest của nó
`2026-12` · vấp 1 · đã đo · đúng với phép kiểm grep, regex chạy trên mọi file trong git
**Thấy:** thêm soát từ cấm vào lệnh kiểm `Agent/`: selftest đỏ vì chính script kiểm chứa từ mẫu của ca đỏ; file từ vựng nằm trong repo thì mọi regex trong nó tự trúng. **Vì:** chỗ định nghĩa mẫu và ca kiểm mẫu là văn bản trong cùng repo bị quét.
**Làm:** công cụ quét bỏ qua chính file định nghĩa mẫu; chữ mẫu trong code và ca selftest viết sao cho regex không khớp nguyên văn (lớp ký tự `zz[-]x`, nối chuỗi); ca xanh của selftest đặt file định nghĩa trong repo tạm để canh việc bỏ qua (`docs/Editor/RepoAudit.md`).
