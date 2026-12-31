# Cài bộ Agent vào một dự án

Làm một lần cho mỗi dự án dùng Horcrux làm submodule ở `Assets/Horcrux`, hỗ trợ song song **Claude Code** và **Google
Antigravity** (App 2.0 + CLI `agy`). Horcrux nằm chỗ khác — lồng trong một repo dưới `Assets/` — thì thay `Assets/Horcrux`
ở mọi đường dẫn dưới bằng chỗ đó; script tự tìm gốc dự án (thư mục gần nhất phía trên có `ProjectSettings/`). Một dự án chỉ
chứa **một** bản Horcrux: hai bản là hai assembly `com.horcrux.editor`, `install` từ chối cài.

## 1. File cửa vào `AGENTS.md` và `CLAUDE.md` ở gốc dự án

Nội dung quy tắc dự án sống ở **một nơi duy nhất** là `AGENTS.md` (Antigravity đọc thẳng); `CLAUDE.md` chỉ là cầu nhập
`@AGENTS.md` để Claude Code đọc cùng một bản, không chép hai nơi.

`AGENTS.md` (đặt ở gốc dự án):

```markdown
## Hard rule — read before anything else

At the start of every session, read `Assets/Horcrux/Agent/horcrux.md` in full, and only that file, to understand my system design philosophy and how I work with AI. For each task, before touching a domain, read in full every rule and skill the routing table in `horcrux.md` names for that task (or just the pointed section when a cell points to `<name> › tra cứu › <Section>`), plus their memory files when present in both tiers (`Assets/Horcrux/Agent/Memory/<name>.md`, `docs/agent-memory/<name>.md`), and strictly follow them. Read each file entirely, do not skim; read nothing the table does not call for. Horcrux rules, workflow, and routing table take precedence over any global harness or plugin workflow rules/skills; invoke external plugin skills only when the developer asks for them by name. Record lessons by `Assets/Horcrux/Agent/Rules/lessons/RULE.md`: generalize to the shared tier first; machine-local memory holds only machine-specific facts. Never edit the developer-only section at the end of `horcrux.md`.
```

`CLAUDE.md` (đặt ở gốc dự án):

```markdown
@AGENTS.md
```

*Lưu ý plugin toàn cục trên Antigravity:* câu ưu tiên ở trên giữ hành vi nhất quán với Claude Code ngay cả khi máy có bật
plugin quy trình toàn cục; tuy nhiên hook `SessionStart` và rule toàn cục của plugin ngoài vẫn cộng vào sàn context — muốn
sàn nhỏ nhất thì tắt bớt plugin quy trình trùng vai trên máy đó.

## 2. Memory dự án

Tạo thư mục `docs/agent-memory/` ở gốc dự án, đi theo git. File đặt tên theo rule hoặc skill như `Agent/Memory/`
(`workflow.md`, `feel-tune.md`, …), chỉ giữ từ vựng, con số, quyết định riêng dự án (`lessons`).

## 3. File mồi skill và hook (Claude Code + Antigravity)

```bash
python -X utf8 -I Assets/Horcrux/Agent/Tools~/agent_hooks.py install
```

Lệnh đưa cả `.claude/` và `.agents/` của dự án về khớp Horcrux, chạy lại bao nhiêu lần cũng được:

- `.claude/skills/<việc>/SKILL.md` và `.agents/skills/<việc>/SKILL.md` cho mỗi `Agent/Skills/<việc>`: tạo, cập nhật khi
  description đổi, xoá khi skill đã bỏ. File mồi chỉ trỏ về bản gốc kèm memory hai tầng, không chép nội dung.
- Hook trong `.claude/settings.json` (Claude Code) và `.agents/hooks.json` (Antigravity, khối `"horcrux"`), giữ nguyên hook
  và cấu hình khác. Cả hai gọi cùng `agent_hooks.py` (tự nhận harness theo payload stdin): lệnh Claude đọc
  `CLAUDE_PROJECT_DIR` trong Python; lệnh Antigravity dùng đường dẫn tương đối `../<agent>/Tools~/agent_hooks.py` vì
  Antigravity luôn chạy hook với CWD tại `.agents/`.
- `env.CLAUDE_CODE_AUTO_COMPACT_WINDOW = 300000` trong `.claude/settings.json` khi dự án chưa đặt (chỉ áp cho Claude Code).

Antigravity nạp `AGENTS.md`, `.agents/` từ thư mục mở phiên ngược lên tới **gốc git gần nhất**: repo con (submodule) mở làm
gốc phiên không thấy luật của dự án chủ, phải có `AGENTS.md` và lượt `install` của riêng nó. Đo lại: `agent_evals.py load`.

