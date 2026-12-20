# Cài bộ Agent vào một dự án

Làm một lần cho mỗi dự án dùng Horcrux làm submodule ở `Assets/Horcrux`. Horcrux nằm chỗ khác — lồng trong một repo
dưới `Assets/` — thì thay `Assets/Horcrux` ở mọi đường dẫn dưới bằng chỗ đó; script tự tìm gốc dự án (thư mục gần nhất
phía trên có `ProjectSettings/`). Một dự án chỉ chứa **một** bản Horcrux: hai bản là hai assembly `com.horcrux.editor`,
`install` từ chối cài.

## 1. `CLAUDE.md` ở gốc dự án

```markdown
## Hard rule — read before anything else

At the start of every session, read `Assets/Horcrux/Agent/horcrux.md` in full, and only that file, to understand my system design philosophy and how I work with AI. For each task, before touching a domain, read in full every rule and skill the routing table in `horcrux.md` names for that task, plus their memory files when present in both tiers (`Assets/Horcrux/Agent/Memory/<name>.md`, `docs/agent-memory/<name>.md`), and strictly follow them; every task that creates or changes anything reads `workflow` and `reuse-gate` this way. Read each file entirely, do not skim; read nothing the table does not call for. Record lessons by `Assets/Horcrux/Agent/Rules/lessons/RULE.md`: generalize to the shared tier first; machine-local memory holds only machine-specific facts. Never edit the developer-only section at the end of `horcrux.md`.
```

## 2. Memory dự án

Tạo thư mục `docs/agent-memory/` ở gốc dự án, đi theo git. File đặt tên theo rule hoặc skill như `Agent/Memory/`
(`workflow.md`, `feel-tune.md`, …), chỉ giữ từ vựng, con số, quyết định riêng dự án (`lessons`).

## 3. File mồi skill và hook

```bash
python -X utf8 -I Assets/Horcrux/Agent/Tools~/agent_hooks.py install
```

Lệnh đưa `.claude/` của dự án về khớp Horcrux, chạy lại bao nhiêu lần cũng được:

- `.claude/skills/<việc>/SKILL.md` cho mỗi `Agent/Skills/<việc>`: tạo, cập nhật khi description đổi, xoá khi skill đã bỏ.
  File mồi chỉ trỏ về bản gốc để Claude Code tìm thấy skill, không chép nội dung.
- Hook trong `.claude/settings.json`, giữ nguyên hook và cấu hình khác. Mọi sự kiện gọi cùng `agent_hooks.py`; lệnh
  đọc `CLAUDE_PROJECT_DIR` trong Python nên chạy như nhau dù Claude Code gọi hook bằng bash hay PowerShell.
- `env.CLAUDE_CODE_AUTO_COMPACT_WINDOW = 300000` khi dự án chưa đặt: mỗi lần gọi model gửi lại cả context, nên compact
  ở 300k token thay vì sát trần cửa sổ; giá trị dự án đã đặt thì giữ.

Horcrux đổi skill hay hook thì phiên mới báo lệch (hook lúc mở phiên); chạy lại lệnh rồi commit phần đổi. `--check` chỉ
in phần lệch, không ghi.

