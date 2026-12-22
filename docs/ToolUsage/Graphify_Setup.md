# Cài graphify cho một dự án (Claude Code + Antigravity)

Cập nhật: 2026-12-20.

Quy trình cài một lần để **Claude Code** và **Google Antigravity** dùng chung một đồ thị `graphify-out/`, chung một nguồn
luật trong `AGENTS.md`, và không đẻ file xung đột.

> **Không chạy `graphify antigravity install` hay `graphify install --project --platform antigravity` trên Windows:**
> - Trên Windows, `--project --platform antigravity` chép nhầm bản skill Bash của Linux thay vì PowerShell.
> - Installer đó tạo `.agents/rules/graphify.md` (bảo chạy tay `graphify update .`, trái với luật git hook) và
>   `.agents/workflows/graphify.md` (workflow legacy), khiến Antigravity nạp luật graphify hai lần và mâu thuẫn nhau.
> - Tương tự, không để `graphify install --project` (Claude) ghi trùng khối `## graphify` vào `CLAUDE.md` hay gắn hook
>   `hook-guard` riêng một phía làm lệch hành vi giữa hai harness.

## Cài đặt (chạy tại gốc dự án)

1. **Cài graphify** (một lần mỗi máy):
   ```bash
   uv tool install graphifyy
   ```

2. **Cài skill `/graphify` cho hai harness** (chỉ chép skill, không sinh rule/workflow thừa):
   - **Antigravity (project-scoped):**
     - Windows: `graphify install --project --platform antigravity-windows` → chỉ ghi `.agents/skills/graphify/` (bản PowerShell).
     - macOS / Linux: `graphify install --project --platform agents` → chỉ ghi `.agents/skills/graphify/`.
   - **Claude Code:**
     - Khuyên dùng bản global một lần mỗi máy: `graphify install --platform windows` (Windows) hoặc `graphify install` (macOS/Linux).
     - Hoặc nếu muốn giữ project-scoped trong `.claude/skills/graphify/`: chạy `graphify install --project --platform windows`
       (hay `--platform claude`), sau đó giữ `CLAUDE.md` chỉ là `@AGENTS.md` (xoá khối `## graphify` vừa bị chèn vào
       `CLAUDE.md` và bỏ `graphify hook-guard` trong `.claude/settings.json` nếu có).

3. **Đặt một khối `## graphify` duy nhất trong `AGENTS.md`** (được `CLAUDE.md` nhập qua `@AGENTS.md`):
   ```markdown
   ## graphify

   This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

   Rules:
   - For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
   - If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
   - Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
   - Do not run `graphify update .` by hand after code changes: the git post-commit hook rebuilds the graph in the background.
   - When `/graphify` skill instructs dispatching parallel subagents via the `Agent` tool, use `invoke_subagent` (or `run_workflow`) on Antigravity.
   ```

4. **`.gitignore` của dự án** (mỗi máy tự build graph và cài skill theo hệ điều hành):
   ```gitignore
   graphify-out/
   .claude/skills/graphify/
   .agents/skills/graphify/
   ```
   Nếu trước đó từng chạy `graphify antigravity install`, xoá `.agents/rules/graphify.md` và `.agents/workflows/graphify.md`
   (`agent_hooks.py install --check` cũng cảnh báo nếu hai file này còn tồn tại cạnh `## graphify` trong `AGENTS.md`).

5. **Build graph lần đầu:** mở Claude Code hoặc Antigravity, gõ `/graphify`. Phạm vi quét nằm trong `.graphifyignore`; kết
   quả ra `graphify-out/`.

6. **Cài git hook tự rebuild** (một lần mỗi máy — hoạt động giống nhau cho cả hai harness):
   ```bash
   graphify hook install
   ```

7. **Thêm khối graphify vào `.git/hooks/post-merge`** để `git pull` cũng rebuild (nối vào cuối, không ghi đè hook Git LFS):
   - Git Bash / macOS / Linux:
     ```bash
     [ -f .git/hooks/post-merge ] || printf '#!/bin/sh\n' > .git/hooks/post-merge
     grep -q '^# graphify-hook-start' .git/hooks/post-merge || sed -n '/^# graphify-hook-start/,/^# graphify-hook-end/p' .git/hooks/post-commit | sed 's|^CHANGED=.*|CHANGED=$(git diff --name-only ORIG_HEAD HEAD 2>/dev/null)|' >> .git/hooks/post-merge
     chmod +x .git/hooks/post-merge
     ```
   - Windows PowerShell 5.1:
     ```powershell
     $pm = '.git/hooks/post-merge'
     if (-not (Test-Path $pm)) { [IO.File]::WriteAllText((Resolve-Path '.git/hooks').Path + '\post-merge', "#!/bin/sh`n", (New-Object Text.UTF8Encoding $false)) }
     $cur = [IO.File]::ReadAllText((Resolve-Path $pm).Path)
     if ($cur -notmatch '(?m)^# graphify-hook-start') {
       $pc = [IO.File]::ReadAllText((Resolve-Path '.git/hooks/post-commit').Path)
       if ($pc -match '(?ms)(^# graphify-hook-start.*?^# graphify-hook-end\r?\n?)') {
         $blk = $Matches[1] -replace '(?m)^CHANGED=.*$', 'CHANGED=$(git diff --name-only ORIG_HEAD HEAD 2>/dev/null)'
         [IO.File]::AppendAllText((Resolve-Path $pm).Path, "`n" + ($blk -replace "`r`n", "`n"), (New-Object Text.UTF8Encoding $false))
       }
     }
     ```

8. **Tuỳ chọn — Graphify MCP server:**
   - **Antigravity:** cấu hình trong `~/.gemini/config/mcp_config.json` (lưu ý CLI graphify in đường dẫn cũ
     `~/.gemini/antigravity/mcp_config.json`, đường dẫn đúng của Antigravity là `~/.gemini/config/mcp_config.json`):
     ```json
     "graphify": {
       "command": "uv",
       "args": ["run", "--with", "graphifyy", "--with", "mcp", "-m", "graphify.serve", "<đường dẫn tuyệt đối tới graphify-out/graph.json>"]
     }
     ```
   - **Claude Code:** cấu hình tương đương trong `.mcp.json` dự án hoặc `~/.claude.json`.

## Dùng hàng ngày

- Hỏi về code: `graphify query "<câu hỏi>"` ở terminal, hoặc `/graphify query "..."` trong chat.
- Sửa file `.md` (git hook chỉ rebuild AST cho code): `/graphify . --update` trong chat.
- Commit, pull, đổi nhánh: git hook tự rebuild nền. Log ở `~/.cache/graphify-rebuild.log`.