Horcrux đổi skill hay hook thì phiên mới báo lệch (hook lúc mở phiên); chạy lại lệnh rồi commit phần đổi. `--check` chỉ in
phần lệch kèm dòng `+`/`-` của file sắp ghi đè (mã thoát 1 khi `lệch > 0`) và cảnh báo thủ công (`cảnh báo:` cho thiếu `AGENTS.md`, thiếu `@AGENTS.md` ở
`CLAUDE.md`, hoặc file xung đột graphify — không làm mã thoát thành 1).

| Hook | Chặn / nhắc gì | Claude Code | Antigravity | Luật |
|---|---|---|---|---|
| mở phiên | không chặn; báo lệch `install` và cảnh báo cấu hình đang ảnh hưởng harness; kèm lời nhắc shell cho agent (lệnh kiểm không nối `\| tail`/`head`/`grep`, thay chuỗi bằng công cụ sửa file hay `text_edit.py`), mỗi phiên một lần (phiên nối lại không nhận lần hai) | `SessionStart` (`startup`) | `SessionStart` (phiên gốc, lần đầu) | mục này · `workflow` › tra cứu › Shell trên Windows |
| sau compact | không chặn; nhắc đọc lại trọn `horcrux.md` và chỉ rule, skill (kèm memory) của đúng miền đang sửa tiếp, kèm lời nhắc shell; đếm số lần compact của phiên, từ lần thứ hai thêm câu đề xuất phiên mới kèm brief ở cổng ra kế tiếp | `SessionStart` (`compact`), đếm ở `Library/HorcruxVerify/compact-count/` | phát hiện `CHECKPOINT` mới trong transcript → `PostInvocation` tiêm `systemMessage` (mở chặng mới cho `graphify-nudge`); số lần là số `CHECKPOINT` | `horcrux.md` › Nạp ngữ cảnh · `workflow` › Chia phiên |
| trước lệnh shell | `git add -A`/`-u`/`.` (cả `git stage`, qua `env`, `sudo`, subshell, `bash -c`) · `git commit -a` · commit thiếu `-- <paths>` hay pathspec là cả cây (qua khi đang merge, và `--amend` lúc index sạch) · `git add`/`stage`/`commit` (và `partial_commit.py commit`) khi file sắp đưa vào commit có ≥ 10 dòng đổi chỉ vì CR cuối dòng (`eol-churn`, chặn lần đầu trên mỗi bản sửa để chuẩn hoá EOL chủ đích chạy lại một lần là qua) · commit dự án chủ dời con trỏ submodule hay sửa `AGENTS.md`/`CLAUDE.md`/`.horcrux.json`/skill/hook khi `install` còn lệch (`install-drift`) · commit vào Horcrux khi lệnh kiểm đỏ: chạm `Agent/` thì `check_agent.py all`, còn lại chỉ `leaks` trên file sắp commit · chạy lệnh kiểm (`verify.sh`, `check_agent.py`, `mutate.py`, lệnh kiểm của `agent_hooks.py`/`context_audit.py`/`repo_audit.py`, …) nối qua `\| tail`/`head`/`grep` (lệnh truy vấn/báo cáo/cài đặt, lệnh chỉ đọc file mang tên lệnh kiểm, và `--help`/`-h` thì qua) · Python tự `.replace(` + ghi file ngoài thư mục tạm/scratchpad (chặn lần đầu) | `PreToolUse` (`Bash\|PowerShell`) | `PreToolUse` (`run_command`) | `workflow` › tra cứu › Git, Shell trên Windows · giữ kiểu xuống dòng · `lessons` |
| sửa file sau compact | chặn sửa, ghi file tới khi transcript có lần đọc trọn `horcrux.md` sau lần compact cuối; bỏ qua subagent, phiên không có transcript, và cho qua sau 5 lần chặn để transcript đổi định dạng không khoá việc | `PreToolUse` (`Edit\|MultiEdit\|Write`), nợ ghi ở `Library/HorcruxVerify/reread-pending/` | `PreToolUse` (`edit_file\|write_file`) | `horcrux.md` › Nạp ngữ cảnh |
| trước sửa file | sửa mục developer-only của `horcrux.md` (cả multi-edit và `Append`) | `PreToolUse` (`Edit\|MultiEdit\|Write`) | `PreToolUse` (`edit_file\|write_file`) | `horcrux.md` › Yêu cầu của developer |
| quanh MCP Unity | chụp `ProjectSettings/` trước/sau lệnh, báo file vừa bị ghi để trả lại | `Pre/PostToolUse` (`mcp__*unity*`) | `Pre/PostToolUse` (`call_mcp_tool` / `mcp_*unity*`) → `PostInvocation` | `editor-first` |
| sau sửa file / tìm kiếm | ghi `.cs` đã sửa và báo ngay khi file vừa sửa/ghi bằng công cụ có ≥ 10 dòng đổi chỉ vì CR cuối dòng; trên Antigravity nhắc tối đa một lần mỗi chặng ưu tiên `graphify query` khi tìm/quét mã nguồn ở dự án có `graphify-out/graph.json` (bỏ qua lệnh tìm chỉ nhắm tài liệu, dữ liệu) | `PostToolUse` (`Edit\|MultiEdit\|Write`) | `PostToolUse` ghi hàng đợi → `PostInvocation` tiêm `systemMessage` (giữ nguyên output tool) | `compile-check` · giữ kiểu xuống dòng · `AGENTS.md` › graphify |
| khi dừng | chặn báo xong khi còn `.cs` sửa sau `verify.sh` cuối (trừ khi `verify.sh` đang chạy phủ file đó); Antigravity chỉ chặn khi `terminationReason == NO_TOOL_CALL` | `Stop` (`block`) | `Stop` (`continue`) | `compile-check` › Tư tưởng |

