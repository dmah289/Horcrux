# lessons — kinh nghiệm

### Script tự đọc transcript ra số lời gọi, số ký tự gấp rưỡi tới gấp đôi công cụ có sẵn
`2026-12` · vấp 2 · đã đo · đúng với transcript `.jsonl` của Claude Code
**Thấy:** script đếm mọi dòng có `message` ra 348 lời gọi, thật là 198; agent suy ra `context_audit.py` đếm trùng và đã viết bản vá, chạy bản vá thì số không đổi. Lần hai, dù khối này đã ghi cách đếm theo id: script viết tay đo thời gian chờ lệnh shell đếm thừa 303 hàng · 30,6 phút ở một dự án vì id lời gọi lặp (221 dòng một file ghi lại, 82 id có ở hai file). **Vì:** ngoài hội thoại, file còn giữ log của harness: dòng `api-request-blob` chép lại nguyên các message đã gửi, `attachment` loại `prompt_snapshot` chép prompt; đếm theo khoá `message` thì gộp cả bản chép.
**Làm:** đo bằng `context_audit.py` trước; buộc tự đọc thì chỉ lấy dòng `type` là `user`, `assistant`, và đếm theo id. Số tự đo chọi số của công cụ thì xem vài dòng gây lệch trước khi sửa công cụ.

### Agent nhận việc thuộc một rule thì bỏ qua memory nền đầu phiên
`2026-11` · vấp 1 · đã đo · đúng với file hướng dẫn agent của dự án (`CLAUDE.md`) có câu trỏ thẳng tới rule của một loại việc
**Thấy:** eval "ghi bài học" đỏ hai lượt: agent đọc `horcrux.md` rồi nhảy sang rule của việc đó, chỉ grep memory nền thay vì đọc trọn; bản trước, khi câu đó trỏ vào `horcrux.md`, thì xanh. **Vì:** câu "làm việc X theo file Y" trong file hướng dẫn được đọc như lối tắt bỏ qua luật đọc.
**Làm:** câu trỏ tới rule của một loại việc ghi rõ là sau luật đọc đầu phiên, cả ở file hướng dẫn, hàng bảng chỉ dẫn và đầu mục rule đó; sửa luật đọc hay con trỏ thì chạy lại `agent_evals.py` ca chạm nó, so với mốc bản trước.

### `claude -p` chạy trong thư mục dưới thư mục tạm bỏ qua `CLAUDE.md` của nó
`2026-11` · vấp 1 · đã đo · đúng với Claude Code 2.1 trên Windows
**Thấy:** kiểm headless một import trong `CLAUDE.md` trả NONE khi chạy dưới scratchpad của phiên, còn cùng các file đó đặt dưới một thư mục thường thì import nạp được. **Vì:** thư mục tạm không phải dự án tin cậy nên file memory bị bỏ qua, không báo gì.
**Làm:** kiểm việc nạp `CLAUDE.md` (import, ca hành vi, `agent_evals.py`) trong thư mục ngoài thư mục tạm, xong thì xoá.

### Câu hỏi có–không gửi model chấm trộn chiều: "có" lúc là lỗi, lúc là tốt
`2026-12` · vấp 1 · đã đo · đúng với một lượt gửi nhiều câu hỏi có–không cho model chấm ảnh hay chữ
**Thấy:** trong 151 ca, model trả "có" (lỗi) cho 5 ảnh tốt ở câu "mọi nút còn đủ viền chưa?", trong khi dòng bằng chứng của chính nó nói viền còn nguyên; viết lại để "có" là lỗi thì còn 0. **Vì:** các câu khác trong lượt đều hỏi "có lỗi không", câu lạc chiều bị đọc theo số đông *(suy luận)*.
**Làm:** mọi câu có–không trong một lượt hỏi cùng chiều, "có" luôn là lỗi và bắt kể tên ("có … nào không? kể tên"); khi chấm, đối chiếu câu trả lời với bằng chứng model đưa, hai bên chọi nhau là dấu hiệu câu hỏi sai chiều.

### `agy -p` thoát ngay sau `invoke_subagent` và treo tới hết giờ ở `ask_question`
`2026-12` · vấp 1 · đã đo · đúng với Antigravity CLI chế độ `--print` (`-p`) không tương tác
**Thấy:** trong 10 ca `agy --mode plan -p`, 3 ca gọi `invoke_subagent` đều kết thúc ở `num_turns: 1` với câu chờ khảo sát (69–104 ký tự) trước khi subagent trả lời, và 1 ca dừng hỏi treo hết trần `300s` làm rơi luồng. **Vì:** `invoke_subagent` chạy bất đồng bộ và cần lượt đánh thức tiếp theo mà `--print` một lượt không chờ; `ask_question` đợi người dùng chọn trên UI nên treo khi `stdin` đóng, và `TimeoutExpired` làm mất `ex.stdout` nếu không tự ghi ra file.
**Làm:** chạy `agy -p` không tương tác thì dặn rõ cuối prompt không gọi `invoke_subagent` hay `ask_question` (đọc trực tiếp và viết thẳng câu hỏi hoặc kế hoạch ra câu trả lời); khi bắt `TimeoutExpired`, luôn ghi `ex.stdout` ra file luồng trước khi xử lý quá hạn.