| Hook | Chặn gì | Luật |
|---|---|---|
| mở phiên | không chặn; báo khi file mồi hay hook lệch Horcrux | mục này |
| sau compact | không chặn; nhắc agent đọc lại trọn `horcrux.md` và luật của việc đang làm, vì file đọc bằng Read chỉ còn bản tóm tắt | `horcrux.md` › Nạp ngữ cảnh |
| trước lệnh shell | `git add -A`, `-u`, `.` · `git commit -a` · commit không `-- <paths>` (trừ lúc merge) · commit vào `Agent/` khi `check_agent.py` báo lỗi ở chính file đó · Windows: lệnh Bash có `\\` trong thân heredoc hay nháy đơn (Git Bash gộp thành `\` sau hook) | `workflow` › tra cứu › Git · `workflow` › tra cứu › Shell trên Windows · `lessons` |
| trước lệnh shell | mã Python viết thẳng trong lệnh (heredoc, `-c`) vừa `.replace(` trên chuỗi vừa ghi file: chặn lần đầu, chỉ sang `text_edit.py`; chạy lại nguyên lệnh thì qua (regex, logic tool không làm). Thay trên bytes để qua | `workflow` › tra cứu › Shell trên Windows |
| quanh lệnh MCP Unity (`mcp__*unity*`) | không chặn lệnh đã chạy; chụp file `ProjectSettings/` mà `git status` báo trước và sau lệnh, lệnh vừa ghi file nào thì báo agent trả lại: đổi giá trị thì đặt lại bằng lệnh; chỉ khác xuống dòng mà sạch trước khi phiên ghi thì `git checkout`; file đã sửa từ trước (có thể của developer) không checkout. Thêm ~0,4 s mỗi lệnh | `editor-first` |
| trước sửa file | sửa mục developer-only của `horcrux.md` | `horcrux.md` › Yêu cầu của developer |
| sau sửa file, khi dừng | báo xong khi còn `.cs` agent sửa sau lần `verify.sh` chạy tới cuối gần nhất (xanh hay đỏ); chặn một lần mỗi lượt dừng | `compile-check` › Luật |
| sau lệnh shell, sau sửa file | không chặn lệnh đã chạy; báo agent khi git ghi nhận ≥ 10 dòng của một file đổi chỉ vì CR cuối dòng, ở dự án hay submodule. Đo trên diff: `core.autocrlf=true` chuẩn hoá CR nên im; `autocrlf=false` hay file `-text` thì đổi kiểu xuống dòng thành diff cả file. Mỗi file báo một lần cho mỗi lần sửa | ghi giữ kiểu xuống dòng của file gốc |

Không thấy: `.cs` sửa bằng lệnh shell, vì hook chỉ ghi file sửa qua Edit, Write.

Mỗi lần chặn hay nhắc ghi một dòng vào `Library/HorcruxVerify/hook-log.jsonl` (ở lại máy); đếm bằng
`python -X utf8 -I Assets/Horcrux/Agent/Tools~/context_audit.py hooks`.

File mồi skill và hook chỉ tới máy khác khi đi theo git: dự án ignore cả `.claude/` thì máy khác không có gì. Soát bằng
`git check-ignore -v .claude/settings.json`; bị ignore thì đổi dòng `.claude/` thành `.claude/*`, `!.claude/settings.json`,
`!.claude/skills/`, và `!.claude/horcrux.json` khi dự án có phần mở rộng (worktree, `settings.local.json` vẫn ở lại máy).

## 4. Kiểm

```bash
python -X utf8 -I Assets/Horcrux/Agent/Tools~/check_agent.py all
python -X utf8 -I Assets/Horcrux/Agent/Tools~/agent_hooks.py install --check
```

Kết quả `lỗi: 0` và `lệch: 0`.

## 5. Phần mở rộng

Repo khác (một tool, một bộ skill miền) cắm vào bộ này bằng thư mục `Agent/` của chính nó, cùng bố cục `Rules/`,
`Skills/`, `Memory/`, kèm `Agent/extension.json`:

```json
{
  "name": "<tên phần mở rộng>",
  "entry": "<file cửa vào, tính từ Agent/ của nó>",
  "project_memory": "<thư mục memory dự án của skill nó; mặc định docs/agent-memory>",
  "hooks": [{"event": "PreToolUse", "matcher": "Bash|PowerShell", "timeout": 30, "script": "Tools~/<script>.py"}],
  "check": "Tools~/<script kiểm>.py all"
}
```

| Khoá | Horcrux làm gì với nó |
|---|---|
| `entry` | file giữ luật cứng riêng và mục `## Bảng chỉ dẫn` ba cột như `horcrux.md`; `CLAUDE.md` dự án nhập nó bằng một dòng `@<đường dẫn>` sau đoạn hard rule ở bước 1 |
| `hooks` | `install` thêm mỗi (sự kiện, script) một dòng lệnh riêng vào `.claude/settings.json`; script nhận JSON hook trên stdin, tự chạy, không qua `agent_hooks.py` của Horcrux |
| `check` | `check_agent.py all` chạy lệnh này và tính mã thoát khác 0 là lỗi; hook trước commit dùng nó cho commit vào `Agent/` của repo đó. Dòng lỗi dùng cùng từ khoá với `check_agent.py` |
| `project_memory` | file mồi skill của phần mở rộng trỏ `<thư mục>/<tên skill>.md` |

Đăng ký một lần, rồi commit `.claude/horcrux.json` cùng phần `install` đổi:

```bash
python -X utf8 -I Assets/Horcrux/Agent/Tools~/agent_hooks.py install --extension <đường dẫn Agent/ của phần mở rộng>
```

Từ đó `install`, `install --check` và hook mở phiên phủ cả phần mở rộng: file mồi cho skill của nó, hook nó khai, gỡ
dòng lệnh của script đã mất. `check_agent.py all` kiểm chỗ nối: tên rule, skill không trùng tên của Horcrux; tên trong
`Bảng chỉ dẫn` của nó có thật; con trỏ `` `tên` › Mục `` từ file của nó sang rule, skill Horcrux trúng mục. Khuôn, trần,
con trỏ nội bộ của phần mở rộng do lệnh `check` của nó lo. Memory nó đặt ở `Agent/Memory/<tên>.md` cùng tên một skill
Horcrux được file mồi skill đó trỏ tới.

## 6. Chuyển sang máy khác

Máy mới chỉ nhận thứ git mang. Trước khi rời máy cũ:

1. **Luật, bài học ra khỏi memory máy.** `machine_move.py scan` in memory máy của agent; mọi thứ không phải đường dẫn cài
   đặt, bản đã cài, cấu hình local thì ghi vào repo theo `lessons`, rồi xoá khỏi memory máy.
2. **Cấu hình ngoài repo thành ghi chú.** Plugin, MCP server, đăng nhập CLI, gói Python và lệnh mà hook trong
   `.claude/settings.json` gọi (hook gọi lệnh chưa cài thì lỗi mỗi lượt) — mỗi thứ một lệnh cài, kèm phiên bản, trong ghi
   chú bàn giao của dự án. Phiên bản gói chép từ máy đang chạy (`python -m pip freeze`), không gõ lại: có gói đánh số bốn
   phần, mà `==` ba phần chỉ khớp bản đuôi `.0` nên máy mới báo không có bản nào. Trước khi đưa lệnh, giải thử cả bộ cho
   nền máy mới mà không cài (với uv: `uv pip compile <file> --python-platform <nền> --python-version <bản>`).
3. **Thứ git không mang:** `machine_move.py scan`, kê gói cần mang vào `move.json` của dự án, `pack`; chuyển thư mục zip qua
   ổ chung (`docs/Editor/MachineMove.md`).
4. **Commit, gộp, push** theo thứ tự submodule sâu nhất trước, dự án sau (`workflow` › tra cứu › Git).

Ở máy mới: `git clone --recursive`, rồi checkout nhánh trong từng submodule (clone để submodule ở HEAD tách rời) · cài theo
ghi chú bàn giao · `machine_move.py unpack --from <thư mục>` · bước 3 và 4 ở trên (`install` dựng lại file mồi, hook theo
đường dẫn máy mới) · ghi memory máy mới chỉ cho sự thật của máy đó.