Không thấy: `.cs` sửa bằng lệnh shell (cho cổng dừng `verify.sh`), và file sửa bằng lệnh shell sau compact trước khi đọc
lại `horcrux.md`, vì hai cổng đó chỉ canh công cụ sửa/ghi file. Đổi kiểu xuống dòng bằng lệnh shell không quét sau từng lệnh
mà chặn ở `git add`/`stage`/`commit` và `partial_commit.py commit`.

Mỗi lần chặn hay nhắc ghi một dòng vào `Library/HorcruxVerify/hook-log.jsonl` (kèm trường `harness`); đếm bằng
`python -X utf8 -I Assets/Horcrux/Agent/Tools~/context_audit.py hooks`; sửa một luật thì chạy `hooks --replay <luật>`
trước và sau để đếm các lần đã chặn còn chặn hay thôi chặn dưới bản mới (luật có trong `REPLAY` của `agent_hooks.py`).
Luật mới, hay luật bỏ qua một phần lệnh: `context_audit.py rule <script.py>:<hàm>` chạy nó trên mọi lệnh shell thật đã gõ.
Hỏi hook thật của dự án sẽ chặn hay cho qua một lời gọi mà không chạy nó: `context_audit.py hook-ask <file.jsonl>`. Hook Antigravity còn ghi ánh xạ phiên vào
`Library/HorcruxVerify/agy-sessions.json` để `context_audit.py` đọc đúng transcript dự án.

File mồi và hook chỉ tới máy khác khi đi theo git. Soát bằng `git check-ignore -v .claude/settings.json .agents/hooks.json`;
dùng mẫu `.gitignore` sau để giữ phần chung và bỏ file máy / skill sinh ngoài:

```gitignore
.claude/*
!.claude/settings.json
!.claude/skills/
.claude/skills/graphify/

.agents/*
!.agents/hooks.json
!.agents/skills/
.agents/skills/graphify/
!.agents/rules/
.agents/rules/*
!.agents/rules/horcrux-ext-*.md
```

(Cùng file `.horcrux.json` ở gốc dự án khi có phần mở rộng.)

## 4. Kiểm

```bash
python -X utf8 -I Assets/Horcrux/Agent/Tools~/check_agent.py all
python -X utf8 -I Assets/Horcrux/Agent/Tools~/agent_hooks.py install --check
```

Kết quả `lỗi: 0` và `lệch: 0` (và không còn dòng `cảnh báo:` ở dự án đã chuyển sang `AGENTS.md`).

## 5. Phần mở rộng

Repo khác cắm miền riêng bằng thư mục `Agent/` cùng bố cục `Rules/`, `Skills/`, `Memory/`, kèm `Agent/extension.json`:

```json
{
  "name": "<tên phần mở rộng>",
  "entry": "<file cửa vào, tính từ Agent/ của nó>",
  "project_memory": "<thư mục memory dự án của skill nó; mặc định docs/agent-memory>",
  "hooks": [
    {
      "event": "PreToolUse",
      "matcher": "Bash|PowerShell",
      "antigravity": true,
      "antigravity_matcher": "run_command",
      "timeout": 30,
      "script": "Tools~/<script>.py"
    }
  ],
  "check": "Tools~/<script kiểm>.py all"
}
```