### Script của repo gọi `agy -p`, lượt gọi bỗng mang luật và hook của phiên phát triển
`2026-12` · vấp 1 · đã đo · đúng với Antigravity CLI 1.6.1, dự án vừa thêm `AGENTS.md`, `.agents/`
**Thấy:** trên dự án giả, `agy` chạy ở thư mục con của repo nhận đủ luật always-on và hook của gốc; ở repo con lồng trong hay thư mục tạm thì không. Script gọi `agy` cho một bước quy trình sẽ đổi hành vi ngay khi dự án cài harness, không lỗi nào báo. **Vì:** `agy` tìm `AGENTS.md`, `.agents/` từ cwd ngược lên tới gốc git gần nhất. `GIT_CEILING_DIRECTORIES` và thư mục `.git` rỗng không chặn được.
**Làm:** cô lập ở đúng một chỗ, hàm gọi `agy` dùng chung: chạy qua một liên kết trong thư mục tạm trỏ tới thư mục việc (Windows: junction) — đọc, ghi vẫn là file thật, không để dấu vết trong repo. Gỡ bằng `os.rmdir` trên chính liên kết, không xoá đệ quy. Bài kiểm có `agy` giả ghi lại cwd rồi mở file sau lượt gọi thì ghi `os.path.realpath`, vì liên kết đã gỡ. Bản `agy` mới thì đo lại bằng `agent_evals.py load`.

### Cấu hình siết quyền gửi kèm một lượt `agy -p` có mặt trong log mà công cụ vẫn ra ngoài thư mục
`2026-12` · vấp 1 · đã đo · đúng với Antigravity CLI 1.6.4, máy đặt *Non-Workspace File Access* là `allow`
**Thấy:** `--settings` mang `allowNonWorkspaceAccess: false`, mode `accept-edits`; lượt gọi vẫn đọc và ghi được file ngoài thư mục chạy, còn `permissions.deny` cho lệnh shell thì có hiệu lực. Đổi sang `toolPermission: strict` thì đọc ngoài bị từ chối, nhưng đọc trong thư mục cũng vậy: bốn cách viết `permissions.allow`, kể cả `read_file(*)`, đều không mở được, và lượt chạy kết thúc ngay ở lần từ chối đầu (`denied_actions`), vẫn báo `SUCCESS`. **Vì:** chính sách chung ở `~/.gemini/config/config.json` thắng khoá của lượt *(suy luận từ log và kết quả)*.
**Làm:** không tin cấu hình nhốt vì log in nó ra: thử bằng một lượt thật bảo nó vượt rào, mỗi việc cấm một lượt vì lần từ chối đầu huỷ các việc sau (việc bị huỷ vẫn báo `DONE`), soát file trên đĩa. Nhốt được khi developer đổi cài đặt chung của máy *(chưa thử)*; agent không tự đổi.

### Một luật hook chặn hàng trăm lần dù lời chặn đã nói rõ cách làm đúng
`2026-12` · vấp 1 · đã đo · đúng với hook chặn rồi nhắc ở lúc gọi công cụ, phiên dài compact nhiều lần
**Thấy:** hook-log 14 ngày của một dự án: ba luật về lệnh shell chặn 493 lần, 430 là lần đầu của phiên (189) hoặc lần đầu sau một lần compact (241); lặp trong cùng chặng chỉ 63. **Vì:** lời chặn chỉ sống trong context của chặng đó; phiên mới và bản tóm sau compact không giữ nó, nên mỗi chặng trả lại một lượt gọi.
**Làm:** trước khi sửa một luật chặn nhiều, tách lần đầu của chặng khỏi lần lặp trong chặng bằng `context_audit.py hooks` (cột `đầu phiên`, `sau compact`, `lặp chặng`; mốc là dòng compact của cùng phiên trong log). Lần đầu chiếm đa số thì nhắc trước ở lúc mở phiên và sau compact (hiệu quả *chưa đo*: đo lại bằng `hooks --since <ngày lời nhắc có hiệu lực>`); lặp trong chặng chiếm đa số thì lời chặn chưa đủ rõ hoặc luật chặn oan, phát lại trên luật hiện tại (`hooks --replay`).

### Một luật hook vẫn chặn đều sau khi công cụ nó né lỗi đã được sửa
`2026-12` · vấp 1 · đã đo · đúng với hook, luật, ghi chú sinh ra để né lỗi của harness, thư viện, engine
**Thấy:** luật chặn `\\` trong heredoc né một lỗi của Bash tool trên Windows; harness sửa lỗi ở 2.1.340, changelog còn khuyên bỏ hook loại này, luật vẫn chặn thêm 103 lần tới 2.1.358 và vừa được đưa thêm vào lời nhắc đầu phiên. **Vì:** luật không ghi phiên bản đã đo nên không gì gợi kiểm lại, mà mỗi lần chặn trông như máy canh đang làm việc.
**Làm:** luật né lỗi ghi phiên bản đã đo và ca tái hiện. Trước khi sửa, nhắc thêm hay nâng cấp một luật như vậy: chạy lại ca tái hiện trên bản đang dùng, tìm từ khoá trong changelog (Claude Code: `~/.claude/cache/changelog.md`); lỗi hết thì gỡ luật cùng lời nhắc, ca kiểm, tài liệu của nó.