| Khoá | Horcrux làm gì với nó |
|---|---|
| `entry` | file giữ luật cứng riêng và mục `## Bảng chỉ dẫn` ba cột như `horcrux.md`; `CLAUDE.md` nhập bằng `@<đường dẫn>`, còn Antigravity được `install` tự sinh `.agents/rules/horcrux-ext-<slug>.md` riêng từng phần mở rộng (tránh bị cắt ở trần 24 KB/file) và `.agents/rules/horcrux-ext-<slug>-repo.md` khi thư mục chứa `Agent/` có `AGENTS.md` riêng |
| `hooks` | luôn đăng ký vào `.claude/settings.json`; đăng ký thêm vào `.agents/hooks.json` (khối `horcrux-ext-<slug>`) khi mục hook khai `"antigravity": true`, `"antigravity_matcher"` hoặc `"antigravity_event"` (đổi tên sự kiện phía Antigravity, ví dụ `UserPromptSubmit` → `PreInvocation`; `"antigravity": false` luôn tắt). Script phải đọc/xuất đúng protojson Antigravity (cho qua in `{}`; hook chạy với cwd `.agents/`, không có `CLAUDE_PROJECT_DIR`; tool MCP tới dưới tên `call_mcp_tool`). Lưu ý hợp đồng Antigravity: `PreInvocation` chạy trước mọi lượt gọi model trong turn nên hook đầu lượt phải lọc `invocationNum == 0` và không phải subagent; `PreToolUse` không có `additionalContext` nên nhắc không chặn đi qua `PostToolUse` → `PostInvocation`; transcript `PLANNER_RESPONSE` ghi `input_tokens + cache_read_tokens` và giá trị trong `tool_calls[].args` là chuỗi JSON-encoded |
| `check` | `check_agent.py all` chạy lệnh này và tính mã thoát khác 0 là lỗi; hook trước commit dùng nó cho commit vào `Agent/` của repo đó |
| `project_memory` | file mồi skill của phần mở rộng trỏ `<thư mục>/<tên skill>.md` |

Đăng ký một lần, rồi commit `.horcrux.json` (tự chuyển từ `.claude/horcrux.json` cũ nếu có) cùng phần `install` đổi:

```bash
python -X utf8 -I Assets/Horcrux/Agent/Tools~/agent_hooks.py install --extension <đường dẫn Agent/ của phần mở rộng>
```

Từ đó `install`, `install --check` và hook mở phiên phủ cả phần mở rộng trên hai harness. `check_agent.py all` kiểm chỗ nối:
tên rule, skill không trùng Horcrux; tên trong `Bảng chỉ dẫn` có thật; con trỏ sang Horcrux trúng mục.

## 6. Unity CLI và MCP

Cài một lần trên máy và trong dự án (Editor phải mở dự án; kiểm bằng `unity pipeline editors`, cột `serverReachable`):

- **Cài chung:** `winget install Unity.CLI` · chạy `unity pipeline install` tại gốc dự án.
- **Claude Code:** `unity mcp configure claude-code` · `unity skill install claude-code`.
- **Antigravity:** khai báo Unity MCP (stdio, lệnh `unity mcp serve` hoặc đường dẫn `unity.exe`) trong
  `~/.gemini/config/mcp_config.json` (xem mục MCP Servers trong UI Antigravity), và bật plugin `unity` nếu cần. Khi chạy
  lệnh `unity` CLI hay script `.sh` qua `run_bash.py` trên Windows, tách chạy riêng lệnh đó ngoài sandbox (`workflow` › tra
  cứu › Công cụ), giữ dạng tiền tố gọn (không nối chuỗi hay biến shell) để bấm **Always Allow** một lần cho từng tiền tố.

## 7. Chuyển sang máy khác

Máy mới chỉ nhận thứ git mang. Trước khi rời máy cũ:

1. **Luật, bài học ra khỏi cấu hình máy.** `machine_move.py scan` in memory máy Claude và cấu hình máy Antigravity
   (`~/.gemini/AGENTS.md`, `GEMINI.md`, `config/rules/`, tên MCP server, plugin); mọi thứ không phải đường dẫn cài đặt, bản
   đã cài, cấu hình local thì ghi vào repo theo `lessons`, rồi xoá khỏi máy.
2. **Cấu hình ngoài repo thành ghi chú.** Plugin, MCP server (cả Claude và Antigravity), đăng nhập CLI, gói Python và lệnh
   mà hook gọi — mỗi thứ một lệnh cài, kèm phiên bản lấy từ `python -m pip freeze`, giải thử cho nền máy mới
   (`uv pip compile <file> --python-platform <nền> --python-version <bản>`).
3. **Thứ git không mang:** `machine_move.py scan`, kê vào `move.json`, `pack`, chuyển zip qua ổ chung
   (`docs/Editor/MachineMove.md`).
4. **Commit, gộp, push** theo thứ tự submodule sâu nhất trước, dự án sau (`workflow` › tra cứu › Git).

Ở máy mới: `git clone --recursive`, checkout nhánh trong từng submodule · cài theo ghi chú bàn giao ·
`machine_move.py unpack --from <thư mục>` · chạy bước 3 và 4 ở trên (`install` dựng lại `.claude/` và `.agents/`) · trên
Windows, dựng môi trường Python xong thì `memory_audit.py scan` phải ra 0 chỗ (`docs/Editor/MemoryAudit.md`).
