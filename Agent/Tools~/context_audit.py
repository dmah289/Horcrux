"""Đo ngữ cảnh bộ Agent/ nạp cho agent: theo bảng chỉ dẫn (lý thuyết) và theo transcript Claude Code / Antigravity (thực đọc).

    python -X utf8 -I context_audit.py plan     [--harness claude|agy|all] [--transcripts <dir>]
    python -X utf8 -I context_audit.py sessions [--last N] [--harness claude|agy|all] [--transcripts <dir>]
    python -X utf8 -I context_audit.py files    [--last N] [--harness claude|agy|all] [--transcripts <dir>]
    python -X utf8 -I context_audit.py split    [--last N] [--harness claude|agy|all] [--transcripts <dir>]
    python -X utf8 -I context_audit.py hooks    [--days N] [--harness claude|agy|all] [--since <ngày[Tgiờ]>] [--replay <luật> | --rows <luật> [--width 160]]
    python -X utf8 -I context_audit.py background [--last N] [--transcripts <dir>] [--width 100]
    python -X utf8 -I context_audit.py shell-time [--last N] [--harness claude|agy|all] [--transcripts <dir>] [--check <regex>] [--long N] [--width 160]
    python -X utf8 -I context_audit.py hook-time [--runs 10] [--settings .claude/settings.json]
    python -X utf8 -I context_audit.py hook-ask <file.jsonl> [--settings .claude/settings.json]
    python -X utf8 -I context_audit.py digest   [--session <id | file.jsonl>] [--harness claude|agy|all] [--width 160] [--show <#,#> [--full]] [--with-subagents]
    python -X utf8 -I context_audit.py grep     <regex> [--session <id | file.jsonl>] [--harness claude|agy|all] [--last 20] [--width 160] [--transcripts <dir>]
    python -X utf8 -I context_audit.py rule     <script.py>:<hàm> [--match <regex>] [--last 20] [--width 160] [--transcripts <dir>]
    python -X utf8 -I context_audit.py commit   <hash> [--repo <dir>] [--harness claude|agy|all] [--transcripts <dir>]
    python -X utf8 -I context_audit.py timeline [--session <id | file.jsonl>] [--harness claude|agy|all] [--rows <a-b>] [--top 10] [--width 110] [--transcripts <dir>]
    python -X utf8 -I context_audit.py selftest

plan      mỗi hàng bảng chỉ dẫn: nền (mọi phiên đọc) + Bắt buộc, và khi chạm hết cột Thêm khi chạm. Hàng việc tạo, sửa
          cộng hàng mọi việc tạo, sửa; cột chạm hết cộng thêm hàng ghi bài học. Hàng trỏ một mục (`tên` › Mục)
          tính trọn file: cận trên.
sessions  mỗi phiên: KB và token luật đã đọc · context lượt đầu (sàn: system prompt, tool, file hướng dẫn), lượt cuối,
          đỉnh — `--last 1` cho phiên đang chạy biết đã đủ dài để tách chưa (`workflow` › tra cứu › Phiên mới) · file
          nền chưa đọc trọn trước lần sửa file đầu · số lần compact và nền có được đọc lại sau đó không · KB subagent tự
          đọc luật (`workflow` › tra cứu › Subagent: orchestrator bơm ngữ cảnh, subagent không tự đi đọc).
files     mỗi file luật, skill, memory: số phiên đọc, tổng KB. Nặng mà ít phiên cần → ứng viên tách sang tra cứu; không
          phiên nào đọc → bảng chỉ dẫn trỏ hụt, hoặc file thừa.
split     tách phiên có đáng không, trên N phiên gần nhất: tổng token context mọi lượt, phần nằm ở lượt trên 150k, sàn
          trung vị; rồi phát lại mỗi phiên như thể mở phiên trắng khi context vượt ngưỡng (về sàn + phần nạp lại, cộng
          vài lượt đọc lại) — số trong `workflow` › tra cứu › Phiên mới đo bằng lệnh này. Phát lại giữ nguyên phần
          context mỗi lượt thêm vào, bỏ cú tụt do compact: cận dưới của giá tách, vì phiên mới còn phải khảo sát lại.
          Dòng `sau compact`: context lượt đầu sau mỗi lần compact và số lượt giữa hai lần; gần bằng sàn + phần nạp lại
          thì compact đã làm việc của tách, mở phiên mới không bớt token.
hooks     số lần hook chặn theo luật, từ `Library/HorcruxVerify/hook-log.jsonl` (`agent_hooks.py` ghi). Ba cột tách mỗi
          lần chặn theo chặng nó rơi vào, mốc mở chặng là dòng `compact-reread` của cùng phiên: `đầu phiên` luật đó chặn
          lần đầu trong phiên · `sau compact` lần đầu sau một lần compact · `lặp chặng` chặng đó đã có lời chặn này.
          Hai cột đầu chiếm đa số thì agent chưa từng thấy lời chặn, nhắc trước ở lúc mở phiên và sau compact mới bớt
          được; `lặp chặng` chiếm đa số thì lời chặn chưa đủ rõ hoặc luật chặn oan (`--replay`). Ba chỗ loại lệch với
          điều agent thật thấy: lời gọi cùng một lượt cùng bị chặn đếm là `lặp chặng` dù agent chưa kịp đọc lời chặn ·
          lần chặn trong subagent ghi id phiên cha mà context của nó riêng · phiên mở trước cửa sổ `--days` thì lần
          chặn đầu trong cửa sổ tính là `đầu phiên`. `--since <mốc>` đo một lần sửa lời nhắc trước–sau: xếp loại trên trọn
          cửa sổ rồi in hai bảng theo giờ của lần chặn, trước mốc và từ mốc (giờ máy, như cột `t` của log), mỗi bảng
          kèm số phiên có dòng log và số lần compact, vì hai khoảng dài ngắn khác nhau. `--replay <luật>`
          đưa `detail` của mỗi lần luật đó đã chặn qua bản luật hiện tại: còn chặn bao nhiêu, thôi chặn bao nhiêu, gộp
          theo lệnh — chạy trước và sau khi sửa luật để thấy bản sửa thả đúng ca chặn nhầm mà không thả ca chặn đúng.
          Chỉ luật có trong `agent_hooks.REPLAY` (hiện `check-pipe`): luật khác ghi `detail` đã cắt ở 200 ký tự hay
          chỉ một phần lệnh, chạy lại ra số sai; luật không chạy lại được thì báo, mã thoát 2. `--rows <luật>` in từng
          dòng log của một luật thay cho bảng đếm, theo thứ tự ghi: giờ, harness như dòng ghi (dòng của bản hook cũ
          không có ô này: để trống), 8 ký tự đầu id phiên, event, `detail` cắt ở `--width` — để đọc từng ca trước khi
          dùng số của bảng. Theo `--days`, `--harness`; có `--since` thì chia hai khối trước mốc và từ mốc. Luật không
          có dòng nào trong cửa sổ → kể các luật có dòng, mã thoát 1.
background lệnh shell chạy nền của N phiên Claude Code gần nhất kết thúc ra sao. Cột `lệnh`: `completed`, `failed` có kết
          quả · `killed` bị người dùng hay app dừng · `stopped` phiên đóng khi lệnh chưa xong · `agent dừng` agent tự
          dừng (TaskStop) · `chưa báo`. `killed`, `stopped`, `chưa báo` là chưa có kết quả, liệt kê ở cuối để chạy lại.
          Cột `báo lúc agent đã kết lượt`: lời báo mở một lượt mới thay vì đến giữa lượt — lệnh mà agent kết lượt để
          chờ. Lệnh thường quá trần thời gian bị đẩy nền đếm riêng ở dòng đầu. Dòng `tác vụ nền khác`: subagent, và
          `?` cho tác vụ có lời báo mà transcript không còn lời gọi sinh ra nó (theo dõi dài báo nhiều lần).
shell-time agent chờ lệnh shell bao lâu ở N phiên gần nhất (`--harness claude|agy|all`, mặc định `all`), theo loại lệnh:
          số lệnh, phút, % tổng số phút, và phần chạy nền. Giây của một lệnh tính từ dòng gọi tới dòng kết quả (trên
          Antigravity ưu tiên `Created At` / `Completed At` ở bước `GENERIC` kế tiếp, rơi về timestamp bước); lệnh chạy nền
          thì tới lời báo hoàn tất. Mỗi lời gọi tính một lần theo id; lệnh chưa có kết quả hay chưa có lời báo đếm ở
          `không đo được`. Mỗi lệnh vào loại đầu tiên khớp: `vòng chờ` · `lệnh kiểm` (`agent_hooks.CHECK_TOOL_RE`, gồm cả
          `mutate.py`; thay bằng `--check`) · `git` · `còn lại`. `--long N` in N lệnh dài nhất mỗi loại. Mẫu hỏng → mã 2.
hook-time mỗi hook trong settings của dự án chạy `--runs` lần trên payload giả như Claude Code chạy (lệnh shell, JSON ở
          stdin): trung vị, max ms, mã thoát; rồi giá một lần gọi mỗi mẫu = chậm nhất Pre + chậm nhất Post, vì hook khớp
          của một event chạy cùng lúc. Gộp hai hook cùng event không bớt giây nào; bỏ hay hẹp matcher thì bớt. Cột `mã`:
          mã 2 là hook chặn (`chặn`); mã ngoài 0 và 2, hay stderr có `Traceback`, là hook `HỎNG`: nó dừng sớm nên số ms
          nhỏ hơn một lần chạy trọn, dòng lỗi in ngay dưới, và giá một lần gọi không tính nó (nêu số hook chưa tính).
          Bash đo hai mẫu: `Bash` là `ls`, lệnh chắc chắn chỉ đọc, và `Bash ghi` là `python x.py`, lệnh có thể ghi file
          — hook sau lệnh bỏ phần quét ở lệnh chỉ đọc, nên `Bash ghi` mới là giá của lệnh có thể ghi. Mỗi lượt mang
          một id lời gọi giả `hook-time-…` và Pre đo trước Post: hook ghép cặp trước–sau lệnh theo id chạy đúng nhánh
          của một lời gọi thật; mốc nó để lại theo id đó ở `Library/HorcruxVerify/shell-start/` được xoá khi đo xong.
          Hook chạy thật: dòng nó ghi vào hook-log trong lúc đo mang phiên `hook-time`.
hook-ask  hỏi các hook `PreToolUse` thật của dự án sẽ chặn hay cho qua một lời gọi công cụ, không chạy lời gọi đó: thử một
          luật vừa sửa, hay một lệnh commit trước khi gõ. Mỗi dòng file là một lời gọi `{"tool_name": "Bash",
          "tool_input": {"command": "…"}}`, thêm `"cwd"` khi lệnh dùng đường dẫn tương đối từ chỗ khác gốc dự án. In mỗi
          hook khớp tên tool: CHẶN, HỎI hay cho qua · giây đã chạy / `timeout` trong settings · lời của hook. Mỗi lời gọi
          mang một phiên giả riêng nên luật chỉ nhắc lần đầu vẫn trả lời; `hooks` không đếm các phiên này. Chỉ đọc hook
          khuôn Claude Code. Dòng sai khuôn → mã 2.
digest    một phiên (mặc định phiên ghi gần nhất, kể cả phần trước compact) cho bước quét cuối chat (`workflow` › Bàn
          giao): lời developer, kể cả lời gõ giữa lượt và lựa chọn bấm trong hộp hỏi (dòng `[hỏi]`) · tin của phiên khác,
          subagent ở mục riêng, không phải lời developer · lỗi công cụ, kể cả lượt bị hook hay harness chặn,
          gộp theo dấu hiệu, lặp trước (ứng viên memory) · script viết ngoài dự án, heredoc trong lệnh shell từ 8 dòng, `eval_file` (ứng viên
          công cụ). Bản tóm cắt theo `--width`; `--show` in những mục `#` cần đọc kỹ, thay vì viết script tạm lục
          transcript: mỗi mục tới 4000 ký tự, dài hơn thì dòng cuối nói còn bao nhiêu và `--full` in hết. Phiên mở từ
          phiên này (side session) có transcript riêng: gọi lại với `--session` của nó.
grep      lời gọi công cụ và lời nói nào có chữ khớp mẫu (regex Python), trong N phiên gần nhất hay một phiên (`--harness
          claude|agy|all`, mặc định `all`). Hai câu nó trả lời: phiên cũ đã ghi, sửa thứ này bằng lệnh nào (dựng lại một bản
          cũ, tìm lại một spec) · phiên khác có tự viết cùng một thứ không (ứng viên công cụ). Mỗi dòng: phiên, `#`, giờ, tên
          công cụ hay vai, đoạn quanh chỗ khớp đầu; `#` là số của `digest --session <phiên> --show <#>`. Soát mọi ô của lời
          gọi (kể cả `tool_calls[].args` đã giải mã của Antigravity và đường dẫn file) cùng lời user/assistant; không soát
          kết quả công cụ hay lời harness chèn. Không mục nào khớp → mã 1; mẫu hỏng → mã 2.
rule      một luật hook đọc lệnh shell sẽ trúng những lệnh thật nào: gọi `<hàm>(lệnh)` của script trên mọi lệnh Bash,
          PowerShell khác nhau trong N phiên Claude Code gần nhất và subagent của chúng, không chạy lệnh nào. Dòng cuối: số
          lệnh, số trúng, tỉ lệ; mỗi lệnh trúng một dòng, kèm giá trị hàm trả khi nó không phải `True`. `hooks --replay`
          chỉ thấy lệnh luật đã chặn; lệnh này thấy cả ca luật mới sẽ chặn nhầm, và phần lệnh một luật bỏ qua phủ tới
          đâu. `--match` chỉ in lệnh trúng có chữ khớp mẫu: đáp án độc lập với luật (luật nói "chỉ đọc" mà lệnh có `rm`).
          Script hay hàm không có, mẫu hỏng → mã 2; hàm ném lỗi ở lệnh nào thì in lệnh ấy, mã 1.
commit    phiên nào trên máy này đã làm ra một commit của `--repo` (mặc định dự án này), để hỏi hay `digest` đúng phiên. Tính
          mỗi file của commit mà công cụ ghi của phiên (kể cả subagent) đã ghi sau lần commit trước của chính file đó và
          trước giờ commit; phiên chạy chính lệnh commit đó thì đứng đầu: giờ commit nằm giữa lúc gọi và lúc có kết quả
          của một lệnh có chữ `commit` (git hay công cụ commit), kết quả in hash hoặc lệnh mang tiêu đề của commit; hay có dòng `[nhánh hash]`. File
          do lệnh shell, Editor hay người ghi thì không thấy: dòng cuối đếm chúng. Không phiên nào khớp → mã 1; dòng
          đầu nói hỏi ở đâu: mục reflog sớm nhất là lệnh commit → làm trên máy này, người commit tay hay phiên đã xoá · là
          `pull`, `fetch`, `clone`, hay reflog không có → tới từ máy khác (reflog cũ quá hạn thì cũng mất mục).
timeline  một phiên Claude Code hay Antigravity mất thời gian vào đâu, để trả lời "sao lâu vậy" bằng số trước khi nêu
          nguyên nhân. Mỗi lời developer mở một chặng, dài tới lời kế: phút = model (nghĩ, viết, nén ngữ cảnh) + lệnh
          (công cụ chạy, lệnh song song tính một lần) + chờ nền (agent đã kết lượt, lệnh nền/subagent chưa xong) + chờ
          developer. Lời gõ giữa lượt hiện thành dòng `+`, không mở chặng. `--rows 7-10` cộng riêng các chặng của một
          task; dưới cùng là `--top` lệnh lâu nhất của các chặng đó. Lệnh nền không có lời báo kết thúc (server chạy mãi)
          không tính là đang chờ; thời gian một lệnh gồm cả lúc nó đứng chờ developer bấm cho phép, transcript không tách được.

Token = byte ÷ tỉ lệ byte/token đo trên chính transcript: lượt chỉ đọc một file .md ≥ 8 KB, lấy phần context tăng ở lượt
sau so với byte kết quả. Dưới 3 mẫu thì dùng 2.3 (tài liệu tiếng Việt của Horcrux, 2026-11). Ước lượng, lệch cỡ ±10%.
Transcript: `~/.claude/projects/<đường dẫn dự án, ký tự ngoài chữ-số thành '-'>/<phiên>.jsonl`, subagent ở
`<phiên>/subagents/`. Gốc dự án: `CLAUDE_PROJECT_DIR`, không có thì tính từ chỗ đặt Agent/.

Đối chứng (`docs/Editor/MutateCheck.md` › Bộ ca của `Agent/`): `context_audit_cases.json` bỏ từng bước của `background`,
`shell-time`, phép tách và `--since` của `hooks`, `hooks --replay`, `hooks --rows`, `hook-time`, `hook-ask`, `digest`, `grep`, `rule`, `split`, `commit`, `timeline`, và của phép đo đọc nền, đọc qua lệnh shell.
"""
import argparse
import collections
import datetime
import importlib.util
import json
import os
import pathlib
import posixpath
import re
import statistics
import subprocess
import sys
import time

TOOLS = pathlib.Path(__file__).resolve().parent
AGENT = TOOLS.parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("check_agent", TOOLS / "check_agent.py")
check_agent = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_agent)

DEFAULT_RATIO = 2.3
# Neo vào tên thư mục Horcrux: `Agent/` của phần mở rộng dự án có cùng bố cục, không được tính nhầm thành file ở đây.
AGENT_FILE = re.compile(re.escape(AGENT.parent.name)
                        + r"/Agent/((?:horcrux|SETUP)\.md|(?:Rules|Skills)/[\w-]+/[\w-]+\.md|Memory/[\w-]+\.md)$")
PROJECT_MEMORY = re.compile(r"/docs/agent-memory/([\w-]+)\.md$")
SHELL_READ = re.compile(r"^\s*(cat|head|tail|sed|less|more|type|Get-Content|gc)\b")
SHELL_PARTIAL = {"head", "tail", "sed"}  # đọc một đoạn, không tính là đọc trọn
SHELL_PATH = re.compile(r"((?:Agent/)(?:horcrux\.md|(?:Rules|Skills)/[\w-]+/[\w-]+\.md|Memory/[\w-]+\.md)"
                        r"|docs/agent-memory/[\w-]+\.md)")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "edit_file", "write_file"}
AGY_META_RE = re.compile(
    r"<(?:ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|SYSTEM_MESSAGE)>.*?</(?:ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|SYSTEM_MESSAGE)>",
    re.S,
)
AGY_TS_HEADER = re.compile(r"^(?:Created At:[^\n]*\n)?(?:Completed At:[^\n]*\n)?")
AGY_EXIT_RE = re.compile(r"(?:^|\n)Command exited with code (\d+)\b")
AGY_CMD_OUT_RE = re.compile(r"Command output:\s*\n(.*)", re.S)
AGY_SUBAGENT_RE = re.compile(r'"conversationId"\s*:\s*"([A-Za-z0-9_-]+)"')
PS_HERE = re.compile(r"@(['\"])\r?\n(?P<body>.*?)\r?\n\1@", re.S)


def project_dir():
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return pathlib.Path(env) if env else check_agent.PROJECT or AGENT.parent.parent.parent


def size(p):
    return p.stat().st_size if p.exists() else 0


def unit_files(name, project):
    """File một rule hay skill kéo theo khi đọc: file chính, memory chung, memory dự án."""
    return [check_agent.main_file(name), AGENT / "Memory" / f"{name}.md", project / "docs" / "agent-memory" / f"{name}.md"]


def base_files(project):
    files = [AGENT / "horcrux.md"]
    for name in check_agent.ALWAYS:
        files += unit_files(name, project)
    return [f for f in files if f.exists()]


def key_of(path):
    """Khoá chung cho file luật dù đọc từ checkout nào (worktree, máy khác): `Rules/x/RULE.md`, `proj:Memory/x.md`."""
    p = path.replace("\\", "/")
    m = AGENT_FILE.search(p)
    if m:
        return m.group(1)
    m = PROJECT_MEMORY.search(p)
    return f"proj:Memory/{m.group(1)}.md" if m else None


def shell_reads(command, cwd=""):
    """[(khoá, trọn?)] cho mỗi file luật mà lệnh đọc, xét từng câu lệnh: `cd` ở trước (hay `cwd` của phiên) giải đường dẫn
    tương đối, tên file nằm trong câu không phải lệnh đọc (`grep x a.md`) thì không tính."""
    here, out = cwd.replace("\\", "/"), []
    for stmt in re.split(r"[;&|\n]+", command):
        toks = [t.strip("\"'") for t in stmt.split()]
        if len(toks) > 1 and toks[0] in ("cd", "Set-Location", "pushd"):
            to = toks[-1].replace("\\", "/")
            here = to if re.match(r"/|[A-Za-z]:", to) else f"{here}/{to}"
            continue
        m = SHELL_READ.match(stmt)
        for tok in toks[1:] if m else ():
            named = SHELL_PATH.search(tok.replace("\\", "/"))
            if named:
                p = named.group(1)
                k = key_of(f"/{AGENT.parent.name}/{p}" if p.startswith("Agent/") else "/" + p)
            else:
                k = key_of(posixpath.normpath(f"{here}/{tok}"))
            if k and (k.startswith("proj:") or (AGENT / k).exists()):
                out.append((k, m.group(1) not in SHELL_PARTIAL))
    return out


def key_path(key, project):
    return project / "docs" / "agent-memory" / key[12:] if key.startswith("proj:") else AGENT / key


def read_events(what, k, whole, n):
    """Sự kiện đọc của một lời gọi có `n` byte kết quả. Lệnh shell trả chung một output cho mọi câu trong lệnh: phần của
    mỗi file luật chặn trên bằng cỡ file đó."""
    if what != "shell":
        return [("read", k, n, whole)] if k else []
    return [("read", key, min(n, size(key_path(key, project_dir())) or n), all_of_it) for key, all_of_it in k]


def file_key(f, project):
    return key_of(f.resolve().as_posix())


def tok(nbytes, ratio):
    return f"{nbytes / ratio / 1000:.1f}k tok"


def kb(nbytes):
    return f"{nbytes / 1024:.1f} KB"


# ---------- plan: theo bảng chỉ dẫn ----------

NON_CREATE_UNITS = {"lessons", "changelog", "build-size", "compile-check", "merge-audit"}


def _parse_routing_col(col, known):
    """Tách cột bảng chỉ dẫn thành ([tên rule/skill đọc trọn], [(tên, mục) chỉ đọc một mục tra cứu])."""
    sec_ptrs = []
    for m in check_agent.POINTER.finditer(col):
        name, is_ref, sec = m.group(1), bool(m.group(2)), m.group(3).strip("`")
        if name in known and is_ref:
            sec_ptrs.append((name, sec))
    stripped = check_agent.POINTER.sub(lambda m: "" if (m.group(1) in known and m.group(2)) else m.group(0), col)
    units = [n for n in re.findall(r"`([a-z-]+)`", stripped) if n in known]
    return units, sec_ptrs


def _ref_section_bytes(name, sec):
    rf = check_agent.ref_file(name)
    if not rf.exists():
        return 0
    for head, nbytes in check_agent.sections(check_agent.read(rf)):
        if check_agent.section_found(sec, [head]):
            return nbytes
    return size(rf)


def routing_rows():
    text = (AGENT / "horcrux.md").read_text(encoding="utf-8")
    block = text.split("## Bảng chỉ dẫn", 1)[1].split("\n## ", 1)[0]
    known = set(check_agent.RULES) | set(check_agent.SKILLS)
    for line in block.splitlines():
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) != 3 or cols[0] in ("Loại việc", "---") or set(cols[0]) <= set("-"):
            continue
        m_units, m_secs = _parse_routing_col(cols[1], known)
        e_units, e_secs = _parse_routing_col(cols[2], known)
        yield cols[0], m_units, e_units, m_secs, e_secs


def entry_files(project):
    """File cửa vào dự án: ưu tiên AGENTS.md, không đếm đôi CLAUDE.md khi chỉ là cầu `@AGENTS.md`."""
    agents_md = project / "AGENTS.md"
    claude_md = project / "CLAUDE.md"
    if agents_md.exists():
        entries = [("AGENTS.md", size(agents_md))]
        if claude_md.exists():
            try:
                lines = [ln.strip() for ln in claude_md.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
            except OSError:
                lines = []
            is_bridge = bool(lines) and any(ln == "@AGENTS.md" for ln in lines) and all(ln.startswith("@") for ln in lines)
            if not is_bridge:
                entries.append(("CLAUDE.md", size(claude_md)))
        return entries
    return [("CLAUDE.md", size(claude_md))]


def cmd_plan(args):
    project = project_dir()
    harness = getattr(args, "harness", "all")
    ratio = calibrate(transcript_files(args.transcripts, project, 30, harness))[0]
    base = base_files(project)
    entries = entry_files(project)
    nb = sum(size(f) for f in base) + sum(n for _, n in entries)
    print(f"tỉ lệ {ratio:.2f} byte/token")
    entry_str = " · ".join(f"{name} {kb(n)}" for name, n in entries)
    print(f"nền {kb(nb)} ≈ {tok(nb, ratio)}: {entry_str} · " +
          " · ".join(f"{file_key(f, project)} {kb(size(f))}" for f in base))
    print(f"\n{'loại việc':52} {'bắt buộc':>22} {'chạm hết':>22}")
    seen_base = {f.resolve() for f in base}
    rows = list(routing_rows())
    # Việc làm có điều đáng ghi thì cuối việc đọc thêm hàng "Ghi bài học": tính vào cột chạm hết.
    lesson = next((m for t, m, *_ in rows if t.startswith("Ghi bài học")), [])
    wf_only = getattr(check_agent, "WORKFLOW", ["workflow"])
    for task, must, extra, m_secs, e_secs in rows:
        if (must in (wf_only, ["reuse-gate"], check_agent.WORK)) and not m_secs:
            continue
        if not task.startswith("Hỏi, đọc"):
            no_create = (not must and bool(m_secs) and all(n == "workflow" for n, _ in m_secs)) or (
                bool(must) and not m_secs and set(must) <= NON_CREATE_UNITS)
            base_work = wf_only if no_create else check_agent.WORK
            must, extra = base_work + must, extra + lesson

        def load(names, secs):
            unit_set = set(names)
            fs = {f.resolve() for n in unit_set for f in unit_files(n, project) if f.exists()} - seen_base
            sec_bytes = sum(_ref_section_bytes(n, s) for n, s in dict.fromkeys(secs) if n not in unit_set)
            return sum(size(f) for f in fs) + sec_bytes

        m, e = nb + load(must, m_secs), nb + load(must + extra, m_secs + e_secs)
        label = task if len(task) <= 50 else task[:49] + "…"
        print(f"{label:52} {kb(m):>9} ≈{tok(m, ratio):>11} {kb(e):>9} ≈{tok(e, ratio):>11}")
    return 0


# ---------- transcript ----------

def transcript_dir(project):
    return pathlib.Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project.resolve()))


def session_id_of(path):
    """Định danh ngắn cho phiên: Claude lấy tên file, Antigravity lấy thư mục conversationId trong brain/."""
    if path.stem in ("transcript", "transcript_full"):
        if path.parent.name == "logs" and path.parent.parent.name == ".system_generated":
            return path.parent.parent.parent.name
        return path.parent.name
    return path.stem


def detect_format(path):
    """Nhận diện định dạng transcript: 'agy' (Antigravity step JSONL) hoặc 'claude' (Claude Code JSONL)."""
    try:
        with path.open(encoding="utf-8") as f:
            seen = 0
            for line in f:
                if not line.strip():
                    continue
                seen += 1
                try:
                    d = json.loads(line)
                except ValueError:
                    if seen >= 15:
                        break
                    continue
                if isinstance(d, dict):
                    t = d.get("type")
                    if "step_index" in d or t in ("USER_INPUT", "PLANNER_RESPONSE", "GENERIC",
                                                  "SYSTEM_MESSAGE", "ERROR_MESSAGE", "CHECKPOINT"):
                        return "agy"
                    if t in ("user", "assistant", "system", "custom-title", "progress", "summary") or "message" in d:
                        return "claude"
                if seen >= 15:
                    break
    except OSError:
        pass
    return "agy" if getattr(path, "name", "") in ("transcript.jsonl", "transcript_full.jsonl") else "claude"


def _safe_mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def agy_sessions_index(project):
    """Đọc Library/HorcruxVerify/agy-sessions.json → {conversationId: (transcriptPath, rootId)}."""
    idx = project / "Library" / "HorcruxVerify" / "agy-sessions.json"
    try:
        raw = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    out = {}
    for sid, val in raw.items():
        if isinstance(val, str) and val:
            out[sid] = (val, "")
        elif isinstance(val, dict) and val.get("transcript"):
            out[sid] = (str(val["transcript"]), str(val.get("root") or ""))
    return out


def claude_transcript_files(project, last):
    d = transcript_dir(project)
    try:
        files = list(d.glob("*.jsonl"))
    except OSError:
        return []
    files.sort(key=_safe_mtime, reverse=True)
    return files[:last]


def _prefer_compact_transcript(p):
    """Nếu trỏ vào `transcript_full.jsonl` mà bên cạnh có `transcript.jsonl`, ưu tiên bản gọn (`parse_agy` tự bù khi cắt)."""
    if p.name == "transcript_full.jsonl":
        sib = p.with_name("transcript.jsonl")
        try:
            if sib.is_file():
                return sib
        except OSError:
            pass
    return p


def agy_brain_transcript(conversation):
    """Transcript của một phiên hay subagent Antigravity theo id đầy đủ, tra thẳng thư mục brain; không có thì None."""
    for app in ("antigravity", "antigravity-cli"):
        logs = pathlib.Path.home() / ".gemini" / app / "brain" / conversation / ".system_generated" / "logs"
        for name in ("transcript.jsonl", "transcript_full.jsonl"):
            try:
                if (logs / name).is_file():
                    return logs / name
            except OSError:
                continue
    return None


def agy_transcript_files(project, last, extra_paths=None):
    by_sid, found = {}, []

    def add(p, sid_hint=""):
        p = _prefer_compact_transcript(p)
        try:
            if not p.is_file():
                return
            sid = sid_hint or session_id_of(p)
        except OSError:
            return
        prev = by_sid.get(sid)
        if prev is None:
            by_sid[sid] = p
            found.append(p)
        elif prev.name == "transcript_full.jsonl" and p.name == "transcript.jsonl":
            idx = found.index(prev)
            found[idx] = p
            by_sid[sid] = p

    for sid, (tpath, root_id) in agy_sessions_index(project).items():
        if root_id and root_id != sid:
            continue  # subagent được tính riêng qua subagent_reads()
        add(pathlib.Path(tpath), sid)

    for ep in extra_paths or ():
        add(pathlib.Path(ep))

    cid = os.environ.get("ANTIGRAVITY_CONVERSATION_ID")
    cand = agy_brain_transcript(cid) if cid else None
    if cand:
        add(cand, cid)

    found.sort(key=_safe_mtime, reverse=True)
    return found[:last]


def transcript_files(override, project, last, harness="all"):
    if override:
        d = pathlib.Path(override)
        files = []
        for pat in ("*.jsonl", "*/.system_generated/logs/transcript*.jsonl"):
            try:
                files.extend(d.glob(pat))
            except OSError:
                continue
        files = [f for f in files if not (f.name == "transcript_full.jsonl" and f.with_name("transcript.jsonl").is_file())]
        seen, uniq = set(), []
        for f in files:
            try:
                key = str(f.resolve()).lower() if os.name == "nt" else str(f.resolve())
            except OSError:
                key = str(f)
            if key not in seen:
                seen.add(key)
                uniq.append(f)
        if harness != "all":
            uniq = [f for f in uniq if detect_format(f) == harness]
        uniq.sort(key=_safe_mtime, reverse=True)
        return uniq[:last]
    files = []
    if harness in ("claude", "all"):
        files += claude_transcript_files(project, last)
    if harness in ("agy", "all"):
        files += agy_transcript_files(project, last)
    seen, uniq = set(), []
    for f in files:
        try:
            key = str(f.resolve()).lower() if os.name == "nt" else str(f.resolve())
        except OSError:
            key = str(f)
        if key not in seen:
            seen.add(key)
            uniq.append(f)
    uniq.sort(key=_safe_mtime, reverse=True)
    return uniq[:last]


def _decode_arg(val):
    """Giải mã giá trị arg đã JSON-encode thành chuỗi trong transcript.jsonl của Antigravity."""
    if not isinstance(val, str):
        return val
    s = val.strip()
    if (len(s) >= 2 and s[0] == '"' and s[-1] == '"') or s[:1] in ("{", "[") or s in ("true", "false", "null") or re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        try:
            return json.loads(s)
        except ValueError:
            return val
    return val


def _decode_args(raw):
    return {k: _decode_arg(v) for k, v in raw.items()} if isinstance(raw, dict) else {}


def _clean_agy_user(content):
    text = AGY_META_RE.sub("", str(content or ""))
    text = re.sub(r"</?USER_REQUEST>", "", text)
    return " ".join(text.split())


def _full_step_contents(path):
    """Đọc lười sibling `transcript_full.jsonl` khi `transcript.jsonl` cắt `content`."""
    if getattr(path, "name", "") == "transcript_full.jsonl":
        return {}
    full = path.with_name("transcript_full.jsonl")
    out = {}
    try:
        if not full.is_file():
            return {}
        with full.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if "step_index" in d and "content" in d:
                    out[d["step_index"]] = d.get("content") or ""
    except OSError:
        return {}
    return out


def result_text(c):
    cc = c.get("content")
    if isinstance(cc, str):
        return cc
    return "".join(x.get("text", "") for x in cc or [] if isinstance(x, dict))


def total_in(u):
    return u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)


def parse(path):
    """Một transcript → các sự kiện theo thứ tự: ('read', key, bytes, trọn?), ('edit',), ('compact',); kèm tiêu đề,
    ngày, đỉnh context, và mẫu hiệu chỉnh token."""
    events, title, date, peak, first, last = [], "", "", 0, 0, 0
    msgs, pending, results = [], {}, {}
    order = []  # (kiểu, id) theo thứ tự xuất hiện; read chờ tool_result để biết byte
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not any(s in line for s in ('"assistant"', "tool_result", "compact_boundary", "custom-title")):
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            if t == "custom-title":
                title = d.get("customTitle", title)
            elif t == "system" and d.get("subtype") == "compact_boundary":
                order.append(("compact", None))
            elif t == "assistant":
                date = date or d.get("timestamp", "")[:10]
                m = d["message"]
                u = m.get("usage") or {}
                if total_in(u):
                    peak, last = max(peak, total_in(u)), total_in(u)
                    first = first or last
                if msgs and msgs[-1]["id"] == m.get("id"):
                    msgs[-1]["content"] += m.get("content", [])
                else:
                    msgs.append({"id": m.get("id"), "usage": u, "content": list(m.get("content", []))})
                for c in m.get("content", []):
                    if c.get("type") != "tool_use":
                        continue
                    name, ti = c.get("name"), c.get("input") or {}
                    if name == "Read":
                        k = key_of(ti.get("file_path", ""))
                        whole = "offset" not in ti and "limit" not in ti
                        pending[c["id"]] = ("read", k, whole, ti.get("file_path", ""))
                        order.append(("tool", c["id"]))
                    elif name in ("Bash", "PowerShell"):
                        keys = shell_reads(ti.get("command", ""), d.get("cwd") or "")
                        if keys:
                            pending[c["id"]] = ("shell", keys, None, "")
                            order.append(("tool", c["id"]))
                    elif name in EDIT_TOOLS:
                        order.append(("edit", None))
            elif t == "user" and isinstance(d.get("message", {}).get("content"), list):
                for c in d["message"]["content"]:
                    if c.get("type") == "tool_result":
                        results[c.get("tool_use_id")] = len(result_text(c).encode("utf-8"))
    for kind, tid in order:
        if kind != "tool":
            events.append((kind,))
            continue
        what, k, whole, _ = pending[tid]
        events += read_events(what, k, whole, results.get(tid, 0))
    samples = []
    for a, b in zip(msgs, msgs[1:]):
        tus = [c for c in a["content"] if c.get("type") == "tool_use"]
        if len(tus) != 1 or tus[0].get("name") != "Read" or not a["usage"] or not b["usage"]:
            continue
        if not tus[0]["input"].get("file_path", "").endswith(".md"):
            continue
        n = results.get(tus[0]["id"], 0)
        out = a["usage"].get("output_tokens", 0) - a["usage"].get("output_tokens_details", {}).get("thinking_tokens", 0)
        delta = total_in(b["usage"]) - total_in(a["usage"]) - out
        if n >= 8000 and delta > 0:
            samples.append(n / delta)
    return {"title": title, "date": date, "peak": peak, "first": first, "last": last, "events": events, "samples": samples,
            "ctx": [total_in(m["usage"]) for m in msgs if total_in(m["usage"])], "harness": "claude"}


def parse_agy(path):
    """Transcript Antigravity → cùng cấu trúc với `parse(path)`, giải mã args JSON-encoded và bù content từ transcript_full."""
    events, title, date, peak, first, last = [], "", "", 0, 0, 0
    turns, pending_meta, results, order = [], {}, {}, []
    queue = collections.deque()
    full_map = None
    next_id = 0
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            if t == "USER_INPUT":
                date = date or str(d.get("created_at") or "")[:10]
                if not title:
                    title = _clean_agy_user(d.get("content", ""))[:60]
                queue.clear()
            elif t == "CHECKPOINT":
                order.append(("compact", None))
                queue.clear()
            elif t == "PLANNER_RESPONSE":
                date = date or str(d.get("created_at") or "")[:10]
                queue.clear()
                in_tok = int(d.get("input_tokens") or 0) + int(d.get("cache_read_tokens") or 0)
                out_tok = int(d.get("output_tokens") or 0)
                if in_tok:
                    peak, last = max(peak, in_tok), in_tok
                    first = first or last
                turn_calls = []
                for tc in d.get("tool_calls") or []:
                    next_id += 1
                    cid = f"agy-{next_id}"
                    name = tc.get("name", "")
                    cargs = _decode_args(tc.get("args"))
                    queue.append((cid, name, cargs))
                    turn_calls.append((cid, name, cargs))
                    if name == "read_file":
                        fp = str(cargs.get("Path") or cargs.get("file_path") or "")
                        k = key_of(fp)
                        whole = not any(cargs.get(fld) is not None and cargs.get(fld) != ""
                                        for fld in ("StartLine", "EndLine", "ByteOffset"))
                        pending_meta[cid] = ("read", k, whole, fp)
                        order.append(("tool", cid))
                    elif name == "run_command":
                        keys = shell_reads(str(cargs.get("CommandLine") or cargs.get("command") or ""),
                                           str(cargs.get("Cwd") or ""))
                        if keys:
                            pending_meta[cid] = ("shell", keys, None, "")
                            order.append(("tool", cid))
                    elif name in EDIT_TOOLS:
                        order.append(("edit", None))
                turns.append({"ctx": in_tok, "out": out_tok, "calls": turn_calls})
            elif t == "GENERIC" and d.get("source") != "SYSTEM":
                if queue:
                    cid, _, _ = queue.popleft()
                    content = d.get("content") or ""
                    if "content" in (d.get("truncated_fields") or []):
                        if full_map is None:
                            full_map = _full_step_contents(path)
                        content = full_map.get(d.get("step_index"), content)
                    results[cid] = len(str(content).encode("utf-8"))
    for kind, tid in order:
        if kind != "tool":
            events.append((kind,))
            continue
        what, k, whole, _ = pending_meta[tid]
        events += read_events(what, k, whole, results.get(tid, 0))
    samples = []
    for a, b in zip(turns, turns[1:]):
        if len(a["calls"]) != 1 or a["calls"][0][1] != "read_file" or not a["ctx"] or not b["ctx"]:
            continue
        cid, _, cargs = a["calls"][0]
        fp = str(cargs.get("Path") or cargs.get("file_path") or "")
        if not fp.endswith(".md"):
            continue
        n = results.get(cid, 0)
        delta = b["ctx"] - a["ctx"] - a["out"]
        if n >= 8000 and delta > 0:
            samples.append(n / delta)
    return {"title": title, "date": date, "peak": peak, "first": first, "last": last, "events": events, "samples": samples,
            "ctx": [t["ctx"] for t in turns if t["ctx"]], "harness": "agy"}


def parse_any(path):
    return parse_agy(path) if detect_format(path) == "agy" else parse(path)


def calibrate(files):
    samples = []
    for f in files:
        try:
            samples += parse_any(f)["samples"]
        except OSError:
            continue
    return (statistics.median(samples) if len(samples) >= 3 else DEFAULT_RATIO), len(samples)


def subagent_reads(session, project=None):
    total = 0
    if detect_format(session) == "agy":
        if project is None:
            return 0
        sid = session_id_of(session)
        for sub_id, (tpath, root_id) in agy_sessions_index(project).items():
            if root_id == sid and sub_id != sid:
                try:
                    total += sum(e[2] for e in parse_agy(pathlib.Path(tpath))["events"] if e[0] == "read")
                except OSError:
                    continue
        return total
    try:
        subs = list((session.with_suffix("") / "subagents").glob("*.jsonl"))
    except OSError:
        return 0
    for f in subs:
        try:
            total += sum(e[2] for e in parse(f)["events"] if e[0] == "read")
        except OSError:
            continue
    return total


def audit(info, base_keys):
    reads = [e for e in info["events"] if e[0] == "read"]
    first_edit = next((i for i, e in enumerate(info["events"]) if e[0] == "edit"), len(info["events"]))
    before = {e[1] for e in info["events"][:first_edit] if e[0] == "read" and e[3]}
    compacts = [i for i, e in enumerate(info["events"]) if e[0] == "compact"]
    # Đọc lại sau khi đã sửa file là đọc muộn: chỉ tính lần đọc đứng trước lần sửa đầu của chặng tới compact kế.
    edited = reread = 0
    for i, j in zip(compacts, compacts[1:] + [len(info["events"])]):
        span = info["events"][i + 1:j]
        edit = next((k for k, e in enumerate(span) if e[0] == "edit"), None)
        if edit is None:
            continue
        edited += 1
        reread += base_keys <= {e[1] for e in span[:edit] if e[0] == "read" and e[3]}
    return {"bytes": sum(e[2] for e in reads), "files": {e[1] for e in reads},
            "missing": sorted(base_keys - before) if first_edit < len(info["events"]) else None,
            "compacts": len(compacts), "edited": edited, "reread": reread}


def cmd_sessions(args):
    project = project_dir()
    harness = getattr(args, "harness", "all")
    files = transcript_files(args.transcripts, project, args.last, harness)
    if not files:
        where = (project / "Library" / "HorcruxVerify" / "agy-sessions.json") if harness == "agy" else transcript_dir(project)
        print("không có transcript ở", where)
        return 1
    ratio, n = calibrate(files)
    base_keys = {file_key(f, project) for f in base_files(project)}
    print(f"tỉ lệ {ratio:.2f} byte/token ({n} mẫu{'' if n >= 3 else ', dùng mặc định'}) · nền: {len(base_keys)} file")
    for f in files:
        try:
            info = parse_any(f)
        except OSError:
            continue
        a = audit(info, base_keys)
        sub = subagent_reads(f, project)
        tag = f"[{info.get('harness', 'claude')}] " if harness == "all" else ""
        title = (tag + (info["title"] or session_id_of(f)[:8]))[:40]
        share = (f" / context sàn {info['first'] / 1000:.0f}k · cuối {info['last'] / 1000:.0f}k · đỉnh {info['peak'] / 1000:.0f}k"
                 if info["peak"] else "")
        if a["missing"] is None:
            base = "không sửa file"
        else:
            base = ("nền đủ" if not a["missing"] else "chưa đọc nền" if len(a["missing"]) == len(base_keys)
                    else "thiếu " + ", ".join(a["missing"]))
            base += " trước lần sửa đầu"
        comp = (f" · compact {a['compacts']}, {a['edited']} lần có sửa file sau đó, đọc lại nền trước khi sửa {a['reread']}"
                if a["compacts"] else "")
        subs = f" · subagent tự đọc {kb(sub)}" if sub else ""
        print(f"{info['date']}  {title:40}  {kb(a['bytes']):>9} ≈{tok(a['bytes'], ratio)}{share} "
              f"({len(a['files'])} file) · {base}{comp}{subs}")
    return 0


def cmd_files(args):
    project = project_dir()
    harness = getattr(args, "harness", "all")
    files = transcript_files(args.transcripts, project, args.last, harness)
    sessions, total = collections.Counter(), collections.Counter()
    for f in files:
        try:
            events = parse_any(f)["events"]
        except OSError:
            continue
        for e in events:
            if e[0] == "read":
                total[e[1]] += e[2]
        sessions.update({e[1] for e in events if e[0] == "read"})
    print(f"{len(files)} phiên gần nhất")
    print(f"{'file':42} {'cỡ hiện tại':>11} {'số phiên':>9} {'tổng đọc':>10}")
    existing = {file_key(p, project) for p in check_agent.all_files() if p.suffix == ".md"}
    existing |= {file_key(p, project) for p in (project / "docs" / "agent-memory").glob("*.md")}
    for key in sorted(existing | set(sessions), key=lambda k: (-sessions[k], k)):
        p = key_path(key, project)
        print(f"{key:42} {kb(size(p)):>11} {sessions[key]:>9} {kb(total[key]):>10}" + ("" if p.exists() else "  (đã xoá)"))
    return 0


SPLIT_AT = (130_000, 150_000, 180_000, 220_000)  # ngưỡng context mở phiên mới
RELOAD = ((25_000, 5), (50_000, 10))  # (token nạp lại: luật, brief, code; số lượt context đó trả thêm khi đọc lại)


def compact_stats(sessions):
    """(context lượt đầu sau mỗi lần compact, số lượt giữa hai lần) của các chuỗi context; compact là cú tụt trên 30%."""
    after, turns = [], []
    for ctx in sessions:
        drops = [i for i in range(1, len(ctx)) if ctx[i] < 0.7 * ctx[i - 1]]
        after += [ctx[i] for i in drops]
        turns += [b - a for a, b in zip([0] + drops, drops)]
    return after, turns


def cmd_split(args):
    project = project_dir()
    harness = getattr(args, "harness", "all")
    sessions = []
    for f in transcript_files(args.transcripts, project, args.last, harness):
        try:
            c = parse_any(f)["ctx"]
        except OSError:
            continue
        if len(c) > 1:
            sessions.append(c)
    if not sessions:
        where = (project / "Library" / "HorcruxVerify" / "agy-sessions.json") if harness == "agy" else transcript_dir(project)
        print("không có transcript ở", where)
        return 1
    real = sum(map(sum, sessions))
    floor = statistics.median(c[0] for c in sessions)
    high = sum(x for c in sessions for x in c if x > 150_000)
    print(f"{len(sessions)} phiên · {sum(map(len, sessions))} lượt · {real / 1e6:.0f}M token context · "
          f"{100 * high / real:.0f}% ở lượt trên 150k · sàn trung vị {floor / 1000:.0f}k")
    after, turns = compact_stats(sessions)
    if after:
        print(f"sau compact: {len(after)} lần · context lượt đầu trung vị {statistics.median(after) / 1000:.0f}k "
              f"({min(after) / 1000:.0f}–{max(after) / 1000:.0f}k) · {statistics.median(turns):.0f} lượt giữa hai lần")
    for at in SPLIT_AT:
        for reload, turns in RELOAD:
            total = splits = 0
            for ctx in sessions:
                c = ctx[0]
                total += c
                for a, b in zip(ctx, ctx[1:]):
                    grow = max(b - a, 0)
                    if c + grow > at:
                        splits += 1
                        c = floor + reload
                        total += turns * c
                    c += grow
                    total += c
            print(f"  tách ở {at // 1000}k, nạp lại {reload // 1000}k qua {turns} lượt: {splits:>3} lần · "
                  f"{total / 1e6:.0f}M → {100 * (total / real - 1):+.0f}%")
    return 0


def cmd_hooks(args, now=None):
    """`now` (giây epoch) là giờ chạy mà cửa sổ `--days` lùi từ đó; ca selftest truyền vào để không dựa giờ thật."""
    log = project_dir() / "Library" / "HorcruxVerify" / "hook-log.jsonl"
    if not log.exists():
        print("chưa có", log)
        return 0
    harness = getattr(args, "harness", "all")
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime((time.time() if now is None else now) - args.days * 86400))
    rows = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if str(e.get("session")).startswith(ASK_SESSION):
            continue
        if e.get("t", "") < since:
            continue
        h = "agy" if e.get("harness") in ("antigravity", "agy") else "claude"
        if harness != "all" and h != harness:
            continue
        rows.append((e, h))
    if getattr(args, "replay", None):
        return replay_hooks([e for e, _h in rows], args.replay, args.days)
    mark = getattr(args, "since", None)
    if mark and not HOOK_SINCE.match(mark):
        print(f"--since {mark}: cần YYYY-MM-DD hoặc YYYY-MM-DDTHH:MM:SS (giờ máy, như cột `t` của log)")
        return 2
    if getattr(args, "rows", None):
        return hook_rows(rows, args.rows, args.days, mark, args.width)
    rows = [(e, h, kind) for (e, h), kind in zip(rows, hook_stretches([e for e, _h in rows]))]
    totals_h = collections.Counter(h for _e, h, _kind in rows)
    h_note = f" (claude:{totals_h['claude']} · agy:{totals_h['agy']})" if totals_h["agy"] else ""
    print(f"{args.days} ngày qua{h_note}")
    if not mark:
        hooks_table(rows)
        return 0
    # Mỗi lần chặn đã được xếp loại trên trọn cửa sổ; bảng chỉ chia theo giờ của chính lần chặn.
    for label, part in split_at(rows, mark):
        compacts = sum(1 for e, _h, _kind in part if e.get("rule") == COMPACT_RULE)
        print(f"\n{label}: {len({e.get('session') for e, _h, _kind in part})} phiên có dòng log · {compacts} lần compact")
        hooks_table(part)
    return 0


COMPACT_RULE = "compact-reread"  # `agent_hooks.py` ghi luật này mỗi lần thấy phiên vừa compact: mốc mở một chặng mới
HOOK_SINCE = re.compile(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2})?$")
HOOK_KINDS = ("đầu phiên", "sau compact", "lặp chặng")


def split_at(rows, mark):
    """Hai khối `--since` của các hàng `(dòng log, …)`: giờ của dòng trước mốc, và từ mốc."""
    return ((f"trước {mark}", [r for r in rows if r[0].get("t", "") < mark]),
            (f"từ {mark}", [r for r in rows if r[0].get("t", "") >= mark]))


def hook_rows(rows, rule, days, mark, width):
    """In từng dòng hook-log của một luật trong các hàng `(dòng log, harness)`, theo thứ tự bên ghi nối vào: giờ, harness
    như dòng ghi (dòng bản cũ không có ô này: để trống), 8 ký tự đầu id phiên, event, `detail` cắt ở `width`. Có `mark`
    thì chia hai khối như bảng. Luật không có dòng nào: kể các luật có dòng (tên luật phải gõ đúng), mã thoát 1."""
    picked = [(e, h) for e, h in rows if e.get("rule") == rule]
    if not picked:
        rules = collections.Counter(e.get("rule", "?") for e, _h in rows)
        print(f"{rule} · {days} ngày qua: không dòng nào. Luật có dòng: "
              + (", ".join(f"{r} {n}" for r, n in rules.most_common()) or "không luật nào"))
        return 1
    print(f"{rule} · {days} ngày qua: {len(picked)} dòng")
    for label, part in (split_at(picked, mark) if mark else (("", picked),)):
        if label:
            print(f"\n{label}: {len(part)} dòng")
        print(f"{'t':19} {'harness':11} {'phiên':8} {'event':18} detail")
        for e, _h in part:
            print(f"{e.get('t', ''):19} {str(e.get('harness') or ''):11} {str(e.get('session') or '')[:8]:8} "
                  f"{e.get('event', ''):18} {str(e.get('detail', ''))[:width]}")
    return 0


def hook_stretches(entries):
    """Loại của từng dòng hook-log, cùng thứ tự với `entries`: lần đầu luật đó chặn trong phiên · lần đầu sau một mốc
    compact của cùng phiên · lặp trong cùng chặng; dòng mốc compact thì `None`. Lời chặn chỉ sống trong context của
    chặng nó rơi vào, nên hai loại đầu là lần agent chưa từng thấy lời đó, loại cuối là lần đã thấy mà vẫn lặp.
    Đi theo thứ tự dòng trong log, là thứ tự bên ghi nối vào: `t` chỉ tới giây, lần chặn ghi trước mốc compact cùng
    giây thuộc chặng cũ."""
    kinds = []
    compacts = collections.Counter()  # phiên -> số mốc compact đã qua
    seen = {}  # (phiên, luật) -> số mốc compact của phiên lúc luật này chặn lần gần nhất
    for e in entries:
        session = e.get("session")
        if e.get("rule") == COMPACT_RULE:
            compacts[session] += 1
            kinds.append(None)
            continue
        key = (session, e.get("rule", "?"))
        at = seen.get(key)
        kinds.append(HOOK_KINDS[0] if at is None else HOOK_KINDS[1] if at < compacts[session] else HOOK_KINDS[2])
        seen[key] = compacts[session]
    return kinds


def hooks_table(rows):
    """Bảng `hooks` của các dòng `(dòng log, harness, loại)`: mỗi luật số lần, số phiên, ba loại của `hook_stretches`."""
    count, sessions, last = collections.Counter(), collections.defaultdict(set), {}
    by_harness, by_kind = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for e, h, kind in rows:
        rule = e.get("rule", "?")
        count[rule] += 1
        by_harness[rule][h] += 1
        by_kind[rule][kind] += 1
        sessions[rule].add(e.get("session"))
        last[rule] = e
    print(f"{'luật':22} {'lần':>5} {'phiên':>6} " + " ".join(f"{k:>11}" for k in HOOK_KINDS) + f"  {'harness':11}  lần cuối")
    for rule, n in count.most_common():
        bh = by_harness[rule]
        hcol = f"c:{bh['claude']} a:{bh['agy']}" if (bh["claude"] and bh["agy"]) else ("agy" if bh["agy"] else "claude")
        split = " ".join(f"{'-' if rule == COMPACT_RULE else by_kind[rule][k]:>11}" for k in HOOK_KINDS)
        print(f"{rule:22} {n:>5} {len(sessions[rule]):>6} {split}  {hcol:11}  {last[rule]['t']} {last[rule].get('detail', '')[:60]}")


def hooks_module():
    """`agent_hooks.py` cạnh file này: luật hook và mẫu nhận công cụ kiểm định nghĩa ở đó, phép đo dùng lại."""
    spec = importlib.util.spec_from_file_location("agent_hooks", TOOLS / "agent_hooks.py")
    hooks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hooks)
    return hooks


def replay_hooks(entries, rule, days):
    """Đưa `detail` của mỗi lần `rule` đã chặn qua bản luật hiện tại (`agent_hooks.REPLAY`): còn chặn hay thôi chặn.
    Đo một lần sửa luật trên chính các lệnh từng bị chặn, trước–sau, thay cho script chạy lại viết tay."""
    hooks = hooks_module()
    if rule not in hooks.REPLAY:
        print(f"--replay {rule}: không chạy lại được. Luật chạy lại được: {', '.join(sorted(hooks.REPLAY))} "
              "(luật khác ghi detail đã cắt hay chỉ một phần lệnh, chạy lại ra số sai)")
        return 2
    kept, freed = collections.Counter(), collections.Counter()
    for e in entries:
        if e.get("rule") == rule:
            (kept if hooks.REPLAY[rule](e.get("detail", "")) else freed)[e.get("detail", "")] += 1
    print(f"{rule} · {days} ngày qua: {sum(kept.values()) + sum(freed.values())} lần chặn · "
          f"bản luật hiện tại còn chặn {sum(kept.values())} · thôi chặn {sum(freed.values())}")
    for label, group in (("còn chặn", kept), ("thôi chặn", freed)):
        if group:
            print(label + ":")
            for detail, n in group.most_common():
                print(f"  {n:>3}× {detail}")
    return 0


def selftest_hook_stretches():
    """Ca của phép tách lần chặn trong `hooks`; trả danh sách ca đỏ cho `cmd_selftest`. Dòng log theo dáng thật của
    `agent_hooks.log_event`: bản cũ không có ô `harness`, mốc compact của Antigravity là dòng `checkpoint`."""
    import contextlib
    import io
    import tempfile
    old, new, agy = ("9d80e8ed-60c9-4756-9980-b4b9d6d4345b", "50fee209-ac9a-4155-acb8-023a705debee",
                     "7ba23666-7ce3-455a-aea4-54576851eb8b")
    row = lambda t, session, event, rule, detail, harness=None: {
        "t": t, **({"harness": harness} if harness else {}), "session": session, "event": event, "rule": rule, "detail": detail}
    first, compact, repeat = HOOK_KINDS
    # Giờ chạy truyền vào `cmd_hooks`: trưa ngày cuối của ca, cửa sổ 30 ngày phủ trọn ca. Mốc `--since` là đầu ngày đó.
    far, eve, day = "2026-11-07", "2026-11-25", "2026-11-26"
    now = time.mktime(time.strptime(f"{day}T12:00:00", "%Y-%m-%dT%H:%M:%S"))
    cases = [
        # phiên bản cũ: lần đầu · lặp · mốc compact · luật khác chặn lần đầu dù phiên đã compact · sau compact · lặp
        (row(f"{far}T23:08:16", old, "PreToolUse", "bash-backslash", "<<'EOF'"), first),
        (row(f"{far}T23:09:40", old, "PreToolUse", "bash-backslash", "<<'EOF'"), repeat),
        (row(f"{far}T23:20:00", old, "SessionStart", "compact-reread", ""), None),
        (row(f"{far}T23:21:05", old, "PreToolUse", "check-pipe", "python check_agent.py all | tail -1"), first),
        (row(f"{far}T23:22:00", old, "PreToolUse", "bash-backslash", "<<'E'"), compact),
        (row(f"{far}T23:23:00", old, "PreToolUse", "bash-backslash", "<<'E'"), repeat),
        # phiên khác: mốc compact của phiên kia không tính · lần chặn ghi trước mốc compact cùng giây · lần chặn đúng
        # giây mốc --since, rồi một lần nữa không có compact ở giữa
        (row(f"{eve}T22:40:00", new, "PreToolUse", "bash-backslash", "<<'E'", "claude"), first),
        (row(f"{eve}T22:46:37", new, "PreToolUse", "bash-backslash", "<<'E'", "claude"), repeat),
        (row(f"{eve}T22:46:37", new, "SessionStart", "compact-reread", "lần 4", "claude"), None),
        (row(f"{day}T00:00:00", new, "PreToolUse", "bash-backslash", "<<'E'", "claude"), compact),
        (row(f"{day}T00:10:00", new, "PreToolUse", "bash-backslash", "<<'E'", "claude"), repeat),
        # Antigravity: mốc compact không phải event SessionStart
        (row(f"{day}T09:00:00", agy, "PreToolUse", "check-pipe", "python check_agent.py all | Select-String x", "antigravity"), first),
        (row(f"{day}T09:05:00", agy, "PostInvocation", "compact-reread", "checkpoint 0->1", "antigravity"), None),
        (row(f"{day}T09:06:00", agy, "PreToolUse", "check-pipe", "python check_agent.py all | Select-String x", "antigravity"), compact),
    ]
    head = "luật lần phiên đầu phiên sau compact lặp chặng harness lần cuối"
    whole = ["30 ngày qua (claude:11 · agy:3)", head,
             f"bash-backslash 8 2 2 2 4 claude {day}T00:10:00 <<'E'",
             f"compact-reread 3 3 - - - c:2 a:1 {day}T09:05:00 checkpoint 0->1",
             f"check-pipe 3 2 2 1 0 c:1 a:2 {day}T09:06:00 python check_agent.py all | Select-String x"]
    halves = lambda mark: [
        "30 ngày qua (claude:11 · agy:3)", "", f"trước {mark}: 2 phiên có dòng log · 2 lần compact", head,
        f"bash-backslash 6 2 2 1 3 claude {eve}T22:46:37 <<'E'",
        f"compact-reread 2 2 - - - claude {eve}T22:46:37 lần 4",
        f"check-pipe 1 1 1 0 0 claude {far}T23:21:05 python check_agent.py all | tail -1",
        "", f"từ {mark}: 2 phiên có dòng log · 1 lần compact", head,
        f"bash-backslash 2 1 0 1 1 claude {day}T00:10:00 <<'E'",
        f"check-pipe 2 1 1 1 0 agy {day}T09:06:00 python check_agent.py all | Select-String x",
        f"compact-reread 1 1 - - - agy {day}T09:05:00 checkpoint 0->1"]
    got_kinds = hook_stretches([e for e, _want in cases])
    runs = {}
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    with tempfile.TemporaryDirectory() as d:
        log = pathlib.Path(d) / "proj" / "Library" / "HorcruxVerify" / "hook-log.jsonl"
        log.parent.mkdir(parents=True)
        log.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e, _want in cases), encoding="utf-8")
        os.environ["CLAUDE_PROJECT_DIR"] = str(log.parents[2])
        try:
            for mark in (None, f"{day}T00:00:00", day, "26/12/2026"):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = cmd_hooks(argparse.Namespace(days=30, harness="all", since=mark), now=now)
                runs[mark] = (rc, [" ".join(line.split()) for line in buf.getvalue().splitlines()])
        finally:
            if old_env is None:
                os.environ.pop("CLAUDE_PROJECT_DIR", None)
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = old_env
    fails = []
    for ok, name in (
            (got_kinds == [want for _e, want in cases],
             f"hooks: loại của từng lần chặn theo phiên, luật và mốc compact ({got_kinds})"),
            (runs[None] == (0, whole), f"hooks: bảng có ba cột tách, dòng mốc compact để trống ({runs[None]})"),
            (runs[f"{day}T00:00:00"] == (0, halves(f"{day}T00:00:00")),
             f"hooks --since: hai bảng chia theo giờ lần chặn, loại xếp trên trọn cửa sổ ({runs[f'{day}T00:00:00']})"),
            (runs[day] == (0, halves(day)), f"hooks --since nhận mốc chỉ có ngày ({runs[day]})"),
            (runs["26/12/2026"] == (2, ["--since 26/12/2026: cần YYYY-MM-DD hoặc YYYY-MM-DDTHH:MM:SS (giờ máy, như cột `t` của log)"]),
             f"hooks --since sai khuôn phải báo, mã 2 ({runs['26/12/2026']})")):
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)
    return fails


def selftest_hook_rows():
    """Ca của `hooks --rows`; trả danh sách ca đỏ cho `cmd_selftest`. Dòng log theo dáng thật của
    `agent_hooks.log_event`: bản cũ không có ô `harness`; phiên của `hook-ask` thì `hooks` bỏ."""
    import contextlib
    import io
    import tempfile
    old, new, agy = ("9d80e8ed-60c9-4756-9980-b4b9d6d4345b", "50fee209-ac9a-4155-acb8-023a705debee",
                     "7ba23666-7ce3-455a-aea4-54576851eb8b")
    far, eve, day = "2026-11-07", "2026-11-25", "2026-11-26"
    now = time.mktime(time.strptime(f"{day}T12:00:00", "%Y-%m-%dT%H:%M:%S"))
    long = "D:\\du-an\\Assets\\thu-muc\\" + "rat-dai-" * 4 + "a.png.meta"
    log_rows = [
        {"t": f"{far}T08:28:54", "session": old, "event": "PostToolUse", "rule": "eol-churn", "detail": "D:\\du-an\\a.py D:\\du-an\\b.py"},
        {"t": f"{eve}T09:41:43", "harness": "claude", "session": new, "event": "PostToolUse", "rule": "eol-churn", "detail": long},
        {"t": f"{eve}T09:41:50", "harness": "claude", "session": new, "event": "PreToolUse", "rule": "check-pipe",
         "detail": "python check_agent.py all | tail -1"},
        {"t": f"{day}T00:00:00", "harness": "antigravity", "session": agy, "event": "PostInvocation", "rule": "eol-churn",
         "detail": "D:\\du-an\\c.meta"},
        {"t": f"{day}T09:52:05", "harness": "claude", "session": f"{ASK_SESSION}4321-1", "event": "PostToolUse", "rule": "eol-churn",
         "detail": "D:\\du-an\\d.meta"}]
    head = "t harness phiên event detail"
    first = f"{far}T08:28:54 9d80e8ed PostToolUse D:\\du-an\\a.py D:\\du-an\\b.py"
    second = f"{eve}T09:41:43 claude 50fee209 PostToolUse {long}"
    third = f"{day}T00:00:00 antigravity 7ba23666 PostInvocation D:\\du-an\\c.meta"
    mark = f"{day}T00:00:00"
    asked = {
        "mọi dòng của luật": (dict(rows="eol-churn"), (0, ["eol-churn · 30 ngày qua: 3 dòng", head, first, second, third])),
        "detail cắt ở --width": (dict(rows="eol-churn", width=12), (0, [
            "eol-churn · 30 ngày qua: 3 dòng", head, f"{far}T08:28:54 9d80e8ed PostToolUse D:\\du-an\\a.p",
            f"{eve}T09:41:43 claude 50fee209 PostToolUse D:\\du-an\\Ass", f"{day}T00:00:00 antigravity 7ba23666 PostInvocation D:\\du-an\\c.m"])),
        "theo --days và --harness": (dict(rows="eol-churn", days=10, harness="claude"), (0, ["eol-churn · 10 ngày qua: 1 dòng", head, second])),
        "--since chia hai khối, dòng đúng giây mốc ở khối sau": (dict(rows="eol-churn", since=mark), (0, [
            "eol-churn · 30 ngày qua: 3 dòng", "", f"trước {mark}: 2 dòng", head, first, second, "", f"từ {mark}: 1 dòng", head, third])),
        "luật không có dòng nào: kể luật có dòng, mã 1": (dict(rows="eol-chum"), (1, [
            "eol-chum · 30 ngày qua: không dòng nào. Luật có dòng: eol-churn 3, check-pipe 1"]))}
    got = {}
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    with tempfile.TemporaryDirectory() as d:
        log = pathlib.Path(d) / "proj" / "Library" / "HorcruxVerify" / "hook-log.jsonl"
        log.parent.mkdir(parents=True)
        log.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in log_rows), encoding="utf-8")
        os.environ["CLAUDE_PROJECT_DIR"] = str(log.parents[2])
        try:
            for name, (flags, _want) in asked.items():
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = cmd_hooks(argparse.Namespace(**{"days": 30, "harness": "all", "since": None, "width": 160, **flags}), now=now)
                got[name] = (rc, [" ".join(line.split()) for line in buf.getvalue().splitlines()])
        finally:
            if old_env is None:
                os.environ.pop("CLAUDE_PROJECT_DIR", None)
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = old_env
    fails = []
    for name, (_flags, want) in asked.items():
        ok, name = got[name] == want, f"hooks --rows: {name} ({got[name]})"
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)
    return fails


# ---------- background: lệnh nền kết thúc ra sao ----------

TASK_NOTE = re.compile(r"<task-notification>(.*?)</task-notification>", re.S)
SHELL_TOOLS = {"Bash", "PowerShell"}
STOP_TOOLS = {"TaskStop"}
BG_STATES = ("completed", "failed", "killed", "stopped", "agent dừng", "chưa báo")
BG_NO_RESULT = ("killed", "stopped", "chưa báo")


def task_notes(text):
    """Thân từng lời báo `<task-notification>` của một lời mở bằng lời báo. Lời báo nằm giữa một lời khác hay trong kết
    quả công cụ là chữ được trích lại, không tính."""
    if isinstance(text, str) and text.lstrip().startswith("<task-notification>"):
        return TASK_NOTE.findall(text)
    return []


def note_field(body, tag):
    """Chữ trong thẻ `<tag>` của thân một lời báo; không có thẻ thì chuỗi rỗng."""
    return (re.search(rf"<{tag}>(.*?)</{tag}>", body, re.S) or [None, ""])[1].strip()


def background_tasks(files):
    """{task-id: tác vụ nền} của các transcript Claude Code. Một tác vụ vào bảng khi kết quả lời gọi công cụ mang
    `toolUseResult.backgroundTaskId` (tự đặt nền, hoặc lệnh thường quá giờ bị đẩy nền) hay khi có lời báo cho nó
    (`task_notes`). Lời báo nằm ở ba khuôn dòng: lượt `user` mở bằng lời báo (đến lúc agent đã kết lượt),
    `attachment` kiểu `queued_command` (đến giữa lượt), `queue-operation` `enqueue`. Trạng thái là của lời báo cuối."""
    tasks = {}
    for path in sorted(files, key=_safe_mtime):
        uses, stops = {}, set()

        def task(tid, use_id):
            use = uses.get(use_id) or {}
            t = tasks.setdefault(tid, {"session": session_id_of(path), "tool": "?", "command": "", "auto": False,
                                       "status": "", "idle": False, "agent_stop": False})
            if t["tool"] == "?" and use:
                inp = use.get("input") or {}
                t.update(tool=use.get("name", "?"), command=" ".join(str(inp.get("command", "")).split()),
                         auto=not inp.get("run_in_background"))
            return t

        try:
            f = path.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                kind, content = d.get("type"), (d.get("message") or {}).get("content")
                note, idle = None, False
                if kind == "assistant" and isinstance(content, list):
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "tool_use":
                            uses[c.get("id")] = c
                            if c.get("name") in STOP_TOOLS:
                                stops.add((c.get("input") or {}).get("task_id"))
                elif kind == "user" and isinstance(content, list):
                    result = d.get("toolUseResult")
                    tid = result.get("backgroundTaskId") if isinstance(result, dict) else None
                    if tid:
                        task(tid, next((c.get("tool_use_id") for c in content
                                        if isinstance(c, dict) and c.get("type") == "tool_result"), None))
                elif kind == "user":
                    note, idle = content, True
                elif kind == "attachment" and (d.get("attachment") or {}).get("type") == "queued_command":
                    note = d["attachment"].get("prompt")
                elif kind == "queue-operation" and d.get("operation") == "enqueue":
                    note = d.get("content")
                for body in task_notes(note):
                    if note_field(body, "task-id"):
                        t = task(note_field(body, "task-id"), note_field(body, "tool-use-id"))
                        t["status"] = note_field(body, "status")
                        t["idle"] = t["idle"] or idle
        for tid in stops & set(tasks):
            tasks[tid]["agent_stop"] = True
    return tasks


def background_state(t):
    """Trạng thái kết thúc của một tác vụ nền: agent tự dừng thắng lời báo, trừ khi lệnh đã chạy xong trước đó."""
    if t["agent_stop"] and t["status"] not in ("completed", "failed"):
        return "agent dừng"
    return t["status"] or "chưa báo"


def cmd_background(args):
    files = transcript_files(args.transcripts, project_dir(), args.last, "claude")
    tasks = background_tasks(files)
    shell = {tid: t for tid, t in tasks.items() if t["tool"] in SHELL_TOOLS}
    count, idle = collections.Counter(), collections.Counter()
    for t in shell.values():
        count[background_state(t)] += 1
        idle[background_state(t)] += t["idle"]
    auto = sum(t["auto"] for t in shell.values())
    print(f"{len(files)} phiên Claude Code · {len(shell)} lệnh nền: tự đặt nền {len(shell) - auto} · "
          f"lệnh thường quá giờ bị đẩy nền {auto}")
    print(f"{'kết thúc':12} {'lệnh':>5}  báo lúc agent đã kết lượt")
    for state in [s for s in BG_STATES if count[s]] + sorted(set(count) - set(BG_STATES)):
        print(f"{state:12} {count[state]:>5}  {idle[state]:>5}")
    other = collections.Counter(t["tool"] for tid, t in tasks.items() if tid not in shell)
    if other:
        print("tác vụ nền khác: " + " · ".join(f"{tool} {n}" for tool, n in other.most_common())
              + f" · báo lúc agent đã kết lượt {sum(t['idle'] for tid, t in tasks.items() if tid not in shell)}")
    rows = [(tid, t) for tid, t in shell.items() if background_state(t) in BG_NO_RESULT]
    if rows:
        print("chưa có kết quả (" + ", ".join(BG_NO_RESULT) + "):")
        for tid, t in rows:
            print(f"  {t['session'][:8]} {tid:10} {background_state(t):9} {t['command'][:args.width]}")
    return 0


def selftest_background():
    """Ca của background; trả danh sách ca đỏ cho `cmd_selftest`."""
    import contextlib
    import io
    import tempfile
    note = lambda tid, status, use: (f"<task-notification>\n<task-id>{tid}</task-id>\n<tool-use-id>{use}</tool-use-id>\n"
                                     f"<status>{status}</status>\n<summary>x</summary>\n</task-notification>")
    use = lambda uid, name, **inp: {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": uid, "name": name, "input": inp}]}}
    result = lambda uid, text, **extra: {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": uid, "content": text}]}, **extra}
    launched = lambda uid, tid: result(uid, f"Command running in background with ID: {tid}.",
                                       toolUseResult={"backgroundTaskId": tid})
    queued = lambda text: {"type": "attachment", "attachment": {"type": "queued_command", "prompt": text}}
    enqueue = lambda text: {"type": "queue-operation", "operation": "enqueue", "content": text}
    turn = lambda text: {"type": "user", "message": {"role": "user", "content": text}}
    lines = [
        # bt1: báo giữa lượt · bt2: báo hai khuôn, đếm một · bt3: lệnh thường bị đẩy nền, killed rồi stopped
        use("u1", "Bash", command="build a", run_in_background=True), launched("u1", "bt1"),
        queued(note("bt1", "completed", "u1")),
        use("u2", "Bash", command="build b", run_in_background=True), launched("u2", "bt2"),
        enqueue(note("bt2", "failed", "u2")), turn(note("bt2", "failed", "u2")),
        use("u3", "Bash", command="test c"), launched("u3", "bt3"),
        enqueue(note("bt3", "killed", "u3")), turn(note("bt3", "stopped", "u3")),
        # bt4: agent tự dừng · bt5: không lời báo nào; lời báo trích trong kết quả lệnh và giữa lời developer không tính
        use("u4", "PowerShell", command="serve d", run_in_background=True), launched("u4", "bt4"),
        use("s4", "TaskStop", task_id="bt4"),
        use("u5", "Bash", command="wait e", run_in_background=True), launched("u5", "bt5"),
        use("u6", "Bash", command="cat old.jsonl"), result("u6", note("bt5", "completed", "u5")),
        turn("xem lời báo này: " + note("bt5", "completed", "u5")),
        # bt7: chỉ có dòng enqueue · at8: tác vụ nền không phải lệnh shell · bt9: dừng sau khi đã xong
        use("u7", "Bash", command="serve f", run_in_background=True), launched("u7", "bt7"),
        enqueue(note("bt7", "killed", "u7")),
        use("u8", "Agent", prompt="soát"), turn(note("at8", "completed", "u8")),
        use("u9", "Bash", command="build g", run_in_background=True), launched("u9", "bt9"),
        queued(note("bt9", "completed", "u9")), use("s9", "TaskStop", task_id="bt9"),
    ]
    fails = []
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "bg-sess-1.jsonl"
        path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
        # transcript của harness khác nằm cùng thư mục không được tính là một phiên Claude Code
        (pathlib.Path(d) / "other.jsonl").write_text(json.dumps({"step_index": 0, "type": "USER_INPUT"}) + "\n",
                                                     encoding="utf-8")
        tasks = background_tasks([path])
        shell = {tid: t for tid, t in tasks.items() if t["tool"] in SHELL_TOOLS}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cmd_background(argparse.Namespace(transcripts=d, last=10, width=60))
        out = buf.getvalue()
    states = {tid: background_state(t) for tid, t in shell.items()}
    table = [" ".join(line.split()) for line in out.splitlines()]
    for ok, name in (
            (states == {"bt1": "completed", "bt2": "failed", "bt3": "stopped", "bt4": "agent dừng", "bt5": "chưa báo",
                        "bt7": "killed", "bt9": "completed"}, f"background: trạng thái cuối mỗi lệnh nền ({states})"),
            (sorted(tid for tid, t in shell.items() if t["idle"]) == ["bt2", "bt3"],
             "background: chỉ lời báo mở lượt tính là báo lúc agent đã kết lượt"),
            (sorted(tid for tid, t in shell.items() if t["auto"]) == ["bt3"],
             "background: lệnh thường quá giờ bị đẩy nền tách khỏi lệnh tự đặt nền"),
            ({tid: t["tool"] for tid, t in tasks.items() if tid not in shell} == {"at8": "Agent"},
             "background: tác vụ nền không phải lệnh shell đếm riêng"),
            (all(row in table for row in ("1 phiên Claude Code · 7 lệnh nền: tự đặt nền 6 · lệnh thường quá giờ bị đẩy nền 1",
                                          "completed 2 0", "failed 1 1", "killed 1 0", "stopped 1 1", "agent dừng 1 0",
                                          "chưa báo 1 0", "tác vụ nền khác: Agent 1 · báo lúc agent đã kết lượt 1")),
             f"background: bảng in đủ sáu trạng thái và dòng tác vụ khác ({table})"),
            ([row.split()[1] for row in table if row.startswith("bg-sess-")] == ["bt3", "bt5", "bt7"],
             "background: chỉ liệt kê lệnh chưa có kết quả")):
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)
    return fails


# ---------- shell-time: thời gian chờ lệnh shell theo loại lệnh ----------

SHELL_KINDS = ("vòng chờ", "lệnh kiểm", "git", "còn lại")
# vòng `until`/`while`/`for … seq` có `sleep`, hay lệnh mở bằng `sleep <giây>`: lệnh chỉ đứng chờ thứ khác xong
SHELL_WAIT = re.compile(r"\b(?:until|while)\b[^;]*;\s*do\s+[^;]*\bsleep\b|for \w+ in \$\(seq[^;]*;\s*do[^;]*;?[^;]*sleep"
                        r"|^\s*sleep\s+\d+")


def opens_with_git(command):
    """Chương trình đầu tiên của lệnh là git; câu `cd`, `export` và phép gán biến đứng trước không tính. Lệnh ghép chỉ
    gọi git ở giữa hay ở cuối thì giây của nó thuộc chương trình chạy trước."""
    for statement in re.split(r"&&|[;\n]", command):
        words = statement.split()
        while words and re.match(r"\w+=", words[0]):
            words.pop(0)
        if words and words[0] not in ("cd", "export"):
            return words[0] == "git"
    return False


def shell_kind(command, check):
    """Loại của một lệnh shell; lệnh ghép nhiều việc vào loại đứng trước trong `SHELL_KINDS`."""
    if SHELL_WAIT.search(command):
        return SHELL_KINDS[0]
    if check.search(command):
        return SHELL_KINDS[1]
    return SHELL_KINDS[2] if opens_with_git(command) else SHELL_KINDS[3]


TS_PARSE_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.(\d+))?(?:\s*([+-]\d{2}:?\d{2}|Z|UTC))?"
)
AGY_CREATED_RE = re.compile(r"(?m)^Created At:\s*(.+)$")
AGY_COMPLETED_RE = re.compile(r"(?m)^Completed At:\s*(.+)$")
AGY_BG_START_RE = re.compile(r"Tool is running as a background task with task id:\s*(\S+)")
AGY_BG_DONE_RE = re.compile(r'Task id "([^"]+)" finished with result:')
AGY_BG_DUR_RE = re.compile(r"(?m)^Duration:\s*(\d+(?:\.\d+)?)s\b")


def epoch_opt(stamp):
    if not stamp:
        return None
    m = TS_PARSE_RE.search(str(stamp).strip())
    if not m:
        return None
    day, hms, frac, tz = m.groups()
    usec = f".{(frac + '000000')[:6]}" if frac else ""
    tz_iso = "+00:00" if (not tz or tz in ("Z", "UTC")) else (tz if ":" in tz else f"{tz[:3]}:{tz[3:]}")
    try:
        return datetime.datetime.fromisoformat(f"{day}T{hms}{usec}{tz_iso}").timestamp()
    except ValueError:
        return None


def agy_shell_waits(path):
    """([(giây, lệnh, chạy nền, phiên)], số lệnh không đo được) của một transcript Antigravity."""
    sid = session_id_of(path)
    queue = collections.deque()
    bg_waiting = {}
    rows = []
    unmeasured = 0
    full_map = None
    try:
        f = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return [], 0
    with f:
        for line in f:
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            step_ts = d.get("created_at") or d.get("timestamp")
            if t in ("USER_INPUT", "SYSTEM_MESSAGE") or (t == "GENERIC" and d.get("source") == "SYSTEM"):
                text = str(d.get("content") or "")
                for m in AGY_BG_DONE_RE.finditer(text):
                    tid = m.group(1)
                    if tid in bg_waiting:
                        cmd, call_ts = bg_waiting.pop(tid)
                        t0, t1 = epoch_opt(call_ts), epoch_opt(step_ts)
                        dm = AGY_BG_DUR_RE.search(text[m.start():])
                        if t0 is not None and t1 is not None and t1 >= t0:
                            rows.append((t1 - t0, cmd, True, sid))
                        elif dm:
                            rows.append((float(dm.group(1)), cmd, True, sid))
                        else:
                            unmeasured += 1
                if t == "USER_INPUT":
                    unmeasured += sum(1 for name, _, _ in queue if name == "run_command")
                    queue.clear()
            elif t == "CHECKPOINT":
                unmeasured += sum(1 for name, _, _ in queue if name == "run_command")
                queue.clear()
            elif t == "PLANNER_RESPONSE":
                unmeasured += sum(1 for name, _, _ in queue if name == "run_command")
                queue.clear()
                for tc in d.get("tool_calls") or []:
                    name = tc.get("name", "")
                    cargs = _decode_args(tc.get("args"))
                    cmd = str(cargs.get("CommandLine") or cargs.get("command") or "") if name == "run_command" else ""
                    queue.append((name, cmd, step_ts))
            elif t == "GENERIC" and d.get("source") != "SYSTEM":
                if not queue:
                    continue
                name, cmd, call_ts = queue.popleft()
                if name != "run_command":
                    continue
                content = str(d.get("content") or "")
                if "content" in (d.get("truncated_fields") or []):
                    if full_map is None:
                        full_map = _full_step_contents(path)
                    content = str(full_map.get(d.get("step_index"), content))
                bgm = AGY_BG_START_RE.search(content)
                if bgm:
                    bg_waiting[bgm.group(1)] = (cmd, call_ts)
                    continue
                cm1, cm2 = AGY_CREATED_RE.search(content), AGY_COMPLETED_RE.search(content)
                t0 = epoch_opt(cm1.group(1)) if cm1 else None
                t1 = epoch_opt(cm2.group(1)) if cm2 else None
                if t0 is None or t1 is None:
                    t0, t1 = epoch_opt(call_ts), epoch_opt(d.get("completed_at") or step_ts)
                if t0 is not None and t1 is not None:
                    rows.append((max(0.0, t1 - t0), cmd, False, sid))
                else:
                    unmeasured += 1
    unmeasured += sum(1 for name, _, _ in queue if name == "run_command") + len(bg_waiting)
    return rows, unmeasured


def shell_waits(files):
    """([(giây, lệnh, chạy nền, phiên)], số lệnh không đo được) của các transcript Claude Code và Antigravity."""
    calls, waiting, done, rows = {}, {}, set(), []
    agy_unknown = 0

    def measured(use_id, at, background, path):
        if use_id not in done:
            done.add(use_id)
            rows.append((epoch(at) - epoch(calls[use_id][0]), calls[use_id][1], background, session_id_of(path)))

    for path in files:
        if detect_format(path) == "agy":
            a_rows, a_unk = agy_shell_waits(path)
            rows.extend(a_rows)
            agy_unknown += a_unk
            continue
        for _idx, c, _msg, o in claude_blocks(path):
            kind = c.get("type") if c else None
            if kind == "tool_use" and c.get("name") in SHELL_TOOLS:
                calls.setdefault(c.get("id"), (o.get("timestamp"), str((c.get("input") or {}).get("command", ""))))
            elif kind == "tool_result" and c.get("tool_use_id") in calls:
                result = o.get("toolUseResult")
                task = result.get("backgroundTaskId") if isinstance(result, dict) else None
                if task:
                    waiting[task] = c["tool_use_id"]
                else:
                    measured(c["tool_use_id"], o.get("timestamp"), False, path)
            elif kind == "text":
                for body in task_notes(c.get("text")):
                    if note_field(body, "task-id") in waiting:
                        measured(waiting.pop(note_field(body, "task-id")), o.get("timestamp"), True, path)
    return rows, (len(calls) - len(done)) + agy_unknown


def cmd_shell_time(args):
    try:
        check = re.compile(args.check) if args.check else hooks_module().CHECK_TOOL_RE
    except re.error as ex:
        print(f"mẫu hỏng: {ex}")
        return 2
    harness = getattr(args, "harness", "all")
    sessions = transcript_files(args.transcripts, project_dir(), args.last, harness)
    rows, unknown = shell_waits(sessions)
    total = sum(row[0] for row in rows)
    h_tag = " Claude Code" if harness == "claude" else " Antigravity" if harness == "agy" else ""
    print(f"{len(sessions)} phiên{h_tag} · {len(rows)} lệnh shell có thời gian · {total / 3600:.1f} giờ · "
          f"không đo được {unknown} (chưa có kết quả, lệnh nền chưa có lời báo)")
    print(f"{'loại':10} {'lệnh':>6} {'phút':>8} {'%':>5} {'nền':>5} {'phút nền':>9}")
    by = {kind: [] for kind in SHELL_KINDS}
    for row in rows:
        by[shell_kind(row[1], check)].append(row)
    for kind, part in by.items():
        secs, back = sum(row[0] for row in part), [row[0] for row in part if row[2]]
        print(f"{kind:10} {len(part):>6} {secs / 60:>8.1f} {secs / total if total else 0:>5.0%} {len(back):>5} "
              f"{sum(back) / 60:>9.1f}")
    for kind, part in by.items() if args.long else ():
        print(f"{kind} · dài nhất:")
        for sec, command, background, session in sorted(part, key=lambda row: -row[0])[:args.long]:
            print(f"  {sec:>6.0f} s {'nền' if background else '   '} {session[:8]} {' '.join(command.split())[:args.width]}")
    return 0


def selftest_shell_time():
    """Ca của shell-time; trả danh sách ca đỏ cho `cmd_selftest`."""
    import contextlib
    import io
    import tempfile
    at = lambda clock: f"2026-11-25T03:{clock}.000Z"
    call = lambda clock, uid, name, **inp: {"type": "assistant", "timestamp": at(clock), "message": {
        "role": "assistant", "content": [{"type": "tool_use", "id": uid, "name": name, "input": inp}]}}
    result = lambda clock, uid, outcome: {"type": "user", "timestamp": at(clock), "toolUseResult": outcome, "message": {
        "role": "user", "content": [{"type": "tool_result", "tool_use_id": uid, "content": "x"}]}}
    ran = {"stdout": "x", "stderr": "", "interrupted": False}
    note = lambda tid: f"<task-notification>\n<task-id>{tid}</task-id>\n<status>completed</status>\n</task-notification>"
    queued = lambda clock, text: {"type": "attachment", "timestamp": at(clock),
                                  "attachment": {"type": "queued_command", "prompt": text}}
    turn = lambda clock, text: {"type": "user", "timestamp": at(clock), "message": {"role": "user", "content": text}}
    first = [
        # c1 lệnh kiểm 44 s · c2 vòng chờ dù có chữ selftest, 130 s · c3 git 3 s · c4 lệnh kiểm đứng trước git, kết quả lỗi, 20 s
        call("00:00", "c1", "Bash", command="python tool.py selftest"), result("00:44", "c1", ran),
        call("01:00", "c2", "Bash", command="until [ -f done.txt ]; do sleep 5; done; python tool.py selftest"),
        result("03:10", "c2", ran),
        call("04:00", "c3", "Bash", command="cd repo && git status --short"), result("04:03", "c3", ran),
        call("05:00", "c4", "Bash", command="git diff --stat; python check_agent.py all"),
        result("05:20", "c4", "Error: Exit code 1"),
        # c5 PowerShell 2 s · c6 không phải lệnh shell · c7 chạy nền, 151 s tới lời báo giữa lượt · c8 chạy nền, lệnh kiểm,
        # 300 s tới lời báo mở lượt
        call("06:00", "c5", "PowerShell", command="Get-ChildItem"), result("06:02", "c5", ran),
        call("07:00", "c6", "Read", file_path="a.md"), result("07:30", "c6", {"type": "text"}),
        call("08:00", "c7", "Bash", command="python build.py", run_in_background=True),
        result("08:01", "c7", {**ran, "backgroundTaskId": "bt7"}), queued("10:31", note("bt7")),
        call("11:00", "c8", "Bash", command="bash verify.sh", run_in_background=True),
        result("11:01", "c8", {**ran, "backgroundTaskId": "bt8"}), turn("16:00", note("bt8")),
        # c9 chạy nền chưa có lời báo, lời báo trích giữa lời developer không tính · c10 chưa có kết quả · lời báo của một
        # tác vụ không phải lệnh shell
        call("17:00", "c9", "Bash", command="python serve.py", run_in_background=True),
        result("17:01", "c9", {**ran, "backgroundTaskId": "bt9"}), call("18:00", "c10", "Bash", command="ls"),
        turn("19:00", "xem lời báo này: " + note("bt9")), turn("19:30", note("agent-1")),
        # c11 git ở dòng sau `cd`, 1 s · c12 chữ git trong đối số của lệnh khác, 2 s · c1 được ghi lại lần hai trong cùng file
        call("20:00", "c11", "Bash", command="cd repo\ngit log -1"), result("20:01", "c11", ran),
        call("21:00", "c12", "Bash", command='grep -n "git" notes.txt'), result("21:02", "c12", ran),
        call("00:00", "c1", "Bash", command="python tool.py selftest"), result("00:44", "c1", ran),
    ]
    # phiên rẽ nhánh, ghi sau phiên gốc: chép lại c3, thêm c20 mở bằng sleep, 50 s
    second = [call("04:00", "c3", "Bash", command="cd repo && git status --short"), result("04:03", "c3", ran),
              call("22:00", "c20", "Bash", command="sleep 30; cat out.txt"), result("22:50", "c20", ran)]
    # phiên Antigravity: Created At/Completed At (mutate.py -> lệnh kiểm 30 s), fallback step_ts (git 6 s), nền (90 s), chưa kết quả (1)
    agy_lines = [
        {"step_index": 0, "type": "USER_INPUT", "created_at": at("00:00"), "content": "run"},
        {"step_index": 1, "type": "PLANNER_RESPONSE", "created_at": at("00:01"),
         "tool_calls": [{"name": "run_command", "args": {"CommandLine": "\"python Tools~/mutate.py run\""}},
                        {"name": "run_command", "args": {"CommandLine": "\"git status --short\""}}]},
        {"step_index": 2, "type": "GENERIC", "created_at": at("00:40"),
         "content": f"Created At: {at('00:05')}\nCompleted At: {at('00:35')}\nCommand exited with code 0."},
        {"step_index": 3, "type": "GENERIC", "created_at": at("00:07"), "content": "OK"},
        {"step_index": 4, "type": "PLANNER_RESPONSE", "created_at": at("01:00"),
         "tool_calls": [{"name": "run_command", "args": {"CommandLine": "\"python bg_job.py\""}}]},
        {"step_index": 5, "type": "GENERIC", "created_at": at("01:01"),
         "content": "Tool is running as a background task with task id: agy-t1"},
        {"step_index": 6, "type": "SYSTEM_MESSAGE", "source": "SYSTEM", "created_at": at("02:30"),
         "content": 'Task id "agy-t1" finished with result:\nDuration: 90s\nCommand exited with code 0.'},
        {"step_index": 7, "type": "PLANNER_RESPONSE", "created_at": at("03:00"),
         "tool_calls": [{"name": "run_command", "args": {"CommandLine": "\"ls\""}}]},
    ]
    fails = []
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        agy_p = root / "agy-st01" / ".system_generated" / "logs" / "transcript.jsonl"
        agy_p.parent.mkdir(parents=True)
        for p, lines, age in ((root / "sta-0001-goc.jsonl", first, 0),
                              (root / "stb-0002-nhanh.jsonl", second, 60),
                              (agy_p, agy_lines, 120)):
            p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
            os.utime(p, (1795000000 + age, 1795000000 + age))
        (root / "empty").mkdir()
        rows, unknown = shell_waits([root / "stb-0002-nhanh.jsonl", root / "sta-0001-goc.jsonl"])

        def run(**over):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cmd_shell_time(argparse.Namespace(**{"transcripts": d, "last": 10, "check": None, "long": 0,
                                                            "width": 160, "harness": "claude", **over}))
            return code, [" ".join(line.split()) for line in buf.getvalue().splitlines()]

        plain, by_check, longest, bad = run(), run(check=r"build\.py"), run(long=2, width=12), run(check="(")
        newest, empty = run(last=1), run(transcripts=str(root / "empty"))
        agy_only, both_h = run(harness="agy"), run(harness="all")
    # các dạng của mỗi loại mà hai phiên giả không có: vòng `while`, vòng `for … seq`, vòng không `sleep`, `sleep` giữa
    # lệnh, git sau `export`, sau phép gán biến, sau biến môi trường của chính nó, git đứng sau một chương trình khác
    kinds = [("while ! grep -q xong log.txt; do sleep 2; done", "vòng chờ"),
             ("for i in $(seq 1 30); do [ -f out.txt ] && break; sleep 2; done", "vòng chờ"),
             ('while read -r f; do wc -l "$f"; done < list.txt', "còn lại"),
             ("for i in $(seq 1 3); do echo $i; done", "còn lại"),
             ("python serve.py & sleep 3; curl localhost:8000", "còn lại"),
             ("export GIT_PAGER=cat; git log -1", "git"), ("R=/d/repo; git -C $R status", "git"),
             ("GIT_PAGER=cat LC_ALL=C git log -1", "git"), ("python build.py > out.txt; git status --short", "còn lại"),
             ("cd repo", "còn lại")]
    got = [(command, shell_kind(command, re.compile("verify"))) for command, _kind in kinds]
    head = "{} phiên Claude Code · {} lệnh shell có thời gian · {} giờ · không đo được {} (chưa có kết quả, lệnh nền chưa có lời báo)"
    for ok, name in (
            (sorted((round(sec), background, command[:12]) for sec, command, background, _session in rows)
             == [(1, False, "cd repo\ngit "), (2, False, "Get-ChildIte"), (2, False, 'grep -n "git'),
                 (3, False, "cd repo && g"), (20, False, "git diff --s"), (44, False, "python tool."),
                 (50, False, "sleep 30; ca"), (130, False, "until [ -f d"), (151, True, "python build"),
                 (300, True, "bash verify.")],
             f"shell-time: giây của mỗi lệnh shell, lệnh nền tính tới lời báo, mỗi id một lần ({rows})"),
            (unknown == 2, f"shell-time: lệnh chưa có kết quả và lệnh nền chưa có lời báo là không đo được ({unknown})"),
            (got == kinds, f"shell-time: loại của từng dạng lệnh ({got})"),
            (plain == (0, [head.format(2, 10, "0.2", 2), "loại lệnh phút % nền phút nền", "vòng chờ 2 3.0 26% 0 0.0",
                           "lệnh kiểm 3 6.1 52% 1 5.0", "git 2 0.1 1% 0 0.0", "còn lại 3 2.6 22% 1 2.5"]),
             f"shell-time: bảng bốn loại, vòng chờ rồi lệnh kiểm rồi git ({plain})"),
            (by_check[1][2:] == ["vòng chờ 2 3.0 26% 0 0.0", "lệnh kiểm 1 2.5 21% 1 2.5", "git 3 0.4 3% 0 0.0",
                                 "còn lại 4 5.8 50% 1 5.0"],
             f"shell-time: --check thay mẫu nhận lệnh kiểm ({by_check})"),
            (longest[1][6:] == ["vòng chờ · dài nhất:", "130 s sta-0001 until [ -f d", "50 s stb-0002 sleep 30; ca",
                                "lệnh kiểm · dài nhất:", "300 s nền sta-0001 bash verify.", "44 s sta-0001 python tool.",
                                "git · dài nhất:", "3 s stb-0002 cd repo && g", "1 s sta-0001 cd repo git",
                                "còn lại · dài nhất:", "151 s nền sta-0001 python build", "2 s sta-0001 Get-ChildIte"],
             f"shell-time: --long in N lệnh dài nhất mỗi loại, một lệnh một dòng, cắt theo --width ({longest})"),
            (bad[0] == 2 and len(bad[1]) == 1 and bad[1][0].startswith("mẫu hỏng: "),
             f"shell-time: mẫu --check hỏng thì báo, mã 2 ({bad})"),
            (newest[1][:1] == [head.format(1, 2, "0.0", 0)], f"shell-time: --last lấy phiên ghi gần nhất ({newest})"),
            (empty == (0, [head.format(0, 0, "0.0", 0), "loại lệnh phút % nền phút nền", "vòng chờ 0 0.0 0% 0 0.0",
                           "lệnh kiểm 0 0.0 0% 0 0.0", "git 0 0.0 0% 0 0.0", "còn lại 0 0.0 0% 0 0.0"]),
             f"shell-time: không có lệnh nào thì bảng toàn số 0 ({empty})"),
            (agy_only == (0, ["1 phiên Antigravity · 3 lệnh shell có thời gian · 0.0 giờ · không đo được 1 (chưa có kết quả, lệnh nền chưa có lời báo)",
                              "loại lệnh phút % nền phút nền", "vòng chờ 0 0.0 0% 0 0.0", "lệnh kiểm 1 0.5 24% 0 0.0",
                              "git 1 0.1 5% 0 0.0", "còn lại 1 1.5 71% 1 1.5"]),
             f"shell-time --harness agy: đo Created/Completed, fallback step_ts, task nền, nhận mutate.py ({agy_only})"),
            (both_h[1][0].startswith("3 phiên · 13 lệnh shell có thời gian · ") and "không đo được 3" in both_h[1][0],
             f"shell-time --harness all: gộp cả Claude và Antigravity ({both_h})")):
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)
    return fails


# ---------- hook-time: giá thời gian mỗi hook của dự án ----------

WRITE_SAMPLE = "Bash ghi"  # mẫu thứ hai của Bash: lệnh có thể ghi file, hook làm cả phần nó bỏ qua ở lệnh chắc chắn chỉ đọc
TIME_CALL = "hook-time-"  # đầu id lời gọi giả; mốc hook đặt theo id mang tên này
CALL_EVENTS = ("PreToolUse", "PostToolUse")  # hai event của một lời gọi công cụ, giá một lần gọi cộng từ chúng
# trung vị ms, max ms, các mã thoát đã thấy, dòng lỗi của lần chạy hỏng đầu tiên ("" là mọi lần chạy trọn)
HookTime = collections.namedtuple("HookTime", "median top codes fault")


def hook_sample(root):
    """tool_input giả cho mỗi mẫu lời gọi: hook nhận đúng khuôn của lần gọi thật. Khoá là tên tool, riêng `WRITE_SAMPLE`
    là mẫu thứ hai của Bash."""
    root = pathlib.Path(root)
    return {"Bash": {"command": "ls"}, WRITE_SAMPLE: {"command": "python x.py"},
            "Read": {"file_path": str(root / "CLAUDE.md")},
            "Edit": {"file_path": str(root / "x.txt"), "old_string": "a", "new_string": "b"},
            "Grep": {"pattern": "x"}, "Glob": {"pattern": "*.md"}}


def sample_tool(label):
    """Tên tool của một mẫu trong `hook_sample`."""
    return "Bash" if label == WRITE_SAMPLE else label


def run_hook(command, payload, env, root):
    """(wall ms, mã thoát, stderr) của một lần chạy hook như Claude Code chạy: lệnh shell, payload JSON ở stdin."""
    start = time.perf_counter()
    ran = subprocess.run(command, shell=True, input=payload, capture_output=True, encoding="utf-8", errors="replace", env=env, cwd=root)
    return (time.perf_counter() - start) * 1000, ran.returncode, ran.stderr


def hook_fault(code, stderr):
    """Dòng lỗi của một lần chạy hook hỏng, "" khi hook chạy trọn: mã thoát ngoài 0 (cho qua) và 2 (chặn), hay stderr
    có traceback. Hook hỏng dừng sớm, số ms của nó nhỏ hơn một lần chạy trọn và không phải giá của hook."""
    if code in (0, 2) and "Traceback" not in stderr:
        return ""
    said = [line.strip() for line in stderr.splitlines() if line.strip()]
    return f"mã {code}" + (f" · {said[-1]}" if said else "")


def drop_time_marks(root, call):
    """Xoá mốc mà hook trước lệnh đặt cho các lời gọi giả `call…` và không hook sau lệnh nào nhận (hook sau lệnh hỏng,
    không có, hay bỏ qua lệnh đó). `agent_hooks.shell_mark` đặt mỗi mốc một file tên theo id lời gọi ở thư mục này."""
    marks = pathlib.Path(root) / "Library" / "HorcruxVerify" / "shell-start"
    for mark in (marks.iterdir() if marks.is_dir() else ()):
        if mark.name.startswith(call):
            mark.unlink(missing_ok=True)


def hook_times(settings_path, runs, root, run=run_hook):
    """{(event, matcher, command, mẫu): HookTime} của mỗi hook dự án, mỗi hook chạy `runs` lần với payload của tool đầu
    tiên khớp matcher và CLAUDE_PROJECT_DIR trong môi trường; hook của một lời gọi công cụ chạy đủ các mẫu của tool đó.
    Mỗi lượt của mỗi mẫu mang một id lời gọi giả, chung cho mọi hook, và PreToolUse đo trước: hook trước lệnh để mốc
    theo id thì hook sau lệnh của đúng lượt đó nhận, như một lời gọi thật. `run` đo một lần chạy; selftest đưa bản giả
    để phép kiểm không dựa vào đồng hồ."""
    hooks = json.loads(pathlib.Path(settings_path).read_text(encoding="utf-8")).get("hooks", {})
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    sample = hook_sample(root)
    order, call = list(sample), f"{TIME_CALL}{os.getpid()}-"
    found = {}
    for event, groups in sorted(hooks.items(), key=lambda item: item[0] != "PreToolUse"):
        for group in groups:
            matcher = group.get("matcher", "")
            matched = [label for label in sample if not matcher or re.search(matcher, sample_tool(label))]
            tool = sample_tool(matched[0]) if matched else "Bash"
            labels = [label for label in matched if sample_tool(label) == tool] if event in CALL_EVENTS else matched[:1]
            for label in labels or ["Bash"]:
                payloads = [json.dumps({"session_id": "hook-time", "cwd": str(root), "hook_event_name": event,
                                        "tool_name": tool, "tool_use_id": f"{call}{order.index(label)}-{i}",
                                        "tool_input": sample[label], "tool_response": {"stdout": "", "stderr": ""}})
                            for i in range(runs)]
                for hook in group.get("hooks", []):
                    ran = [run(hook["command"], payload, env, root) for payload in payloads]
                    times = [ms for ms, _code, _stderr in ran]
                    found[event, matcher, hook["command"], label] = HookTime(
                        statistics.median(times), max(times), sorted({code for _ms, code, _stderr in ran}),
                        next(filter(None, (hook_fault(code, stderr) for _ms, code, stderr in ran)), ""))
    drop_time_marks(root, call)
    return found


def call_cost(found, label):
    """(wall ms của một lần gọi mẫu `label`, số hook hỏng chưa tính vào đó). Hook khớp của một event chạy cùng lúc, nên
    là chậm nhất Pre cộng chậm nhất Post. Hook không đo mẫu này thì lấy mẫu đầu nó đã đo."""
    tool, timed = sample_tool(label), {}
    for (event, matcher, command, sample), t in found.items():
        if event in CALL_EVENTS and (not matcher or re.search(matcher, tool)):
            if sample == label or (event, matcher, command) not in timed:
                timed[event, matcher, command] = t
    worst = lambda event: max((t.median for (e, _m, _c), t in timed.items() if e == event and not t.fault), default=0.0)
    return worst("PreToolUse") + worst("PostToolUse"), sum(bool(t.fault) for t in timed.values())


def hook_time_lines(found, sample):
    """Bản in của `hook-time`: mỗi hook và mẫu một dòng, hook hỏng thêm dòng lỗi ngay dưới; rồi giá một lần gọi mỗi mẫu."""
    lines = [f"{'event':18} {'matcher':40} {'trung vị':>9} {'max':>7}  {'mã':8} {'mẫu':9} lệnh"]
    for (event, matcher, command, label), t in found.items():
        code = "/".join(map(str, t.codes)) + (" HỎNG" if t.fault else " chặn" if 2 in t.codes else "")
        lines.append(f"{event:18} {matcher[:40]:40} {t.median:7.0f} ms {t.top:5.0f} ms  {code:8} {label:9} {command[:70]}")
        if t.fault:
            lines.append(f"{'':18} HỎNG: {t.fault[:160]}")
    costs = []
    for label in sample:
        ms, faults = call_cost(found, label)
        costs.append(f"{label} {ms:.0f} ms" + (f" (chưa tính {faults} hook HỎNG)" if faults else ""))
    lines.append("một lần gọi (chậm nhất Pre + chậm nhất Post): " + " · ".join(costs))
    lines.append(f"mẫu Bash: `{sample['Bash']['command']}`, lệnh chỉ đọc · {WRITE_SAMPLE}: "
                 f"`{sample[WRITE_SAMPLE]['command']}`, lệnh có thể ghi file")
    return lines


def cmd_hook_time(args):
    root = project_dir()
    found = hook_times(args.settings or root / ".claude" / "settings.json", args.runs, root)
    print("\n".join(hook_time_lines(found, hook_sample(root))))
    return 0


TIME_STUB = '''import sys
open(sys.argv[1], "a", encoding="utf-8").write(sys.stdin.read() + chr(10))
if sys.argv[2] == "die":
    raise FileNotFoundError("x.txt")
if sys.argv[2] == "block":
    print("stop", file=sys.stderr)
    sys.exit(2)
'''


def selftest_hook_time():
    """Ca của hook-time; trả danh sách ca đỏ cho `cmd_selftest`."""
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as d:
        root, settings = pathlib.Path(d) / "proj", pathlib.Path(d) / "settings.json"
        marks = root / "Library" / "HorcruxVerify" / "shell-start"
        marks.mkdir(parents=True)
        (marks / "toolu_01khac").write_bytes(b"")  # mốc của một lời gọi thật đang chạy: không phải của phép đo
        # 1. Phép tính, trên kết quả cho sẵn: mỗi hook và mẫu ba lần đo, số chọn để trung vị, max và trung bình khác nhau.
        #    Settings xếp PostToolUse trước. `dead` chết lúc nạp, `soft` in traceback mà vẫn thoát 0, `stop` thoát mã lạ,
        #    `block` chặn bằng mã 2, matcher của `other` không khớp mẫu nào.
        trace = 'Traceback (most recent call last):\n  File "hook.py", line 1, in <module>\n'
        ls, write = "ls", "python x.py"
        script = {("pre-a", ls): ([50, 70, 60], 0, ""), ("pre-a", write): ([80, 95, 90], 0, ""),
                  ("pre-b", ls): ([150, 400, 140], 0, ""), ("pre-b", write): ([160, 180, 170], 0, ""),
                  ("dead", ls): ([900, 920, 910], 1, trace + "FileNotFoundError: hook.py\n"),
                  ("dead", write): ([900, 920, 910], 1, trace + "FileNotFoundError: hook.py\n"),
                  ("other", ls): ([7, 9, 8], 0, ""),
                  ("post", ls): ([100, 90, 300], 0, ""), ("post", write): ([500, 480, 520], 0, ""),
                  ("block", ls): ([120, 125, 110], 2, "dừng\n"), ("block", write): ([130, 135, 125], 2, "dừng\n"),
                  ("soft", "Grep"): ([700, 705, 690], 0, trace + "ValueError: x\n"),
                  ("stop", ls): ([10, 30, 20], 3, "hết giờ\n")}
        settings.write_text(json.dumps({"hooks": {
            "PostToolUse": [{"matcher": "Bash", "hooks": [{"command": "post"}, {"command": "block"}]},
                            {"matcher": "Grep", "hooks": [{"command": "soft"}]}],
            "Stop": [{"hooks": [{"command": "stop"}]}],
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"command": "pre-a"}]},
                           {"matcher": "Grep|Bash", "hooks": [{"command": "pre-b"}]},
                           {"matcher": "Bash|Read", "hooks": [{"command": "dead"}]},
                           {"matcher": "mcp__khac", "hooks": [{"command": "other"}]}]}}), encoding="utf-8")
        calls, ids, paired = [], [], []

        def scripted(command, payload, env, root):
            call = json.loads(payload)
            kind = call["tool_input"].get("command", call["tool_name"])
            turn = sum(c[:3] == (command, call["tool_name"], kind) for c in calls)
            calls.append((command, call["tool_name"], kind, env.get("CLAUDE_PROJECT_DIR")))
            ids.append((command, call.get("tool_use_id")))
            # Bản giả của hook ghép cặp theo id: `pre-a` đặt mốc cho mọi lời gọi, `post` chỉ nhận mốc của lệnh có thể ghi
            mark = marks / str(call.get("tool_use_id"))
            if command == "pre-a":
                mark.write_bytes(b"")
            if command == "post" and kind == write:
                paired.append(mark.exists())
                mark.unlink(missing_ok=True)
            ms, code, stderr = script.get((command, kind), ([1], 0, ""))
            return ms[turn % len(ms)], code, stderr

        found = hook_times(settings, 3, root, run=scripted)
        left = sorted(p.name for p in marks.iterdir())
        cost = {label: call_cost(found, label) for label in hook_sample(root)}
        lines = [" ".join(line.split()) for line in hook_time_lines(found, hook_sample(root))]
        pre_ids, post_ids = ([i for c, i in ids if c == command] for command in ("pre-a", "post"))
        dead, both = "mã 1 · FileNotFoundError: hook.py", ("Bash", WRITE_SAMPLE)
        want = [(("PreToolUse", "Bash", "pre-a", "Bash"), (60, 70, [0], "")),
                (("PreToolUse", "Bash", "pre-a", WRITE_SAMPLE), (90, 95, [0], "")),
                (("PreToolUse", "Grep|Bash", "pre-b", "Bash"), (150, 400, [0], "")),
                (("PreToolUse", "Grep|Bash", "pre-b", WRITE_SAMPLE), (170, 180, [0], "")),
                (("PreToolUse", "Bash|Read", "dead", "Bash"), (910, 920, [1], dead)),
                (("PreToolUse", "Bash|Read", "dead", WRITE_SAMPLE), (910, 920, [1], dead)),
                (("PreToolUse", "mcp__khac", "other", "Bash"), (8, 9, [0], "")),
                (("PostToolUse", "Bash", "post", "Bash"), (100, 300, [0], "")),
                (("PostToolUse", "Bash", "block", "Bash"), (120, 125, [2], "")),
                (("PostToolUse", "Bash", "post", WRITE_SAMPLE), (500, 520, [0], "")),
                (("PostToolUse", "Bash", "block", WRITE_SAMPLE), (130, 135, [2], "")),
                (("PostToolUse", "Grep", "soft", "Grep"), (700, 705, [0], "mã 0 · ValueError: x")),
                (("Stop", "", "stop", "Bash"), (20, 30, [3], "mã 3 · hết giờ"))]
        want_calls = [(command, tool, kind, str(root)) for command, tool, kind in (
            ("pre-a", "Bash", ls), ("pre-a", "Bash", write), ("pre-b", "Bash", ls), ("pre-b", "Bash", write),
            ("dead", "Bash", ls), ("dead", "Bash", write), ("other", "Bash", ls),
            ("post", "Bash", ls), ("block", "Bash", ls), ("post", "Bash", write), ("block", "Bash", write),
            ("soft", "Grep", "Grep"), ("stop", "Bash", ls)) for _ in range(3)]
        want_lines = [
            "event matcher trung vị max mã mẫu lệnh",
            "PreToolUse Bash 60 ms 70 ms 0 Bash pre-a", "PreToolUse Bash 90 ms 95 ms 0 Bash ghi pre-a",
            "PreToolUse Grep|Bash 150 ms 400 ms 0 Bash pre-b", "PreToolUse Grep|Bash 170 ms 180 ms 0 Bash ghi pre-b",
            "PreToolUse Bash|Read 910 ms 920 ms 1 HỎNG Bash dead", f"HỎNG: {dead}",
            "PreToolUse Bash|Read 910 ms 920 ms 1 HỎNG Bash ghi dead", f"HỎNG: {dead}",
            "PreToolUse mcp__khac 8 ms 9 ms 0 Bash other",
            "PostToolUse Bash 100 ms 300 ms 0 Bash post", "PostToolUse Bash 120 ms 125 ms 2 chặn Bash block",
            "PostToolUse Bash 500 ms 520 ms 0 Bash ghi post", "PostToolUse Bash 130 ms 135 ms 2 chặn Bash ghi block",
            "PostToolUse Grep 700 ms 705 ms 0 HỎNG Grep soft", "HỎNG: mã 0 · ValueError: x",
            "Stop 20 ms 30 ms 3 HỎNG Bash stop", "HỎNG: mã 3 · hết giờ",
            "một lần gọi (chậm nhất Pre + chậm nhất Post): Bash 270 ms (chưa tính 1 hook HỎNG) · "
            "Bash ghi 670 ms (chưa tính 1 hook HỎNG) · Read 0 ms (chưa tính 1 hook HỎNG) · Edit 0 ms · "
            "Grep 150 ms (chưa tính 1 hook HỎNG) · Glob 0 ms",
            "mẫu Bash: `ls`, lệnh chỉ đọc · Bash ghi: `python x.py`, lệnh có thể ghi file"]
        # 2. Đo thật: lệnh shell nhận payload ở stdin, mã thoát và stderr của nó về tới phép đo. Hook ghi lại thứ nó nhận
        #    vào file tạm (đường dẫn viết thẳng trong lệnh: bản hỏng không đặt CLAUDE_PROJECT_DIR cũng không ghi được ra
        #    dự án thật)
        stub, seen = pathlib.Path(d) / "stub.py", pathlib.Path(d) / "seen.txt"
        stub.write_text(TIME_STUB, encoding="utf-8")
        hook = lambda mode: {"command": f'"{sys.executable}" -I "{stub}" "{seen}" {mode}'}
        settings.write_text(json.dumps({"hooks": {"PostToolUse": [
            {"matcher": "Edit", "hooks": [hook("ok")]}, {"matcher": "Read", "hooks": [hook("die"), hook("block")]}]}}),
            encoding="utf-8")
        real = hook_times(settings, 2, root)
        got = [(p.get("hook_event_name"), p.get("tool_name")) for p in map(json.loads, (
            line for line in (seen.read_text(encoding="utf-8") if seen.exists() else "").splitlines() if line.strip()))]
        said = [(k[1], t.codes, t.fault.split(":")[0], t.median > 0) for k, t in real.items()]
        for ok, name in (
                ([(k, tuple(t)) for k, t in found.items()] == want,
                 f"hook-time: mỗi hook và mẫu ra (trung vị, max, mã thoát, dòng lỗi), PreToolUse đo trước ({found})"),
                (cost == {"Bash": (270, 1), WRITE_SAMPLE: (670, 1), "Read": (0, 1), "Edit": (0, 0), "Grep": (150, 1), "Glob": (0, 0)},
                 "hook-time: một lần gọi = chậm nhất Pre + chậm nhất Post trong các hook khớp tool, theo mẫu; "
                 f"hook hỏng không tính, đếm riêng ({cost})"),
                (calls == want_calls,
                 f"hook-time: mỗi hook chạy đủ số lần trên từng mẫu của nó, payload của tool khớp matcher, kèm CLAUDE_PROJECT_DIR ({calls})"),
                (len(set(pre_ids)) == 6 and all(str(i).startswith(TIME_CALL) for i in pre_ids) and post_ids == pre_ids,
                 f"hook-time: mỗi lượt của mỗi mẫu một id lời gọi riêng, hook trước và sau lệnh chung id ({pre_ids}, {post_ids})"),
                (paired == [True] * 3, f"hook-time: hook sau lệnh thấy mốc mà hook trước lệnh của đúng lượt đó đặt ({paired})"),
                (left == ["toolu_01khac"], f"hook-time: đo xong không còn mốc của lời gọi giả, mốc của lời gọi khác còn nguyên ({left})"),
                (lines == want_lines, f"hook-time: bản in đánh dấu hook chặn, hook hỏng kèm dòng lỗi, giá nêu số hook hỏng chưa tính ({lines})"),
                (got == [("PostToolUse", "Edit")] * 2 + [("PostToolUse", "Read")] * 4
                 and said == [("Edit", [0], "", True), ("Read", [1], "mã 1 · FileNotFoundError", True), ("Read", [2], "", True)],
                 f"hook-time: hook thật nhận payload ở stdin; mã thoát, stderr, thời gian về tới phép đo ({got}, {said}, {list(real.values())})")):
            print(("ok   " if ok else "FAIL ") + name)
            if not ok:
                fails.append(name)
    return fails


# ---------- hook-ask: hook trả lời gì cho một lời gọi công cụ, không chạy lời gọi đó ----------

ASK_SESSION = "hook-ask-"  # đầu tên phiên giả; `hooks` bỏ các dòng của nó khi đếm


def hook_verdict(stdout, stderr, code):
    """(phán quyết, lời) của một hook PreToolUse: mã 2 là chặn, lời ở stderr; mã khác thì theo `permissionDecision` trong
    JSON ở stdout. Không có quyết định thì cho qua, kèm lời nhắc hay lỗi của chính hook nếu có."""
    if code == 2:
        return "CHẶN", stderr.strip()
    try:
        said = json.loads(stdout)["hookSpecificOutput"]
        word = {"deny": "CHẶN", "ask": "HỎI"}.get(said.get("permissionDecision"), "cho qua")
        return word, said.get("permissionDecisionReason") or said.get("additionalContext") or stderr.strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        return "cho qua", stderr.strip()


def ask_hooks(settings_path, calls, root):
    """Mỗi lời gọi một danh sách (lệnh hook, phán quyết, lời, giây, timeout) của các hook PreToolUse có matcher khớp trọn
    tên tool, chạy như Claude Code chạy: lệnh shell, JSON ở stdin, CLAUDE_PROJECT_DIR trong môi trường."""
    groups = json.loads(pathlib.Path(settings_path).read_text(encoding="utf-8")).get("hooks", {}).get("PreToolUse", [])
    answers = []
    for number, call in enumerate(calls, 1):
        payload = json.dumps({"session_id": f"{ASK_SESSION}{os.getpid()}-{number}", "cwd": str(root),
                              "hook_event_name": "PreToolUse", **call}).encode("utf-8")
        said = []
        for group in groups:
            if group.get("matcher") and not re.fullmatch(group["matcher"], call["tool_name"]):
                continue
            for hook in group.get("hooks", []):
                start = time.perf_counter()
                ran = subprocess.run(hook["command"], shell=True, input=payload, capture_output=True, cwd=root,
                                     env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root)))
                took = time.perf_counter() - start
                verdict = hook_verdict(ran.stdout.decode("utf-8", "replace"), ran.stderr.decode("utf-8", "replace"), ran.returncode)
                said.append((hook["command"], *verdict, took, hook.get("timeout")))
        answers.append(said)
    return answers


def cmd_hook_ask(args):
    root, calls = project_dir(), []
    for number, line in enumerate(pathlib.Path(args.calls).read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            call = json.loads(line)
            ok = isinstance(call["tool_name"], str) and isinstance(call["tool_input"], dict)
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            print(f'{args.calls}:{number}: cần một object {{"tool_name": "…", "tool_input": {{…}}}}')
            return 2
        calls.append(call)
    for number, (call, said) in enumerate(zip(calls, ask_hooks(args.settings or root / ".claude" / "settings.json", calls, root)), 1):
        print(f"{number} · {call['tool_name']} · {json.dumps(call['tool_input'], ensure_ascii=False)[:160]}")
        for command, word, text, took, limit in said:
            script = re.search(r"[^'\"\s]+\.py", command)
            print(f"    {word} · {took:.1f}/{limit or '?'} s · {script[0] if script else command[:70]}" + (f" · {' '.join(text.split())[:400]}" if text else ""))
        if not said:
            print("    không hook nào móc tool này")
    return 0


HOOK_STUB = '''import json, os, sys
sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
call, mode = json.loads(sys.stdin.read()), sys.argv[1]
if mode == "code":
    print("dừng ở mã thoát", file=sys.stderr)
    sys.exit(2)
if mode == "note":
    print(json.dumps({"hookSpecificOutput": {"additionalContext": "nhắc"}}))
elif mode == "ask" or "rm" in call["tool_input"].get("command", ""):
    print(json.dumps({"hookSpecificOutput": {"permissionDecision": "ask" if mode == "ask" else "deny", "permissionDecisionReason":
          "|".join((call["session_id"], call["cwd"], os.environ.get("CLAUDE_PROJECT_DIR", "")))}}))
'''


def selftest_hook_ask():
    """Ca của hook-ask; trả danh sách ca đỏ cho `cmd_selftest`."""
    import contextlib
    import io
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as d:
        stub, settings, calls_path = (pathlib.Path(d) / name for name in ("stub.py", "settings.json", "calls.jsonl"))
        stub.write_text(HOOK_STUB, encoding="utf-8")
        hook = lambda mode: {"command": f'"{sys.executable}" -I "{stub}" {mode}', "timeout": 30}
        settings.write_text(json.dumps({"hooks": {
            "PreToolUse": [{"matcher": "Bash|Write", "hooks": [hook("json")]}, {"matcher": "Bash", "hooks": [hook("note")]},
                           {"matcher": "Write", "hooks": [hook("code")]}, {"matcher": "Edit", "hooks": [hook("ask")]}],
            "PostToolUse": [{"matcher": "Bash", "hooks": [hook("code")]}]}}), encoding="utf-8")
        calls = [{"tool_name": "Bash", "tool_input": {"command": "rm ạ"}},
                 {"tool_name": "Bash", "tool_input": {"command": "rm b"}, "cwd": "nơi khác"},
                 {"tool_name": "Write", "tool_input": {}}, {"tool_name": "Edit", "tool_input": {}},
                 {"tool_name": "NotebookEdit", "tool_input": {}}]
        answers = [[(word, text) for _c, word, text, _s, _t in said] for said in ask_hooks(settings, calls, d)]
        session = lambda n: f"{ASK_SESSION}{os.getpid()}-{n}"
        want = [[("CHẶN", f"{session(1)}|{d}|{d}"), ("cho qua", "nhắc")], [("CHẶN", f"{session(2)}|nơi khác|{d}"), ("cho qua", "nhắc")],
                [("cho qua", ""), ("CHẶN", "dừng ở mã thoát")], [("HỎI", f"{session(4)}|{d}|{d}")], []]
        printed = []
        for lines in (json.dumps(calls[2]) + "\n\n" + json.dumps(calls[4]), '{"tool_name": "Bash"}'):
            calls_path.write_text(lines, encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cmd_hook_ask(argparse.Namespace(calls=str(calls_path), settings=str(settings)))
            printed.append((code, re.sub(r"\d+\.\d/30 s · \S+", "<hook>", buf.getvalue()).splitlines()))
    for ok, name in (
            (answers == want, f"hook-ask: chặn bằng mã 2 hay JSON, hỏi, lời nhắc, matcher khớp trọn tên, phiên riêng ({answers})"),
            (printed[0] == (0, ["1 · Write · {}", "    cho qua · <hook>", "    CHẶN · <hook> · dừng ở mã thoát",
                                "2 · NotebookEdit · {}", "    không hook nào móc tool này"]), f"hook-ask: bản in ({printed[0]})"),
            (printed[1][0] == 2 and "calls.jsonl:1" in printed[1][1][0], f"hook-ask: dòng sai khuôn thoát 2, nêu dòng ({printed[1]})")):
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)
    return fails


# ---------- digest: nguyên liệu cho bước quét cuối chat ----------

EXIT_CODE = re.compile(r"^Exit code (\d+)")
PY_RAISED = re.compile(r"^(?:[\w.]+\.)?\w*(?:Error|Exception|Interrupt)\b:?")
ERROR_WORD = re.compile(r"error|exception|fail|not found|no such|cannot|denied|traceback", re.I)
NOT_SPEECH = ("<system-reminder>", "<local-command", "<command-", "<task-notification", "<side-sessions-event", "Caveat:", "Base directory for this skill",
              "Tool loaded.", "This session is being continued")
# harness chèn lời nhắc vào cùng khối với lời gõ: bỏ khối nhắc, giữ phần developer gõ
REMINDER = re.compile(r"<system-reminder\b[^>]*>.*?</system-reminder>", re.S)
HEREDOC = re.compile(r"""(?:\bcat\s*>\s*["']?(?P<file>[^"'\s]+)["']?\s*)?<<-?\s*["']?\w+["']?[^\n]*\n(?P<body>.*)""", re.S)
# lời harness bọc quanh câu trả lời của hộp hỏi
ANSWER_WRAP = re.compile(r"^\s*(?:Your questions have been answered|The user answered):\s*"
                         r"|\s*(?:You can now continue|Read the answers carefully).*$", re.S)
HEREDOC_LINES = 8  # dưới mức này là lệnh nhỏ gõ tại chỗ, không phải script đáng thành công cụ
SHOW_CHARS = 4000  # một mục --show: đủ một lời developer dài hay một script tạm, không đổ cả log
NOISE = [(re.compile(r"`[^`]+`"), "`…`"),  # hook trích lệnh bị chặn trong backtick: mỗi lần một lệnh, cùng một lỗi
         (re.compile(r"[A-Za-z]:[\\/][^\s'\"]*|/[\w.~-]+(?:/[\w.~%-]+)+"), "<path>"),
         (re.compile(r"\b[0-9a-f]{8,}\b"), "<hex>"),
         (re.compile(r"\d+(?:\.\d+)?"), "#")]


def error_of(text, flagged_error=False):
    """Dòng lỗi của một kết quả công cụ, hoặc None khi kết quả không phải lỗi. Bốn dạng: `Exit code N` (N khác 0) của shell,
    JSON `"success": false` của MCP (lời lỗi ở `diagnostics`, `errorDetails`, `error` hay `message`; không có lời nào
    vẫn là lỗi), traceback Python in ra giữa output thành công, và kết quả harness gắn cờ `is_error` (`flagged_error`):
    hook chặn, auto mode từ chối, Edit không chạy — chữ của chúng không theo ba dạng kia."""
    s = text.lstrip()
    m = EXIT_CODE.match(s)
    if m:
        if m.group(1) == "0":
            return None
        rest = [ln.strip() for ln in s.splitlines()[1:] if ln.strip() and not ln.startswith("Shell cwd was reset")]
        flagged = [ln for ln in rest if ERROR_WORD.search(ln)]
        return f"exit {m.group(1)}: " + (flagged[-1] if flagged else rest[-1] if rest else "")
    if s.startswith("{"):
        try:
            o = json.loads(s)
        except ValueError:
            o = None
        if isinstance(o, dict) and o.get("success") is False:
            diag = [d.get("message", "") for d in o.get("diagnostics") or [] if d.get("severity") == "error"]
            said = diag[0] if diag else o.get("errorDetails") or o.get("error") or o.get("message") or ""
            return (str(said).strip().splitlines() or ["success: false"])[0]
    if "Traceback (most recent call last)" in s:
        raised = [ln.strip() for ln in s.splitlines() if PY_RAISED.match(ln)]
        if raised:
            return raised[-1]
    if flagged_error:
        said = s.replace("<tool_use_error>", "").replace("</tool_use_error>", "").strip()
        return (said.splitlines() or ["is_error"])[0]
    return None


def signature(line):
    for pattern, repl in NOISE:
        line = pattern.sub(repl, line)
    return line[:160]


def _inside_project(target, project):
    try:
        tp = pathlib.Path(target).resolve()
        pp = project.resolve()
        tp.relative_to(pp)
        return True
    except (OSError, ValueError):
        t_norm = str(pathlib.Path(target)).replace("\\", "/")
        p_norm = str(project).replace("\\", "/")
        if os.name == "nt":
            t_norm, p_norm = t_norm.lower(), p_norm.lower()
        return t_norm == p_norm or t_norm.startswith(p_norm.rstrip("/") + "/")


def error_of_agy(text, exit_code=None, error_field=None):
    """Dòng lỗi của một bước GENERIC Antigravity."""
    body = AGY_TS_HEADER.sub("", str(text or "")).lstrip()
    code = exit_code
    if code is None:
        m = AGY_EXIT_RE.search(body)
        if m:
            code = int(m.group(1))
    if code is not None and code != 0:
        om = AGY_CMD_OUT_RE.search(body)
        chunk = om.group(1) if om else body
        rest = [ln.strip() for ln in chunk.splitlines()
                if ln.strip() and not ln.startswith(("Shell cwd was reset", "Command exited with code",
                                                     "The tool's output was truncated", "Here is a preview"))]
        flagged = [ln for ln in rest if ERROR_WORD.search(ln)]
        return f"exit {code}: " + (flagged[-1] if flagged else rest[-1] if rest else "")
    if error_field:
        return str(error_field).splitlines()[0]
    return error_of(body)


def _agy_brain_roots(override=None):
    """Các thư mục brain/ chứa transcript Antigravity (hỗ trợ override trong selftest và --transcripts)."""
    roots = []
    if override:
        p = pathlib.Path(override)
        roots.append(p)
        if p.name != "brain" and (p / "brain").is_dir():
            roots.append(p / "brain")
    home = pathlib.Path.home()
    for app in ("antigravity", "antigravity-cli"):
        roots.append(home / ".gemini" / app / "brain")
    return roots


def _find_agy_session(session, project, brain_roots=None):
    """Tìm transcript Antigravity theo conversationId (kể cả subagent không có trong danh sách phiên chính)."""
    if not session:
        return None
    for sid, (tpath, _root_id) in agy_sessions_index(project).items():
        if sid.startswith(session):
            cand = _prefer_compact_transcript(pathlib.Path(tpath))
            if _can_read_file(cand):
                return cand
    roots = list(brain_roots) if brain_roots is not None else _agy_brain_roots()
    for root in roots:
        try:
            if not root.is_dir():
                continue
        except OSError:
            continue
        direct = root / session / ".system_generated" / "logs"
        for name in ("transcript.jsonl", "transcript_full.jsonl"):
            cand = direct / name
            if _can_read_file(cand):
                return cand
        try:
            entries = sorted(root.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for entry in entries:
            if not entry.name.startswith(session):
                continue
            logs = entry / ".system_generated" / "logs"
            for name in ("transcript.jsonl", "transcript_full.jsonl"):
                cand = logs / name
                if _can_read_file(cand):
                    return cand
    return None


def claude_blocks(path):
    """(số, khối, message, dòng) của từng khối trong transcript Claude Code, số tăng từ 1; mốc compact là (0, None, None,
    dòng). `digest` và `grep` cùng đi qua đây nên số `#` của hai lệnh là một."""
    idx = 0
    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") == "system" and o.get("subtype") == "compact_boundary":
            yield 0, None, None, o
        # Lời gõ giữa lượt nằm ở `attachment` kiểu `queued_command`. Mọi loại dòng khác (`api-request-blob` chép lại cả yêu
        # cầu gửi model) lặp nội dung đã có, đọc vào thì đếm lỗi hai lần và lời của harness thành lời developer.
        queued = o.get("attachment") or {}
        if o.get("type") == "attachment" and queued.get("type") == "queued_command":
            o = {**o, "message": {"role": "user", "content": queued.get("prompt")}, "origin": queued.get("origin")}
        elif o.get("type") not in ("user", "assistant"):
            continue
        msg = o.get("message") or {}
        content = msg.get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for c in content if isinstance(content, list) else []:
            if isinstance(c, dict):
                idx += 1
                yield idx, c, msg, o


def _full_steps(path):
    """Đọc lười sibling `transcript_full.jsonl` → {step_index: step_dict} khi `transcript.jsonl` cắt trường."""
    if getattr(path, "name", "") == "transcript_full.jsonl":
        return {}
    full = path.with_name("transcript_full.jsonl")
    out = {}
    try:
        if not full.is_file():
            return {}
        with full.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict) and "step_index" in d:
                    out[d["step_index"]] = d
    except OSError:
        return {}
    return out


def agy_blocks(path):
    """(số, kind, name_or_role, val, step_dict) cho từng khối trong transcript Antigravity; `digest` và `grep` dùng chung số `#`."""
    idx = 0
    queue = collections.deque()
    full_steps = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("truncated_fields"):
                if full_steps is None:
                    full_steps = _full_steps(path)
                o = full_steps.get(o.get("step_index"), o)
            t = o.get("type")
            if t == "CHECKPOINT":
                queue.clear()
                yield 0, "compact", "", "", o
            elif t == "USER_INPUT":
                queue.clear()
                idx += 1
                yield idx, "text", "user", _clean_agy_user(o.get("content", "")), o
            elif t == "PLANNER_RESPONSE":
                queue.clear()
                resp = str(o.get("response") or o.get("content") or "").strip()
                if resp:
                    idx += 1
                    yield idx, "text", "assistant", " ".join(resp.split()), o
                for tc in o.get("tool_calls") or []:
                    idx += 1
                    name = tc.get("name", "?")
                    cargs = _decode_args(tc.get("args"))
                    queue.append(name)
                    yield idx, "tool_use", name, cargs, o
            elif t == "GENERIC" and o.get("source") != "SYSTEM":
                idx += 1
                tool_name = queue.popleft() if queue else "?"
                yield idx, "tool_result", tool_name, str(o.get("content") or ""), o


def speech(text):
    """Lời trong một khối chữ, bỏ khối harness chèn; rỗng khi cả khối là của harness."""
    text = " ".join(REMINDER.sub("", text).split())
    return "" if text.startswith(NOT_SPEECH) else text


def cmd_grep(args):
    try:
        pattern = re.compile(args.pattern)
    except re.error as ex:
        print(f"mẫu hỏng: {ex}")
        return 2
    harness = getattr(args, "harness", "all")
    project = project_dir()
    if args.session and os.path.isfile(args.session):
        files = [pathlib.Path(args.session)]
    else:
        files = transcript_files(args.transcripts, project, 200 if args.session else args.last, harness)
        if args.session:
            picked = _pick_digest_transcript(files, args.session)
            if picked is None and harness in ("agy", "all"):
                picked = _find_agy_session(args.session, project, brain_roots=_agy_brain_roots(args.transcripts))
            files = [picked] if picked else []
    hits, sessions = 0, set()
    for path in filter(_can_read_file, files):
        seen = set()  # phiên rẽ nhánh hay compact ghi lại khối cũ: một lời gọi một id, một lời một nguyên văn
        sid = session_id_of(path)
        if detect_format(path) == "agy":
            items = []
            for idx, kind, label, val, o in agy_blocks(path):
                if kind not in ("text", "tool_use"):
                    continue
                call = kind == "tool_use"
                if call:
                    body = "\n".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in val.values())
                    key = ("call", o.get("step_index"), idx)
                else:
                    body = "" if val.startswith(NOT_SPEECH) else val
                    key = body
                items.append((idx, label, str(o.get("created_at") or o.get("timestamp") or "")[:16], body, key))
        else:
            items = []
            for idx, c, msg, o in claude_blocks(path):
                if c is None or c.get("type") not in ("text", "tool_use"):
                    continue
                call = c["type"] == "tool_use"
                body = "\n".join(map(str, (c.get("input") or {}).values())) if call else speech(c["text"])
                key = c.get("id") if call else body
                items.append((idx, c["name"] if call else msg.get("role"), (o.get("timestamp") or "")[:16], body, key))
        for idx, label, stamp, body, key in items:
            found = None if key in seen else pattern.search(body)
            seen.add(key)
            if not found:
                continue
            hits += 1
            sessions.add(path)
            start = max(0, found.start() - args.width // 3)
            print(f"{sid} #{idx} {stamp} {label}: " + " ".join(body[start:start + args.width].split()))
    print(f"{hits} mục ở {len(sessions)}/{len(files)} phiên" + (" · in trọn: digest --session <phiên> --show <#>" if hits else ""))
    return 0 if hits else 1


def cmd_rule(args):
    script, _, name = args.rule.rpartition(":")
    try:
        match = re.compile(args.match)
        spec = importlib.util.spec_from_file_location("rule_script", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rule = getattr(module, name)
    except (re.error, OSError, AttributeError) as ex:  # đường không phải .py thì spec là None
        print(f"cần <script.py>:<hàm> và mẫu đúng: {ex}")
        return 2
    main = transcript_files(args.transcripts, project_dir(), args.last, "claude")
    files = [f for m in main for f in (m, *sorted((m.parent / m.stem / "subagents").glob("*.jsonl")))]
    seen, hits, shown, broken = set(), 0, 0, 0
    for path in filter(_can_read_file, files):
        for idx, c, _msg, _o in claude_blocks(path):
            command = (c.get("input") or {}).get("command") if c and c.get("type") == "tool_use" and c.get("name") in SHELL_TOOLS else None
            if not isinstance(command, str) or command in seen:
                continue
            seen.add(command)
            line = f"{path.stem} #{idx} " + " ".join(command.split())[:args.width]
            try:
                got = rule(command)
            except Exception as ex:
                broken += 1
                print(f"LỖI {type(ex).__name__}: {ex} | {line}")
                continue
            hits += bool(got)
            if got and match.search(command):
                shown += 1
                print(line + ("" if got is True else f" → {str(got)[:args.width]}"))
    print(f"{name}: trúng {hits}/{len(seen)} lệnh khác nhau ({hits / max(1, len(seen)):.1%}) ở {len(main)} phiên, "
          f"{len(files) - len(main)} subagent" + (f" · khớp --match {shown}" if args.match else "") + (f" · ném lỗi {broken}" if broken else ""))
    return 1 if broken else 0


def _print_digest(label, compacts, users, errors, scripts, shown, args, subagents=None, peers=()):
    if shown is not None:
        for i, kind, name, body in shown:
            rest = 0 if getattr(args, "full", False) else len(body) - SHOW_CHARS
            print(f"=== #{i} {kind} {name}\n{body[:SHOW_CHARS] if rest > 0 else body}\n"
                  + (f"[còn {rest} ký tự: thêm --full]\n" if rest > 0 else ""))
        return 0
    print(f"phiên {label} · {compacts} lần compact")
    print(f"\nlời developer ({len(users)}):")
    for i, text in users:
        print(f"  #{i} {text[:args.width]}")
    if peers:
        print(f"\ntin của phiên khác, subagent — không phải lời developer ({len(peers)}):")
        for i, text in peers:
            print(f"  #{i} {text[:args.width]}")
    print(f"\nlỗi công cụ ({sum(v[0] for v in errors.values())}, {len(errors)} dấu hiệu; lặp ≥ 2 trước):")
    for (tool, _), (n, first, sample) in sorted(errors.items(), key=lambda kv: (-kv[1][0], kv[1][1])):
        print(f"  ×{n} {tool} #{first}: {sample[:args.width]}")
    seen = set()
    print("\nscript tạm (viết ngoài dự án, heredoc, eval_file):")
    for i, how, target, first in scripts:
        if (how, target) in seen:
            continue
        seen.add((how, target))
        print(f"  #{i} {how} {target}" + (f" — {first[:args.width // 2]}" if first else ""))
    if subagents:
        print(f"\nsubagent ({len(subagents)}): " + " · ".join(subagents))
    # bản tóm cắt mỗi mục còn một dòng; không nói cờ ở đây thì người đọc viết script lục transcript để xem mục đó
    print("\nin trọn một mục: chạy lại kèm --show <#>[,<#>]")
    return 0


def digest_agy(path, project, args, _seen=None, _brain_roots=None):
    users, errors, scripts, compacts = [], {}, [], 0
    subagents = []
    show = {int(x) for x in args.show.split(",")} if args.show else set()
    shown = []
    for idx, kind, name, val, o in agy_blocks(path):
        if kind == "compact":
            compacts += 1
        elif kind == "text":
            if idx in show:
                shown.append((idx, name, "", val))
            if name == "user" and val and not val.startswith(NOT_SPEECH) and val not in (u for _, u in users):
                users.append((idx, val))
        elif kind == "tool_use":
            cargs = val
            if idx in show:
                body = cargs.get("CommandLine") or cargs.get("Content") or json.dumps(cargs, ensure_ascii=False)
                shown.append((idx, "tool_use", name, str(body)))
            target = str(cargs.get("Path") or cargs.get("file_path") or cargs.get("file") or "")
            if name == "write_file" and target and not _inside_project(target, project):
                first = str(cargs.get("Content") or "").lstrip().splitlines()[:1]
                scripts.append((idx, "write_file", target, first[0] if first else ""))
            elif "eval_file" in name or (name == "call_mcp_tool" and "eval_file" in str(cargs.get("ToolName", ""))):
                scripts.append((idx, "eval_file", target or str(cargs.get("Arguments", "")), ""))
            elif name == "run_command":
                cmd = str(cargs.get("CommandLine") or "")
                m = HEREDOC.search(cmd) or PS_HERE.search(cmd)
                body = [ln for ln in (m.group("body").splitlines() if m else []) if ln.strip()]
                if len(body) >= HEREDOC_LINES:
                    fname = m.groupdict().get("file") if m else None
                    scripts.append((idx, "heredoc", fname or f"(chạy thẳng) {body[0].strip()[:60]}", body[0].strip()))
        elif kind == "tool_result":
            content = val
            if idx in show:
                shown.append((idx, "tool_result", name, content))
            if name == "invoke_subagent":
                for sid in AGY_SUBAGENT_RE.findall(content):
                    if sid not in subagents:
                        subagents.append(sid)
            err = error_of_agy(content, exit_code=o.get("exit_code"), error_field=o.get("error"))
            if name == "ask_question" and err is None:
                stripped = AGY_TS_HEADER.sub("", content)
                answer = "[hỏi] " + " ".join(ANSWER_WRAP.sub("", stripped).split())
                if answer != "[hỏi] " and answer not in (u for _, u in users):
                    users.append((idx, answer))
            if err is not None:
                key = (name, signature(err))
                hit = errors.setdefault(key, [0, idx, err])
                hit[0] += 1
    sid = session_id_of(path)
    rc = _print_digest(sid, compacts, users, errors, scripts, shown if show else None, args, subagents=subagents)
    if getattr(args, "with_subagents", False) and not show and subagents:
        visited = set(_seen or ())
        visited.add(sid)
        roots = _brain_roots if _brain_roots is not None else _agy_brain_roots(getattr(args, "transcripts", None))
        for sub_id in subagents:
            if sub_id in visited:
                continue
            visited.add(sub_id)
            sub_path = _find_agy_session(sub_id, project, brain_roots=roots)
            print(f"\n--- subagent {sub_id} ---")
            if sub_path is None:
                print(f"không thấy transcript subagent: {sub_id}")
            else:
                digest_agy(sub_path, project, args, _seen=visited, _brain_roots=roots)
    return rc


def _can_read_file(path):
    try:
        with path.open("rb"):
            return True
    except OSError:
        return False


def _pick_digest_transcript(files, session=None):
    """Chọn transcript khớp `session` (hoặc bản đọc được mới nhất khi không truyền `session`, bỏ qua file bị sandbox chặn)."""
    if session:
        return next((f for f in files if f.stem.startswith(session) or session_id_of(f).startswith(session)), None)
    return next((f for f in files if _can_read_file(f)), None)


def cmd_digest(args):
    """Một phiên → lời developer, lỗi công cụ gộp theo dấu hiệu, script tạm đã viết hay chạy. Đọc để chưng cất
    (`workflow` › Bàn giao): lỗi lặp là ứng viên memory, script tạm là ứng viên công cụ, lời developer là thứ đã chốt hay sửa."""
    project = project_dir()
    harness = getattr(args, "harness", "all")
    if args.session and os.path.isfile(args.session):
        path = pathlib.Path(args.session)
    else:
        files = transcript_files(args.transcripts, project, 200, harness)
        path = _pick_digest_transcript(files, args.session)
        if path is None and args.session and harness in ("agy", "all"):
            path = _find_agy_session(args.session, project, brain_roots=_agy_brain_roots(args.transcripts))
        if path is None:
            print("không thấy transcript đọc được")
            return 1
    if not _can_read_file(path):
        print(f"không đọc được transcript: {path}")
        return 1
    if detect_format(path) == "agy":
        return digest_agy(path, project, args)
    names, users, errors, scripts, compacts = {}, [], {}, [], 0
    peers = []
    counted = set()  # transcript ghi lại cùng một kết quả nhiều lần (sau compact, khi phiên rẽ nhánh)
    show = {int(x) for x in args.show.split(",")} if args.show else set()
    shown = []
    for idx, c, msg, o in claude_blocks(path):
        if c is None:
            compacts += 1
            continue
        origin = o.get("origin")
        peer = isinstance(origin, dict) and origin.get("kind") == "peer"
        kind = c.get("type")
        if idx in show:
            inp = c.get("input") or {}
            body = c.get("text") or inp.get("command") or inp.get("content") or (
                result_text(c) if kind == "tool_result" else "\n".join(
                    f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in inp.items()))
            shown.append((idx, kind, c.get("name", ""), body))
        if kind == "text" and msg.get("role") == "user" and (peer or not o.get("isMeta")):
            text = speech(c["text"])
            said = peers if peer else users
            if text and text not in (u for _, u in said):
                said.append((idx, text))
        elif kind == "tool_use":
            names[c.get("id")] = c.get("name", "?")
            inp = c.get("input") or {}
            target = inp.get("file_path") or inp.get("file") or ""
            if c.get("name") == "Write" and target and not _inside_project(target, project):
                first = (inp.get("content") or "").lstrip().splitlines()[:1]
                scripts.append((idx, "Write", target, first[0] if first else ""))
            elif "eval_file" in c.get("name", ""):
                scripts.append((idx, "eval_file", target, ""))
            elif c.get("name") in ("Bash", "PowerShell"):
                m = HEREDOC.search(inp.get("command", ""))
                body = [ln for ln in (m["body"].splitlines() if m else []) if ln.strip()]
                if len(body) >= HEREDOC_LINES:
                    scripts.append((idx, "heredoc", m["file"] or f"(chạy thẳng) {body[0].strip()[:60]}", body[0].strip()))
        elif kind == "tool_result" and (c.get("tool_use_id"), result_text(c)) not in counted:
            result = result_text(c)
            counted.add((c.get("tool_use_id"), result))
            asked = names.get(c.get("tool_use_id")) == "AskUserQuestion"
            err = error_of(result, bool(c.get("is_error")) and not asked)
            # Lựa chọn developer bấm trong hộp hỏi là lời chốt như lời gõ, nhưng nằm trong kết quả công cụ.
            if asked and err is None:
                answer = "[hỏi] " + " ".join(ANSWER_WRAP.sub("", result).split())
                if answer not in (u for _, u in users):
                    users.append((idx, answer))
            if err is not None:
                key = (names.get(c.get("tool_use_id"), "?"), signature(err))
                hit = errors.setdefault(key, [0, idx, err])
                hit[0] += 1
    return _print_digest(path.stem, compacts, users, errors, scripts, shown if show else None, args, peers=peers)


# ---------- commit: phiên nào đã làm ra nó ----------

WRITERS = ("Write", "Edit", "MultiEdit", "NotebookEdit", "write_file", "edit_file")
COMMIT_SLACK = 600  # giây giữa giờ commit và lúc transcript ghi kết quả lệnh commit


def path_key(p):
    p = str(p).replace("\\", "/")
    return p.lower() if os.name == "nt" else p


def commit_windows(repo, rev):
    """(giờ commit, tiêu đề, {file: (đường dẫn trong repo, từ, tới)}); ghi trước lần commit trước của chính file là việc của commit cũ."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", *args],
                              capture_output=True, encoding="utf-8").stdout.strip()
    at = int(git("show", "-s", "--format=%ct", f"{rev}^{{commit}}") or 0)
    files = git("diff-tree", "--root", "-r", "--no-commit-id", "--name-only", rev).splitlines() if at else []
    return at, git("show", "-s", "--format=%s", rev) if at else "", {path_key(repo / f): (f, int(git("log", "-1", "--format=%ct", f"{rev}^", "--", f) or 0), at) for f in files}


def arrival(repo, rev):
    """Mục reflog sớm nhất trỏ tới commit: lệnh đưa nó vào máy này, và lúc nào."""
    git = lambda *args: subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", errors="replace").stdout
    full = git("rev-parse", f"{rev}^{{commit}}").strip()
    rows = [line.split("\t") for line in git("reflog", "show", "--all", "--date=unix", "--format=%H%x09%gd%x09%gs").splitlines()]
    seen = [(int(ref.rsplit("{", 1)[1][:-1]), said) for commit, ref, said, *_ in rows if commit == full]
    if not seen:
        return "reflog không có commit này"
    at, said = min(seen)
    return f"vào máy này {datetime.datetime.fromtimestamp(at):%Y-%m-%d %H:%M} bằng `{said[:80]}`"


def epoch(stamp):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def session_work(path, repo, rev, at, title, windows):
    """({file của commit mà phiên đã ghi: giờ ghi cuối}, phiên có chạy lệnh commit đó không)."""
    wrote, committed, running = {}, False, {}   # running: lệnh commit gọi trước giờ commit, chờ kết quả
    made = re.compile(r"\[[^\[\]]{1,80} " + rev[:7] + r"[0-9a-f]*\]")
    for part in [path, *path.with_suffix("").glob("subagents/*.jsonl")]:
        with part.open(encoding="utf-8") as lines:
            for line in lines:
                said = made.search(line)
                ends = [i for i in running if i in line]
                if not said and not ends and "commit" not in line and not any(f'"{name}"' in line for name in WRITERS):
                    continue
                try:
                    o = json.loads(line)
                    when = epoch(o.get("timestamp") or o["created_at"])
                except (ValueError, KeyError):
                    continue
                committed |= bool(said) and abs(when - at) <= COMMIT_SLACK
                content = (o.get("message") or {}).get("content")
                blocks = [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []
                for c in blocks:
                    command = str((c.get("input") or {}).get("command") or "")
                    if c.get("id") and "commit" in command and when <= at:
                        running[c["id"]] = title in command
                    named = running.pop(c.get("tool_use_id"), None)
                    committed |= named is not None and when >= at and (named or rev[:7] in line)
                calls = [(c.get("name"), c.get("input") or {}) for c in blocks]
                calls += [(c.get("name"), _decode_args(c.get("args"))) for c in o.get("tool_calls") or []]
                for name, given in calls:
                    target = given.get("file_path") or given.get("notebook_path") or given.get("Path")
                    key = path_key(repo / str(target)) if name in WRITERS and target else None
                    if key in windows and windows[key][1] < when <= windows[key][2]:
                        wrote[windows[key][0]] = max(when, wrote.get(windows[key][0], 0))
    return wrote, committed


def cmd_commit(args):
    """Phiên đã ghi các file của một commit, nhiều file đứng trước."""
    repo = pathlib.Path(args.repo).resolve() if args.repo else project_dir()
    at, title, windows = commit_windows(repo, args.rev)
    if not windows:
        print(f"{args.rev}: không có commit này ở {repo}, hay commit gộp không file nào")
        return 1
    since, rows = min(w[1] for w in windows.values()), []
    # repo lồng trong dự án khác (submodule): phiên mở ở dự án ngoài, transcript nằm theo đường dẫn của nó
    opened_at = [repo] if args.transcripts else [repo, *repo.parents]
    for path in {p: 0 for at_dir in opened_at for p in transcript_files(args.transcripts, at_dir, 10 ** 6, args.harness)}:
        if _safe_mtime(path) < since or not _can_read_file(path):
            continue
        wrote, committed = session_work(path, repo, args.rev, at, title, windows)
        if wrote or committed:
            rows.append((committed, len(wrote), session_id_of(path), wrote))
    print(f"commit {args.rev} · {len(windows)} file · {arrival(repo, args.rev)}")
    for committed, count, sid, wrote in sorted(rows, key=lambda r: (r[0], r[1]), reverse=True):
        last = f" · ghi lần cuối {datetime.datetime.fromtimestamp(max(wrote.values())):%Y-%m-%d %H:%M}" if wrote else ""
        print(f"  {sid} · ghi {count}/{len(windows)} file{last}" + (" · chạy lệnh commit" if committed else ""))
    unseen = len(windows) - len({f for row in rows for f in row[3]})
    print(f"file không phiên nào ghi bằng công cụ: {unseen}" if rows else "không phiên nào trên máy này ghi file của commit")
    return 0 if rows else 1


def selftest_commit():
    """Ca của commit; trả danh sách ca đỏ cho `cmd_selftest`."""
    import contextlib
    import io
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as td:
        repo, logs = pathlib.Path(td).resolve() / "repo", pathlib.Path(td) / "logs"
        repo.mkdir()
        logs.mkdir()
        stamp = lambda minute: f"2026-01-01T10:{minute:02d}:00Z"

        def git(*args, minute=0):
            env = {**os.environ, "GIT_COMMITTER_DATE": stamp(minute), "GIT_AUTHOR_DATE": stamp(minute)}
            return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                   *args], check=True, capture_output=True, encoding="utf-8", env=env).stdout.strip()

        git("init", "-q")
        for minute, files in ((10, "ab"), (30, "abc")):
            for name in files:
                (repo / f"{name}.txt").write_text(f"{name}{minute}", encoding="utf-8")
            git("add", "-A")
            git("commit", "-q", "--no-verify", "-m", "tiêu đề", minute=minute)
        rev = git("rev-parse", "HEAD")
        write = lambda minute, name, tool="Edit": {"type": "assistant", "timestamp": stamp(minute), "message": {"content": [
            {"type": "tool_use", "name": tool, "input": {"file_path": str(repo / f"{name}.txt")}}]}}
        printed = lambda minute: {"type": "user", "timestamp": stamp(minute), "message": {"content": [
            {"type": "tool_result", "content": f"[main {rev[:7]}] x"}]}}
        def shell(command, start, end, result):   # một lệnh shell: lúc gọi, lúc có kết quả
            return [{"type": "assistant", "timestamp": stamp(start), "message": {"content": [
                        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": command, "description": "commit"}}]}},
                    {"type": "user", "timestamp": stamp(end), "message": {"content": [
                        {"type": "tool_result", "tool_use_id": "t1", "content": result}]}}]
        both = write(20, "a", "Read")   # một lượt vừa đọc file của commit vừa ghi file ngoài commit
        both["message"]["content"] += write(20, "outside")["message"]["content"]
        sessions = {"two-files": [write(20, "a"), write(21, "b", "Write"), write(40, "c")],
                    "old-commit": [write(5, "a")], "after-commit": [write(35, "a"), printed(55)],
                    "only-read": [both], "ran-commit": [printed(31)], "by-subagent": [write(9, "b")],
                    "by-subagent/subagents/agent-1": [write(22, "b")],
                    "quiet-hash": shell("python partial_commit.py commit -m @m.txt && git log -1 --oneline", 29, 31, f"{rev[:8]} x"),
                    "quiet-title": shell("git -C repo commit -q -m 'tiêu đề'", 29, 31, ""),
                    "other-commit": shell("git commit -q -F m.txt", 29, 31, "xong"),
                    "later-commit": shell("git commit -q -m y && git log -3 --oneline", 32, 33, f"{rev[:8]} x"),
                    "earlier-commit": shell("git commit -q -m 'tiêu đề'", 8, 11, ""),
                    "only-log": shell("git log -1 --oneline", 29, 31, f"{rev[:8]} x"),
                    "agy/.system_generated/logs/transcript": [{"step_index": 1, "type": "PLANNER_RESPONSE", "created_at": stamp(23),
                                                               "tool_calls": [{"name": "write_file", "args": {
                                                                   "Path": json.dumps(str(repo / "a.txt"))}}]}]}
        for name, lines in sessions.items():
            path = logs / f"{name}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(json.dumps(line) for line in lines), encoding="utf-8")

        def run(which, where=repo):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cmd_commit(argparse.Namespace(rev=which, repo=str(where), transcripts=str(logs), harness="all"))
            return code, out.getvalue().splitlines()

        code, lines = run(rev[:8])
        found = [line.split(" · ")[0].strip() for line in lines[1:-1]]
        if code or sorted(found[:3]) != ["quiet-hash", "quiet-title", "ran-commit"] or found[3] != "two-files" \
                or sorted(found[4:]) != ["agy", "by-subagent"]:
            fails.append(f"commit: phiên và thứ tự {code} {lines}")
        if not any(line.startswith("  two-files · ghi 2/3 file · ghi lần cuối ") for line in lines) or lines[-1][-1] != "1":
            fails.append(f"commit: số file {lines}")
        home = pathlib.Path(td) / "home"
        kept = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
        os.environ.update(HOME=str(home), USERPROFILE=str(home))
        try:
            outer = transcript_dir(repo.parent)
            outer.mkdir(parents=True)
            (outer / "outside.jsonl").write_text(json.dumps(write(20, "a")), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cmd_commit(argparse.Namespace(rev=rev, repo=str(repo), transcripts=None, harness="claude"))
            if code or "outside · ghi 1/3 file" not in out.getvalue():
                fails.append(f"commit: phiên mở ở thư mục cha của repo {code} {out.getvalue()}")
        finally:
            for k, v in kept.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})
        if run("0" * 8)[0] != 1:
            fails.append("commit: hash không có phải trả mã 1")
        git("branch", "later", minute=40)   # mục reflog muộn hơn của cùng commit, không phải lệnh tạo ra nó
        copy = pathlib.Path(td).resolve() / "copy"
        git("clone", "-q", str(repo), str(copy))
        for which, where, want in ((rev, repo, "bằng `commit: tiêu đề`"), (rev, copy, "bằng `clone: from "),
                                   (git("rev-parse", "HEAD^"), copy, "reflog không có commit này")):
            head = run(which, where)[1][0]
            if want not in head:
                fails.append(f"commit: cách vào máy, chờ {want!r}: {head}")
    return fails


# ---------- timeline: một phiên mất thời gian vào đâu ----------

ASK_TOOLS = ("AskUserQuestion", "ExitPlanMode")  # kết quả chỉ về khi developer bấm: là chờ developer, không phải lệnh chậm
COMMAND_NAME = re.compile(r"<command-name>\s*(.*?)\s*</command-name>", re.S)


def covered(spans, start, end):
    """Số giây của [start, end] nằm trong ít nhất một khoảng; chỗ các khoảng chồng nhau tính một lần."""
    total, at = 0.0, start
    for a, b in sorted(spans):
        a, b = max(a, at), min(b, end)
        if b > a:
            total, at = total + b - a, b
    return total


def session_timeline(path):
    """Một transcript Claude Code → {said: [(giờ, lời mở chặng)], mid: [(giờ, lời gõ giữa lượt)], calls: [(bắt đầu, xong,
    chạy nền không, tên, tóm)], tools, idle, asked: khoảng lệnh chạy, chờ lệnh nền, chờ developer, end: giờ cuối}."""
    events = []
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                o = json.loads(line)
                events.append((epoch(o["timestamp"]), len(events), o))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    uses, done, ended, said, mid, gaps, last = {}, {}, {}, [], [], [], None
    # Theo giờ, không theo thứ tự dòng: nén ngữ cảnh ghi lời nối tiếp và lệnh `/compact` sau các dòng muộn hơn chúng.
    for when, _, o in sorted(events, key=lambda e: e[:2]):
        kind, queued, origin = o.get("type"), o.get("attachment") or {}, o.get("origin")
        content = (o.get("message") or {}).get("content")
        typed_mid_turn = kind == "attachment" and queued.get("type") == "queued_command"
        if typed_mid_turn:
            content, origin = queued.get("prompt"), queued.get("origin")
        elif kind == "queue-operation" and o.get("operation") == "enqueue":
            content = o.get("content")
        elif kind not in ("user", "assistant"):
            if o.get("subtype") in ("stop_hook_summary", "compact_boundary"):
                last = when
            continue
        blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content or []
        for c in (b for b in blocks if isinstance(b, dict)):
            if c.get("type") == "tool_use":
                uses.setdefault(c.get("id"), (when, c.get("name", "?"), c.get("input") or {}))
            elif c.get("type") == "tool_result":
                done.setdefault(c.get("tool_use_id"), when)  # cùng một kết quả còn được chép lại sau nén, sau rẽ nhánh
            elif c.get("type") == "text" and kind != "assistant":
                text = " ".join(REMINDER.sub("", c.get("text") or "").split())
                note = text.startswith("<task-notification>")
                if note:
                    for use in re.findall(r"<tool-use-id>\s*(\S+?)\s*</tool-use-id>", text):
                        ended.setdefault(use, when)
                if kind == "queue-operation" or not text:
                    continue
                other = note or text.startswith("<side-sessions-event") or isinstance(origin, dict) and origin.get("kind") == "peer"
                command = COMMAND_NAME.search(text) if text.startswith("<command-") else None
                speech = command[1] if command else text
                if not other and (o.get("isMeta") or not command and text.startswith((*NOT_SPEECH, "[Request interrupted"))):
                    continue
                if typed_mid_turn:
                    mid += [] if other else [(when, speech)]
                    continue
                gaps.append((last if last is not None else when, when, other))
                if not other and (when, speech) not in said:
                    said.append((when, speech))
        if kind != "queue-operation" and not o.get("isMeta"):  # lời máy chèn cùng giờ với `/lệnh` không phải agent đang làm
            last = when
    running = [(uses[use][0], when) for use, when in ended.items() if use in uses]
    idle = [(start, when) for start, when, other in gaps if other]
    asked = [(uses[use][0], when) for use, when in done.items() if use in uses and uses[use][1] in ASK_TOOLS]
    for start, when, other in gaps:
        if not other:
            free = min(when, max((b for a, b in running if a <= start < b), default=start))
            idle.append((start, free))
            asked.append((free, when))
    calls = []
    for use, (start, name, given) in uses.items():
        finish = ended.get(use) or done.get(use)
        if finish and name not in ASK_TOOLS:
            what = [given.get(k) for k in ("description", "command", "file_path", "file", "pattern") if given.get(k)]
            calls.append((start, finish, use in ended, name, " · ".join(" ".join(str(w).split()) for w in what)))
    tools = [(uses[use][0], when) for use, when in done.items() if use in uses and uses[use][1] not in ASK_TOOLS]
    return {"said": said, "mid": mid, "calls": calls, "tools": tools, "idle": idle, "asked": asked, "end": last}


AGY_ASK_TOOLS = ("ask_question",)
AGY_USER_REQ_RE = re.compile(r"</?USER_REQUEST>")
AGY_BG_END_ANY_RE = re.compile(r'Task id "([^"]+)" (?:finished|was canceled)')
AGY_SENDER_RE = re.compile(r"\bsender=([^\s]+)")


def _agy_user_speech(raw):
    cleaned = AGY_USER_REQ_RE.sub("", AGY_META_RE.sub("", str(raw or "")))
    return " ".join(cleaned.split())


def agy_timeline(path):
    """Một transcript Antigravity → cùng cấu trúc `session_timeline` để `timeline` chạy đồng nhất trên cả hai harness."""
    said, mid, calls, tools, gaps, ask_spans = [], [], [], [], [], []
    queue = collections.deque()
    bg_waiting, bg_spans = {}, []
    full_map = None
    last = None
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = d.get("type")
            when = epoch_opt(d.get("created_at") or d.get("timestamp"))
            if t == "USER_INPUT":
                speech = _agy_user_speech(d.get("content"))
                if when is not None and speech:
                    gaps.append((last if last is not None else when, when, False))
                    if (when, speech) not in said:
                        said.append((when, speech))
                    last = max(last, when) if last is not None else when
                queue.clear()
            elif t == "SYSTEM_MESSAGE" or (t == "GENERIC" and d.get("source") == "SYSTEM"):
                text = str(d.get("content") or "")
                done_ids = set(AGY_BG_END_ANY_RE.findall(text))
                if "[Message]" in text and ("finished with result" in text or "was canceled" in text or "Subagent" in text):
                    done_ids.update(AGY_SENDER_RE.findall(text))
                matched_bg = False
                for tid in done_ids:
                    if tid in bg_waiting and when is not None:
                        t0, bname, bwhat = bg_waiting.pop(tid)
                        end_t = max(t0, when)
                        bg_spans.append((t0, end_t))
                        calls.append((t0, end_t, True, bname, bwhat))
                        matched_bg = True
                if when is not None and (matched_bg or "Background command is still running" in text):
                    if last is not None and when > last:
                        gaps.append((last, when, True))
                    last = max(last, when) if last is not None else when
            elif t == "CHECKPOINT":
                if when is not None:
                    last = max(last, when) if last is not None else when
                queue.clear()
            elif t == "PLANNER_RESPONSE":
                queue.clear()
                for tc in d.get("tool_calls") or []:
                    name = tc.get("name", "?")
                    cargs = _decode_args(tc.get("args"))
                    what = [cargs.get(k) for k in ("toolSummary", "CommandLine", "command", "Path", "file_path",
                                                   "Role", "Prompt", "Query", "Pattern", "focus") if cargs.get(k)]
                    summary = " · ".join(" ".join(str(w).split()) for w in what[:2])
                    queue.append((name, summary, when))
                if when is not None:
                    last = max(last, when) if last is not None else when
            elif t == "GENERIC" and d.get("source") != "SYSTEM":
                content = str(d.get("content") or "")
                if "content" in (d.get("truncated_fields") or []):
                    if full_map is None:
                        full_map = _full_step_contents(path)
                    content = str(full_map.get(d.get("step_index"), content))
                name, summary, call_ts = queue.popleft() if queue else ("tool", "", when)
                cm1, cm2 = AGY_CREATED_RE.search(content), AGY_COMPLETED_RE.search(content)
                t0 = (epoch_opt(cm1.group(1)) if cm1 else None) or call_ts or when
                t1 = (epoch_opt(cm2.group(1)) if cm2 else None) or epoch_opt(d.get("completed_at")) or when or t0
                if t0 is None or t1 is None:
                    continue
                t1 = max(t0, t1)
                if name in AGY_ASK_TOOLS:
                    ask_spans.append((t0, t1))
                else:
                    bgm = AGY_BG_START_RE.search(content)
                    subm = AGY_SUBAGENT_RE.search(content) if name == "invoke_subagent" else None
                    if bgm:
                        bg_waiting[bgm.group(1)] = (t0, name, summary)
                        tools.append((t0, t1))
                    elif subm:
                        bg_waiting[subm.group(1)] = (t0, name, summary)
                        tools.append((t0, t1))
                    else:
                        tools.append((t0, t1))
                        calls.append((t0, t1, False, name, summary))
                last = max(last, t1) if last is not None else t1
    idle = [(start, w) for start, w, other in gaps if other]
    asked = list(ask_spans)
    for start, w, other in gaps:
        if not other:
            free = min(w, max((b for a, b in bg_spans if a <= start < b), default=start))
            idle.append((start, free))
            asked.append((free, w))
    return {"said": said, "mid": mid, "calls": calls, "tools": tools, "idle": idle, "asked": asked, "end": last}


def timeline_rows(t):
    """[(bắt đầu, xong, model, lệnh, chờ nền, chờ developer, lời)] theo giây; bốn cột giữa cộng lại đúng bằng độ dài chặng."""
    if not t["said"] or t["end"] is None:
        return []
    rows, starts = [], [when for when, _ in t["said"]] + [max(t["end"], t["said"][-1][0])]
    for (start, text), end in zip(t["said"], starts[1:]):
        asked = covered(t["asked"], start, end)
        idle = covered(t["asked"] + t["idle"], start, end) - asked
        tools = covered(t["asked"] + t["idle"] + t["tools"], start, end) - asked - idle
        rows.append((start, end, max(0.0, end - start - asked - idle - tools), tools, idle, asked, text))
    return rows


def cmd_timeline(args):
    harness = getattr(args, "harness", "all")
    given = args.session if args.session and os.path.isfile(args.session) else None
    path = pathlib.Path(given) if given else None
    if path is None and args.session and harness in ("agy", "all"):
        path = _find_agy_session(args.session, project_dir(),
                                 _agy_brain_roots(args.transcripts) if args.transcripts else None)
    if path is None:
        path = _pick_digest_transcript(transcript_files(args.transcripts, project_dir(), 200, harness), args.session)
    if path is None:
        print("không thấy transcript nào khớp phiên này")
        return 1
    is_agy = detect_format(path) == "agy"
    t = agy_timeline(path) if is_agy else session_timeline(path)
    sid = session_id_of(path) if is_agy else path.stem
    rows = list(enumerate(timeline_rows(t), 1))
    if args.rows:
        first, _, final = args.rows.partition("-")
        rows = [r for r in rows if int(first) <= r[0] <= int(final or first)]
    if not rows:
        print("không có chặng nào: phiên chưa có lời developer, hay --rows ngoài khoảng")
        return 1
    clock = lambda when, form="%H:%M:%S": datetime.datetime.fromtimestamp(when).strftime(form)
    minutes = lambda values: "".join(f"{v / 60:>9.1f}" for v in values)
    h_label = "Antigravity" if is_agy else "Claude Code"
    print(f"phiên {sid} ({h_label}) · giờ máy này · đơn vị phút")
    print(f"{'#':>4} {'bắt đầu':14}{'dài':>9}{'model':>9}{'lệnh':>9}{'chờ nền':>9}{'chờ dev':>9}  lời developer")
    for n, (start, end, *parts, text) in rows:
        print(f"{n:>4} {clock(start, '%d/%m %H:%M:%S'):14}{minutes([end - start, *parts])}  {text[:args.width]}")
        for when, typed in t["mid"]:
            if start <= when < end:
                print(f"{'+':>4} {clock(when, '%d/%m %H:%M:%S'):14}{'':45}  {typed[:args.width]}")
    total = [sum(r[1][i] for r in rows) for i in range(2, 6)]
    print(f"{'':4} {'cộng':14}{minutes([sum(total), *total])}")
    low, high = rows[0][1][0], rows[-1][1][1]
    slow = sorted((c for c in t["calls"] if low <= c[0] < high), key=lambda c: c[0] - c[1])[:args.top]
    print("lệnh lâu nhất, giây (lệnh chạy cùng lúc chồng giờ nhau, không cộng được):")
    for start, end, behind, name, what in slow:
        print(f"{end - start:>8.0f}  {clock(start)}  {'nền' if behind else '   '}  {name}  {what[:args.width]}")
    return 0


def selftest_timeline():
    """Ca của timeline; trả danh sách ca đỏ cho `cmd_selftest`. Giờ viết theo giây kể từ mốc, số mong đợi cộng tay."""
    import contextlib
    import io
    import tempfile
    stamp = lambda s: (datetime.datetime(2026, 1, 1, 10, tzinfo=datetime.timezone.utc)
                       + datetime.timedelta(seconds=s)).isoformat().replace("+00:00", "Z")
    at = lambda s, **o: {"timestamp": stamp(s), **o}
    user = lambda s, text, **o: at(s, type="user", message={"role": "user", "content": text}, **o)
    agent = lambda s: at(s, type="assistant", message={"content": [{"type": "text", "text": "xong"}]})
    use = lambda s, uid, name="Bash", **inp: at(s, type="assistant", message={"content": [
        {"type": "tool_use", "id": uid, "name": name, "input": inp}]})
    result = lambda s, uid: at(s, type="user", message={"content": [
        {"type": "tool_result", "tool_use_id": uid, "content": "ok"}]})
    note = lambda uid: f"<task-notification> <task-id>t</task-id> <tool-use-id>{uid}</tool-use-id> </task-notification>"
    lines = [
        # chặng 1, 740 giây: lệnh 60 + hai lệnh song song 60, model 20, chờ developer 600
        user(0, "việc A"), use(10, "u1", command="build"), result(70, "u1"),
        use(70, "u2", command="tìm"), use(80, "u3", command="đọc"), result(110, "u3"), result(130, "u2"), agent(140),
        # chặng 2, 200 giây: developer nhắn khi lệnh nền còn chạy, nên 180 giây trước đó là chờ nền
        user(740, "việc B"), use(750, "u4", command="test", run_in_background=True), result(751, "u4"), agent(760),
        # chặng 3, 1470 giây: chờ nền 290, hộp hỏi 300 là chờ developer; lời gõ giữa lượt không mở chặng
        user(940, "lâu vậy"), agent(950), user(1240, note("u4")),
        use(1250, "q1", "AskUserQuestion"), result(1550, "q1"),
        at(1560, type="attachment", attachment={"type": "queued_command", "prompt": "nhớ ghi lại"}),
        # u5 xong lúc 1810 mà không mở lượt: 240 giây đầu là chờ nền, 600 giây sau là chờ developer
        use(1565, "u5", command="quét", run_in_background=True), result(1566, "u5"), agent(1570),
        at(1810, type="queue-operation", operation="enqueue", content=note("u5")),
        # chặng 4: nén ngữ cảnh ghi lời nối tiếp trước lệnh /compact và chép lại một kết quả cũ
        user(2440, "This session is being continued from a previous conversation"), result(2440, "u1"),
        user(2410, "lời máy tự chèn", isMeta=True), user(2410, "<command-name>/compact</command-name>"),
    ]
    want = [(20, 120, 0, 600), (19, 1, 180, 0), (39, 1, 530, 900), (30, 0, 0, 0)]
    agy_steps = [
        {"step_index": 0, "type": "USER_INPUT", "created_at": stamp(0),
         "content": "<USER_REQUEST>\nmerge Horcrux\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nt\n</ADDITIONAL_METADATA>"},
        {"step_index": 1, "type": "PLANNER_RESPONSE", "created_at": stamp(10),
         "tool_calls": [{"name": "run_command", "args": {"toolSummary": "\"plan\"", "CommandLine": "\"git fetch\""}},
                        {"name": "run_command", "args": {"toolSummary": "\"treo\"", "CommandLine": "\"agent_hooks.py -h\""}}]},
        {"step_index": 2, "type": "GENERIC", "created_at": stamp(40),
         "content": f"Created At: {stamp(10)}\nCompleted At: {stamp(40)}\nOK"},
        {"step_index": 3, "type": "GENERIC", "created_at": stamp(42),
         "content": f"Created At: {stamp(40)}\nTool is running as a background task with task id: agy-bg-1"},
        {"step_index": 4, "type": "PLANNER_RESPONSE", "created_at": stamp(50), "tool_calls": []},
        {"step_index": 5, "type": "USER_INPUT", "created_at": stamp(650), "content": "lâu vậy"},
        {"step_index": 6, "type": "PLANNER_RESPONSE", "created_at": stamp(660),
         "tool_calls": [{"name": "ask_question", "args": {"question": "\"chọn?\""}}]},
        {"step_index": 7, "type": "SYSTEM_MESSAGE", "source": "SYSTEM", "created_at": stamp(665),
         "content": 'Task id "agy-bg-1" was canceled with result:\nTool execution was canceled'},
        {"step_index": 8, "type": "GENERIC", "created_at": stamp(780),
         "content": f"Created At: {stamp(660)}\nCompleted At: {stamp(780)}\nChọn A"},
    ]
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "time-sess-1.jsonl"
        path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
        t = session_timeline(path)
        rows = timeline_rows(t)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cmd_timeline(argparse.Namespace(session="time-sess", transcripts=d, rows="2-3", top=2, width=60, harness="claude"))
        out = [" ".join(line.split()) for line in buf.getvalue().splitlines()]
        agy_p = pathlib.Path(d) / "agy-time-1" / ".system_generated" / "logs" / "transcript.jsonl"
        agy_p.parent.mkdir(parents=True)
        agy_p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in agy_steps) + "\n", encoding="utf-8")
        at_agy = agy_timeline(agy_p)
        agy_rows = [tuple(round(v) for v in r[2:6]) for r in timeline_rows(at_agy)]
        abuf = io.StringIO()
        with contextlib.redirect_stdout(abuf):
            arc = cmd_timeline(argparse.Namespace(session="agy-time-1", transcripts=d, rows=None, top=2, width=60, harness="agy"))
        aout = [" ".join(line.split()) for line in abuf.getvalue().splitlines()]
    got = [tuple(round(v) for v in r[2:6]) for r in rows]
    slow = sorted(((round(b - a), behind, what) for a, b, behind, _, what in t["calls"]), reverse=True)
    fails = []
    for ok, name in (
            ([r[6] for r in rows] == ["việc A", "việc B", "lâu vậy", "/compact"] and [x for _, x in t["mid"]] == ["nhớ ghi lại"],
             f"timeline: mỗi lời developer một chặng, lời gõ giữa lượt đứng riêng ({[r[6] for r in rows]}, {t['mid']})"),
            (got == want, f"timeline: (model, lệnh, chờ nền, chờ developer) của mỗi chặng ({got})"),
            (all(round(sum(r[2:6]) - (r[1] - r[0])) == 0 for r in rows), "timeline: bốn cột cộng lại bằng độ dài chặng"),
            (slow == [(490, True, "test"), (245, True, "quét"), (60, False, "tìm"), (60, False, "build"), (30, False, "đọc")],
             f"timeline: lệnh nền dài tới lời báo xong, hộp hỏi không phải lệnh chậm ({slow})"),
            (any(line.startswith("cộng 27.8 1.0 0.0 11.8 15.0") for line in out)
             and [line.split()[0] for line in out[out.index(next(x for x in out if x.startswith("lệnh lâu"))) + 1:]] == ["490", "245"],
             f"timeline: --rows cộng riêng các chặng chọn, --top cắt danh sách lệnh ({out})"),
            (arc == 0 and agy_rows == [(18, 32, 600, 0), (10, 0, 0, 120)] and "Antigravity" in aout[0]
             and any("625" in line and "nền" in line and "treo" in line for line in aout),
             f"timeline Antigravity: tách đúng chờ nền (kể cả lệnh bị huỷ) và ask_question ({arc}, {agy_rows}, {aout})")):
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)
    return fails


def cmd_selftest(args):
    """Tự kiểm bộ phân tích transcript Claude + Antigravity, AGENTS.md plan base, hook-log hỗn hợp và PermissionError."""
    import contextlib
    import io
    import tempfile

    fails = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    read, edit, compact = ("read", "horcrux.md", 1, True), ("edit",), ("compact",)
    for label, events, want in (("đọc rồi mới sửa", [compact, read, edit], (1, 1)),
                                ("sửa rồi mới đọc là đọc muộn", [compact, edit, read], (1, 0)),
                                ("lần đọc của chặng trước không tính cho chặng sau", [compact, read, compact, edit], (1, 0)),
                                ("chặng không sửa file không tính", [compact, read], (0, 0))):
        got = audit({"events": events}, {"horcrux.md"})
        check((got["edited"], got["reread"]) == want, f"đọc lại nền sau compact — {label}: {got['edited']}, {got['reread']}")

    here = AGENT.as_posix()
    whole, part, rule = ("horcrux.md", True), ("horcrux.md", False), ("Rules/workflow/RULE.md", True)
    for label, command, cwd, want in (
            ("đọc sau cd", f"cd {here}; cat horcrux.md", "", [whole]),
            ("theo cwd của phiên", "cat horcrux.md", here, [whole]),
            ("cd tương đối", "cd Agent && cat horcrux.md", AGENT.parent.as_posix(), [whole]),
            ("đọc một đoạn", f"head -20 {here}/horcrux.md", "", [part]),
            ("hai câu đọc, hai file", f"cat {here}/horcrux.md; cat {here}/Rules/workflow/RULE.md", "", [whole, rule]),
            ("tên file ở câu grep", f"cat x.txt; grep NT2 {here}/horcrux.md", "", [])):
        got = shell_reads(command, cwd)
        check(got == want, f"lệnh shell đọc file luật — {label}: {got}")

    law = size(AGENT / "horcrux.md")
    for label, n, want in (("output lớn hơn file", law + 9000, law), ("output bị cắt", 100, 100)):
        got = read_events("shell", [("horcrux.md", True)], None, n)[0][2]
        check(got == want, f"byte của file luật trong output chung — {label}: {got}")

    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        proj = root / "Proj"
        (proj / "Assets" / "Horcrux" / "Agent").mkdir(parents=True)
        (proj / "Library" / "HorcruxVerify").mkdir(parents=True)
        (proj / "AGENTS.md").write_text("# Entry\n" + "x" * 2048, encoding="utf-8")
        (proj / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")

        # 1. Fixture Claude transcript
        c_dir = root / "claude"
        c_dir.mkdir()
        c_path = c_dir / "claude-sess-1.jsonl"
        horcrux_p = str(AGENT / "horcrux.md")
        wf_p = str(AGENT / "Rules" / "workflow" / "RULE.md")
        c_lines = [
            {"type": "custom-title", "customTitle": "Claude test session"},
            {"type": "user", "message": {"role": "user", "content": "Sửa bug jump"}},
            {"type": "assistant", "timestamp": "2026-12-20T10:00:00Z", "message": {
                "id": "m1", "usage": {"input_tokens": 10000, "cache_creation_input_tokens": 0,
                                      "cache_read_input_tokens": 0, "output_tokens": 200},
                "content": [
                    {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": horcrux_p}},
                    {"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": wf_p, "offset": 1, "limit": 20}},
                ]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "H" * 9000},
                {"type": "tool_result", "tool_use_id": "t2", "content": "W" * 500},
            ]}},
            {"type": "assistant", "timestamp": "2026-12-20T10:01:00Z", "message": {
                "id": "m2", "usage": {"input_tokens": 14000, "cache_creation_input_tokens": 0,
                                      "cache_read_input_tokens": 0, "output_tokens": 100},
                "content": [
                    {"type": "tool_use", "id": "t3", "name": "Edit", "input": {"file_path": str(proj / "Assets/A.cs")}},
                    {"type": "tool_use", "id": "t4", "name": "AskUserQuestion", "input": {"question": "A hay B?"}},
                ]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t3", "content": "OK"},
                {"type": "tool_result", "tool_use_id": "t4", "content": "Your questions have been answered: Chọn A"},
            ]}},
            {"type": "system", "subtype": "compact_boundary"},
        ]
        c_path.write_text("\n".join(json.dumps(x) for x in c_lines) + "\n", encoding="utf-8")

        # 2. Fixture Antigravity transcript (compact + sibling transcript_full.jsonl)
        agy_conv = "agy-conv-1234"
        agy_logs = root / "brain" / agy_conv / ".system_generated" / "logs"
        agy_logs.mkdir(parents=True)
        a_path = agy_logs / "transcript.jsonl"
        a_full = agy_logs / "transcript_full.jsonl"
        ext_script = str(root / "tmp_helper.py")
        full_md = "A" * 10240
        a_lines = [
            {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE",
             "created_at": "2026-12-20T13:02:03Z",
             "content": "<USER_REQUEST>\nKiểm tra hệ thống jump\n</USER_REQUEST>\n"
                        "<ADDITIONAL_METADATA>\nThe current local time is: 2026-12-20.\n</ADDITIONAL_METADATA>\n"
                        "<USER_SETTINGS_CHANGE>\nModel changed.\n</USER_SETTINGS_CHANGE>"},
            {"step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
             "created_at": "2026-12-20T13:02:04Z", "input_tokens": 15000, "cache_read_tokens": 0, "output_tokens": 200,
             "tool_calls": [
                 {"name": "read_file", "args": {"Path": json.dumps(horcrux_p)}},
             ]},
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "status": "DONE",
             "created_at": "2026-12-20T13:02:05Z", "content": "A" * 100 + "\n<truncated 10140 bytes>\n",
             "truncated_fields": ["content"]},
            {"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
             "created_at": "2026-12-20T13:02:10Z", "input_tokens": 5000, "cache_read_tokens": 15000, "output_tokens": 150,
             "tool_calls": [
                 {"name": "read_file", "args": {"Path": json.dumps(wf_p), "StartLine": "1", "EndLine": "20"}},
                 {"name": "edit_file", "args": {"Path": json.dumps(str(proj / "Assets/B.cs")), "Target": "\"a\"", "Replacement": "\"b\""}},
                 {"name": "write_file", "args": {"Path": json.dumps(ext_script), "Content": "\"# helper\\nprint(1)\\n\""}},
                 {"name": "run_command", "args": {"CommandLine": "\"python broken.py\""}},
                 {"name": "ask_question", "args": {"questions": "[]"}},
             ]},
            {"step_index": 4, "source": "MODEL", "type": "GENERIC", "status": "DONE", "content": "partial line"},
            {"step_index": 5, "source": "MODEL", "type": "GENERIC", "status": "DONE", "content": "OK"},
            {"step_index": 6, "source": "MODEL", "type": "GENERIC", "status": "DONE", "content": "Created file."},
            {"step_index": 7, "source": "MODEL", "type": "GENERIC", "status": "DONE", "exit_code": 1,
             "content": "Created At: 2026-12-20\nCompleted At: 2026-12-20\nCommand exited with code 1.\n\nCommand output:\nValueError: boom"},
            {"step_index": 8, "source": "MODEL", "type": "GENERIC", "status": "DONE",
             "content": "Created At: 2026-12-20\nCompleted At: 2026-12-20\nThe user answered: Chọn phương án 1a"},
            {"step_index": 9, "source": "SYSTEM", "type": "CHECKPOINT", "status": "DONE",
             "content": "# Resuming from a compaction\n"},
            {"step_index": 10, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE",
             "created_at": "2026-12-20T13:05:00Z",
             "content": "Comments on artifact URI: file:///a.md\n\nSửa dòng 5.\n<USER_REQUEST>\n\n</USER_REQUEST>\n"
                        "<ADDITIONAL_METADATA>\nNow\n</ADDITIONAL_METADATA>"},
        ]
        a_path.write_text("\n".join(json.dumps(x) for x in a_lines) + "\n", encoding="utf-8")
        a_full_lines = [dict(x, content=full_md) if x.get("step_index") == 2 else x for x in a_lines]
        a_full.write_text("\n".join(json.dumps(x) for x in a_full_lines) + "\n", encoding="utf-8")

        # Đăng ký agy-sessions.json
        (proj / "Library" / "HorcruxVerify" / "agy-sessions.json").write_text(
            json.dumps({agy_conv: {"transcript": str(a_path), "root": "", "updated": "2026-12-20T13:02:03"}}),
            encoding="utf-8",
        )

        got = compact_stats([[90, 180, 260, 130, 150, 250, 120], [90, 100, 80], [90]])
        check(got == ([130, 120], [3, 3]), f"compact_stats sai: {got}")

        # Kiểm API mới tồn tại
        check(callable(globals().get("detect_format")), "thiếu detect_format()")
        check(callable(globals().get("parse_agy")), "thiếu parse_agy()")
        check(callable(globals().get("parse_any")), "thiếu parse_any()")

        if callable(globals().get("detect_format")) and callable(globals().get("parse_any")):
            check(detect_format(c_path) == "claude", f"detect_format claude sai: {detect_format(c_path)}")
            check(detect_format(a_path) == "agy", f"detect_format agy sai: {detect_format(a_path)}")

            ci = parse_any(c_path)
            check(any(e[0] == "read" and e[1] == "horcrux.md" and e[3] is True for e in ci["events"]),
                  f"claude full read thiếu: {ci['events']}")
            check(any(e[0] == "read" and e[1] == "Rules/workflow/RULE.md" and e[3] is False for e in ci["events"]),
                  f"claude partial read sai: {ci['events']}")
            check(any(e[0] == "compact" for e in ci["events"]), "claude compact thiếu")

            ai = parse_any(a_path)
            check(ai.get("harness") == "agy", f"parse_agy thiếu harness=agy: {ai}")
            check(ai["first"] == 15000 and ai["peak"] == 20000 and ai["last"] == 20000,
                  f"parse_agy tokens sai: {ai['first']}/{ai['peak']}/{ai['last']}")
            h_reads = [e for e in ai["events"] if e[0] == "read" and e[1] == "horcrux.md"]
            check(len(h_reads) == 1 and h_reads[0][2] == len(full_md) and h_reads[0][3] is True,
                  f"parse_agy full read từ transcript_full.jsonl sai: {h_reads}")
            w_reads = [e for e in ai["events"] if e[0] == "read" and e[1] == "Rules/workflow/RULE.md"]
            check(len(w_reads) == 1 and w_reads[0][3] is False, f"parse_agy partial read sai: {w_reads}")
            check(any(e[0] == "edit" for e in ai["events"]), f"parse_agy edit thiếu: {ai['events']}")
            check(any(e[0] == "compact" for e in ai["events"]), f"parse_agy CHECKPOINT compact thiếu: {ai['events']}")
            check(len(ai["samples"]) == 1, f"parse_agy calibration sample sai: {ai['samples']}")

            # Digest Claude: lời từ chối chỉ mang cờ is_error, kết quả ghi hai lần cùng id
            d_path = root / "digest-claude.jsonl"
            calls = [("d1", "Bash", True, "PreToolUse:Bash hook error: Commit không pathspec lấy cả index"),
                     ("d2", "Write", True, "<tool_use_error>File has not been read yet.</tool_use_error>"),
                     ("d3", "Bash", True, "Exit code 1\nboom failed"),
                     ("d3", "Bash", True, "Exit code 1\nboom failed"),
                     ("d4", "Bash", False, "0 error, 3 hook error cũ trong log"),
                     ("d5", "AskUserQuestion", True, "chưa chọn, làm theo mặc định")]
            d_path.write_text("\n".join(json.dumps(x) for tid, name, bad, text in calls for x in (
                {"type": "assistant", "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "id": tid, "name": name, "input": {}}]}},
                {"type": "user", "message": {"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": tid, "is_error": bad, "content": text}]}})) + "\n",
                encoding="utf-8")
            dbuf = io.StringIO()
            with contextlib.redirect_stdout(dbuf):
                cmd_digest(argparse.Namespace(session=str(d_path), transcripts=None, width=160, show=None, harness="all"))
            dout = dbuf.getvalue()
            check("×1 Bash" in dout and "hook error: Commit không pathspec" in dout, f"digest bỏ sót lệnh bị hook chặn: {dout}")
            check("×1 Write" in dout and ": File has not been read yet.\n" in dout, f"digest bỏ sót tool_use_error hay còn thẻ: {dout}")
            check("×2" not in dout and "exit 1: boom failed" in dout, f"digest đếm đôi kết quả cùng id: {dout}")
            check("lỗi công cụ (3, 3 dấu hiệu" in dout, f"digest tính nhầm kết quả xanh hay câu trả lời hộp hỏi là lỗi: {dout}")
            check("[hỏi] chưa chọn, làm theo mặc định" in dout, f"digest mất câu trả lời hộp hỏi mang is_error: {dout}")

            d_path.write_text(json.dumps({"type": "user", "message": {"role": "user", "content":
                              "<task-notification> việc nền xong"}}) + "\n", encoding="utf-8")
            dbuf = io.StringIO()
            with contextlib.redirect_stdout(dbuf):
                cmd_digest(argparse.Namespace(session=str(d_path), transcripts=None, width=160, show=None, harness="all"))
            check("lời developer (0)" in dbuf.getvalue(), f"digest tính thông báo việc nền là lời developer: {dbuf.getvalue()}")

            # Digest subagent Antigravity: chỉ có trong brain/, không có trong agy-sessions.json
            sub_logs = root / "home" / ".gemini" / "antigravity-cli" / "brain" / "sub-conv-1" / ".system_generated" / "logs"
            sub_logs.mkdir(parents=True)
            (sub_logs / "transcript.jsonl").write_bytes(a_path.read_bytes())
            old_home = {k: os.environ.get(k) for k in ("USERPROFILE", "HOME")}
            os.environ.update({k: str(root / "home") for k in old_home})
            try:
                dbuf = io.StringIO()
                with contextlib.redirect_stdout(dbuf):
                    src = cmd_digest(argparse.Namespace(session="sub-conv-1", transcripts=None, width=160, show=None, harness="all"))
                check(src == 0 and "ValueError: boom" in dbuf.getvalue(), f"digest không tìm ra subagent agy theo id: {dbuf.getvalue()}")
            finally:
                for k, v in old_home.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

            # Digest Antigravity
            buf = io.StringIO()
            old_env = os.environ.get("CLAUDE_PROJECT_DIR")
            os.environ["CLAUDE_PROJECT_DIR"] = str(proj)
            try:
                with contextlib.redirect_stdout(buf):
                    rc = cmd_digest(argparse.Namespace(session=str(a_path), transcripts=None, width=160, show=None, harness="all"))
                out = buf.getvalue()
                check(rc == 0, f"digest agy exit {rc}")

                # Digest Claude: lời developer tách khỏi tin phiên khác; lời gõ giữa lượt vẫn thấy; dòng chép lại không đếm
                d_path = c_dir / "claude-sess-digest.jsonl"
                peer = {"kind": "peer", "name": "phiên khác"}
                boom = {"type": "tool_result", "tool_use_id": "d1", "content": "Exit code 1\nValueError: hỏng"}
                blocked = lambda cmd: {"type": "user", "message": {"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": "d1", "is_error": True,
                     "content": f"PreToolUse:Bash hook error: Không nối pipe (`{cmd}`): che mã thoát"}]}}
                queued = lambda prompt, origin: {"type": "attachment", "attachment": {
                    "type": "queued_command", "prompt": prompt, "origin": origin}}
                d_lines = [
                    {"type": "user", "message": {"role": "user", "content": "Sửa bug jump"}},
                    {"type": "user", "isMeta": True, "origin": peer,
                     "message": {"role": "user", "content": "Another Claude session sent a message: tin-phiên-A"}},
                    {"type": "assistant", "message": {"role": "assistant", "content": [
                        {"type": "tool_use", "id": "d1", "name": "Bash", "input": {"command": "python x.py"}}]}},
                    {"type": "user", "message": {"role": "user", "content": [boom]}},
                    blocked("python a.py | tail"), blocked("grep -n x b.md | head"),
                    {"type": "api-request-blob", "message": {"role": "user", "content": [
                        boom, {"type": "text", "text": "lời-chép-lại"}]}},
                    queued([{"type": "text", "text": "<system-reminder>\nnhắc-của-harness\n</system-reminder>\n\n"
                                                      "làm luôn phần hai"}], {"kind": "human"}),
                    queued("tin-phiên-B", peer),
                    {"type": "user", "message": {"role": "user", "content": "<side-sessions-event>phiên con xong"}},
                ]
                d_path.write_text("\n".join(json.dumps(x) for x in d_lines) + "\n", encoding="utf-8")
                dbuf = io.StringIO()
                with contextlib.redirect_stdout(dbuf):
                    cmd_digest(argparse.Namespace(session=str(d_path), transcripts=None, width=160, show=None, harness="all"))
                dout = dbuf.getvalue()
                said, _, rest = dout.partition("tin của phiên khác")
                check("lời developer (2):" in said and "Sửa bug jump" in said and "làm luôn phần hai" in said,
                      f"digest claude: lời developer sai: {dout}")
                check("nhắc-của-harness" not in dout and "side-sessions-event" not in dout, f"digest claude: lẫn lời harness: {dout}")
                check("tin-phiên-A" in rest and "tin-phiên-B" in rest, f"digest claude: tin phiên khác không vào mục riêng: {dout}")
                check("×1 Bash" in dout and "lời-chép-lại" not in dout, f"digest claude: đọc cả dòng chép lại: {dout}")
                check("×2 Bash" in dout and "Không nối pipe" in dout,
                      f"digest claude: lượt bị hook chặn không đếm, hay không gộp hai lệnh khác nhau: {dout}")

                # grep: tìm lời gọi, lời nói theo chữ; số # mở được bằng digest --show; mục dài báo phần còn lại
                def out_of(command, **given):
                    gbuf = io.StringIO()
                    with contextlib.redirect_stdout(gbuf):
                        code = command(argparse.Namespace(**{**dict(transcripts=str(g_dir), width=160, harness="all", last=5), **given}))
                    return code, gbuf.getvalue()

                g_dir = root / "grep"
                g_dir.mkdir()
                long = "đầu\n" + "x" * SHOW_CHARS + "cuối-mục"
                wrote = {"type": "assistant", "timestamp": "2026-12-25T02:22:49.779Z", "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "g1", "name": "Write", "input": {"file_path": "D:/tmp/khoá-lạ.py", "content": long}}]}}
                g_lines = [
                    {"type": "user", "message": {"role": "user", "content": "<system-reminder>\nkhoá-lạ của harness\n</system-reminder>\nđổi nút"}},
                    {"type": "system", "subtype": "compact_boundary"}, wrote, wrote,
                    {"type": "user", "message": {"role": "user", "content": [
                        {"type": "tool_result", "tool_use_id": "g1", "content": "khoá-lạ trong kết quả"}]}},
                    {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "đã đổi nút"}]}}]
                (g_dir / "phien-mot.jsonl").write_text("\n".join(json.dumps(x) for x in g_lines) + "\n", encoding="utf-8")
                (g_dir / "phien-hai.jsonl").write_text(json.dumps(g_lines[0]) + "\n", encoding="utf-8")
                agy_g = g_dir / "agy-g1" / ".system_generated" / "logs" / "transcript.jsonl"
                agy_g.parent.mkdir(parents=True)
                agy_g.write_text("\n".join(json.dumps(x) for x in [
                    {"step_index": 0, "type": "USER_INPUT", "created_at": "2026-12-25T03:00:00Z",
                     "content": "<USER_REQUEST>đổi nút agy</USER_REQUEST><ADDITIONAL_METADATA>khoá-lạ meta</ADDITIONAL_METADATA>"},
                    {"step_index": 1, "type": "PLANNER_RESPONSE", "created_at": "2026-12-25T03:01:00Z",
                     "response": "đã đổi nút trên agy",
                     "tool_calls": [{"name": "write_file", "args": {"Path": json.dumps("D:/tmp/agy-khoá-lạ.py"), "Content": json.dumps("print(1)")}}]},
                    {"step_index": 2, "type": "GENERIC", "created_at": "2026-12-25T03:01:02Z", "content": "khoá-lạ trong kết quả agy"},
                ]) + "\n", encoding="utf-8")
                code, gout = out_of(cmd_grep, pattern="khoá-lạ", session=None, harness="claude")
                check(code == 0 and gout.startswith("phien-mot #2 2026-12-25T02:22 Write: D:/tmp/khoá-lạ.py") and "1 mục ở 1/2 phiên" in gout,
                      f"grep claude: lấy cả lời harness, kết quả công cụ, lời gọi ghi lại, hay sót đường dẫn file: {gout}")
                code, gout_agy = out_of(cmd_grep, pattern="khoá-lạ", session=None, harness="agy")
                check(code == 0 and gout_agy.startswith("agy-g1 #3 2026-12-25T03:01 write_file: D:/tmp/agy-khoá-lạ.py") and "1 mục ở 1/1 phiên" in gout_agy,
                      f"grep agy: lấy cả metadata/kết quả công cụ hay sót args: {gout_agy}")
                _, agy_shown = out_of(cmd_digest, session="agy-g1", show="3", full=True)
                check("=== #3 tool_use write_file" in agy_shown and "print(1)" in agy_shown,
                      f"grep/digest agy lệch số #: {agy_shown}")
                code, gout = out_of(cmd_grep, pattern="đổi n.t", session=None, harness="all")
                check(code == 0 and "5 mục ở 3/3 phiên" in gout and "#5 " in gout and "agy-g1 #2 " in gout and " assistant: đã đổi nút" in gout,
                      f"grep all: sót lời nói Claude hoặc Antigravity: {gout}")
                code, gout = out_of(cmd_grep, pattern="đổi nút", session="phien-hai")
                check(code == 0 and "1 mục ở 1/1 phiên" in gout, f"grep --session soát cả phiên khác: {gout}")
                check(out_of(cmd_grep, pattern="không-có", session=None)[0] == 1 and out_of(cmd_grep, pattern="(", session=None)[0] == 2,
                      "grep: không khớp phải thoát 1, mẫu hỏng thoát 2")

                # rule: gọi hàm trên mỗi lệnh shell khác nhau, cả của subagent; không đụng công cụ khác
                r_dir = root / "rule"
                (r_dir / "phien-r" / "subagents").mkdir(parents=True)
                (r_dir / "luat.py").write_text(
                    "def bat(c):\n    return 'có rm' if 'rm ' in c else c.startswith('ls')\ndef hong(c):\n    return 1 / ('ls' not in c)\n",
                    encoding="utf-8")
                for r_path, calls in (("phien-r.jsonl", [("Bash", "ls a"), ("Bash", "ls a"), ("Bash", "echo x"), ("Write", "ls w")]),
                                      ("phien-r/subagents/agent-s.jsonl", [("PowerShell", "rm b"), ("Bash", "ls a")])):
                    (r_dir / r_path).write_text("\n".join(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                        {"type": "tool_use", "id": f"{r_path}{i}", "name": tool, "input": {"command": text}}]}})
                        for i, (tool, text) in enumerate(calls)), encoding="utf-8")
                run_rule = lambda name, match="": out_of(cmd_rule, rule=f"{r_dir / 'luat.py'}:{name}", match=match, transcripts=str(r_dir))
                code, rout = run_rule("bat")
                check((code, rout) == (0, "phien-r #1 ls a\nagent-s #1 rm b → có rm\n"
                                       "bat: trúng 2/3 lệnh khác nhau (66.7%) ở 1 phiên, 1 subagent\n"), f"rule: sai lệnh trúng: {code} {rout}")
                code, rout = run_rule("bat", "^rm")
                check(code == 0 and "ls a" not in rout and rout.endswith("trúng 2/3 lệnh khác nhau (66.7%) ở 1 phiên, 1 subagent · khớp --match 1\n"),
                      f"rule --match: phải lọc dòng in, không đổi số trúng: {rout}")
                code, rout = run_rule("hong")
                check(code == 1 and "LỖI ZeroDivisionError" in rout and "trúng 2/3" in rout and "ném lỗi 1" in rout, f"rule: hàm ném lỗi: {code} {rout}")
                check([run_rule("khong_co")[0], run_rule("bat", "(")[0]] == [2, 2], "rule: hàm không có, mẫu hỏng phải thoát 2")
                _, cut = out_of(cmd_digest, session="phien-mot", show="2", full=False)
                _, whole = out_of(cmd_digest, session="phien-mot", show="2", full=True)
                check("cuối-mục" not in cut and f"còn {len(long) - SHOW_CHARS} ký tự" in cut, f"--show cắt mục dài mà không nói: {cut[-80:]}")
                check(whole.endswith("cuối-mục\n\n"), f"--show --full không in hết mục: {whole[-80:]}")
                (g_dir / "phien-ba.jsonl").write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "g2", "name": "SubagentHandback", "input": {"message": "dòng một\n\"dòng\" hai", "n": 2}}]}}),
                    encoding="utf-8")
                _, report = out_of(cmd_digest, session="phien-ba", show="1", full=True)
                check("message: dòng một\n\"dòng\" hai\nn: 2\n" in report, f"--show in báo cáo subagent thành JSON, không chép nguyên văn được: {report[-120:]}")
                check("Kiểm tra hệ thống jump" in out, f"digest agy mất lời user: {out}")
                check("Sửa dòng 5." in out, f"digest agy mất comment artifact trước <USER_REQUEST> rỗng: {out}")
                check("<USER_REQUEST>" not in out and "<ADDITIONAL_METADATA>" not in out and "<USER_SETTINGS_CHANGE>" not in out,
                      f"digest agy chưa bóc tag metadata: {out}")
                check("[hỏi]" in out and "Chọn phương án 1a" in out, f"digest agy thiếu ask_question [hỏi]: {out}")
                check("ValueError: boom" in out and "run_command" in out, f"digest agy thiếu lỗi run_command: {out}")
                check("tmp_helper.py" in out, f"digest agy thiếu script ngoài dự án: {out}")
                check("1 lần compact" in out, f"digest agy thiếu compact count: {out}")
                check("--show <#>" in out, f"digest: bản tóm không chỉ cờ in trọn một mục: {out[-200:]}")

                # Antigravity subagent transcript (không nằm trong danh sách phiên chính): tra trực tiếp brain/<id> + --with-subagents
                sub_brain = root / "brain_sub"
                sub_conv = "sub-browser-9999"
                sub_logs = sub_brain / sub_conv / ".system_generated" / "logs"
                sub_logs.mkdir(parents=True)
                sub_path = sub_logs / "transcript.jsonl"
                sub_lines = [
                    {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE", "content": "Inspect page"},
                    {"step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
                     "tool_calls": [{"name": "webview_browser", "args": {"action": "\"script\""}}]},
                    {"step_index": 2, "source": "MODEL", "type": "GENERIC", "status": "ERROR",
                     "error": "webview_browser script request failed: result exceeds limits", "content": ""},
                ]
                sub_path.write_text("\n".join(json.dumps(x) for x in sub_lines) + "\n", encoding="utf-8")
                sbuf = io.StringIO()
                with contextlib.redirect_stdout(sbuf):
                    src = cmd_digest(argparse.Namespace(session=sub_conv, transcripts=str(sub_brain),
                                                        width=160, show=None, harness="agy", with_subagents=False))
                sout = sbuf.getvalue()
                check(src == 0 and sub_conv in sout and "result exceeds limits" in sout,
                      f"digest subagent trực tiếp qua brain/<id> sai: rc={src} out={sout}")
                # Phiên chính gọi invoke_subagent -> --with-subagents tự quét kèm subagent
                parent_conv = "agy-parent-8888"
                parent_logs = sub_brain / parent_conv / ".system_generated" / "logs"
                parent_logs.mkdir(parents=True)
                parent_path = parent_logs / "transcript.jsonl"
                parent_lines = [
                    {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE", "content": "Run sub"},
                    {"step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
                     "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": "\"browser\""}}]},
                    {"step_index": 2, "source": "MODEL", "type": "GENERIC", "status": "DONE",
                     "content": f'Created subagent: {{"conversationId": "{sub_conv}"}}'},
                ]
                parent_path.write_text("\n".join(json.dumps(x) for x in parent_lines) + "\n", encoding="utf-8")
                wbuf = io.StringIO()
                with contextlib.redirect_stdout(wbuf):
                    wrc = cmd_digest(argparse.Namespace(session=parent_conv, transcripts=str(sub_brain),
                                                        width=160, show=None, harness="agy", with_subagents=True))
                wout = wbuf.getvalue()
                check(wrc == 0 and f"subagent (1): {sub_conv}" in wout and "result exceeds limits" in wout,
                      f"digest --with-subagents không gom lỗi subagent: rc={wrc} out={wout}")

                # Discovery & --harness filter
                try:
                    agy_found = transcript_files(None, proj, 10, harness="agy")
                    all_found = transcript_files(None, proj, 10, harness="all")
                    cl_found = transcript_files(None, proj, 10, harness="claude")
                    check(a_path in agy_found, f"agy-sessions.json không tìm thấy trong harness=agy: {agy_found}")
                    check(a_path in all_found, f"agy-sessions.json không tìm thấy trong harness=all: {all_found}")
                    check(a_path not in cl_found, f"agy-sessions.json bị lẫn vào harness=claude: {cl_found}")
                    ov_found = transcript_files(str(agy_logs), proj, 10, harness="agy")
                    check(ov_found == [a_path], f"override --transcripts trùng transcript_full.jsonl: {ov_found}")
                    brain_found = transcript_files(str(root / "brain"), proj, 10, harness="agy")
                    check(brain_found == [a_path], f"override --transcripts brain/ không tìm thấy transcript: {brain_found}")
                    # agy-sessions.json trỏ transcript_full.jsonl + ANTIGRAVITY_CONVERSATION_ID -> không đếm đôi
                    (proj / "Library" / "HorcruxVerify" / "agy-sessions.json").write_text(
                        json.dumps({agy_conv: {"transcript": str(a_full), "root": "", "updated": "2026-12-20T13:02:03"}}),
                        encoding="utf-8",
                    )
                    old_cid = os.environ.get("ANTIGRAVITY_CONVERSATION_ID")
                    os.environ["ANTIGRAVITY_CONVERSATION_ID"] = agy_conv
                    try:
                        # giả lập cũng có bản trong agy-sessions lẫn cùng session_id
                        dedup_found = agy_transcript_files(proj, 10, extra_paths=[a_path])
                        check(dedup_found == [a_path], f"agy_transcript_files đếm đôi transcript_full + transcript: {dedup_found}")
                    except TypeError as ex:
                        check(False, f"agy_transcript_files chưa dedup theo session_id: {ex}")
                    finally:
                        if old_cid is None:
                            os.environ.pop("ANTIGRAVITY_CONVERSATION_ID", None)
                        else:
                            os.environ["ANTIGRAVITY_CONVERSATION_ID"] = old_cid
                except TypeError as ex:
                    check(False, f"transcript_files chưa nhận harness=: {ex}")

                # cmd_plan không đếm đôi CLAUDE.md bridge @AGENTS.md
                pbuf = io.StringIO()
                with contextlib.redirect_stdout(pbuf):
                    prc = cmd_plan(argparse.Namespace(transcripts=str(c_dir), last=10, harness="all"))
                pout = pbuf.getvalue()
                check(prc == 0, f"cmd_plan exit {prc}")
                check("AGENTS.md" in pout and "CLAUDE.md" not in pout,
                      f"cmd_plan phải dùng AGENTS.md và không đếm đôi @AGENTS.md bridge: {pout.splitlines()[:3]}")
                u_only, s_only = _parse_routing_col("`editor-first` › tra cứu › Gói asset từ ngoài", set(check_agent.RULES))
                check(u_only == [] and len(s_only) == 1 and 200 < _ref_section_bytes(*s_only[0]) <= check_agent.CEIL["section"],
                      f"con trỏ mục tra cứu phải chỉ tính cỡ mục đó: {(u_only, s_only)}")

                # cmd_hooks với hook-log hỗn hợp có/không có trường harness
                hlog = proj / "Library" / "HorcruxVerify" / "hook-log.jsonl"
                now_t = time.strftime("%Y-%m-%dT%H:%M:%S")
                hlog.write_text("\n".join([
                    json.dumps({"t": now_t, "session": "s1", "event": "PreToolUse", "rule": "git-stage-all", "detail": "old"}),
                    json.dumps({"t": now_t, "harness": "antigravity", "session": "a1", "event": "PreToolUse",
                                "rule": "git-stage-all", "detail": "new"}),
                    json.dumps({"t": now_t, "session": f"{ASK_SESSION}7-1", "event": "PreToolUse", "rule": "git-stage-all", "detail": "thử"}),
                ] + [json.dumps({"t": t, "harness": h, "session": "s2", "event": "PreToolUse", "rule": "check-pipe",
                                 "detail": detail})
                     for t, h, detail in ((now_t, "claude", "python check_agent.py all | tail -1"),
                                          (now_t, "antigravity", "python check_agent.py all | tail -1"),
                                          (now_t, "claude", "grep -c selftest check_agent.py | head -1"),
                                          ("2000-01-01T00:00:00", "claude", "python check_agent.py all | tail -1"))]
                ) + "\n", encoding="utf-8")
                hbuf = io.StringIO()
                with contextlib.redirect_stdout(hbuf):
                    hrc = cmd_hooks(argparse.Namespace(days=30, harness="all"))
                hout = hbuf.getvalue()
                check(hrc == 0 and re.search(r"^git-stage-all +2 +2 ", hout, re.M), f"cmd_hooks hỗn hợp sai, hay đếm cả phiên hook-ask: {hout}")

                # hooks --replay: mỗi lần chặn đã ghi đi lại qua bản luật hiện tại; dòng ngoài --days, harness khác
                # và luật khác không tính; luật không chạy lại được thì báo, mã thoát 2
                for harness, rule, want_rc, want in (
                        ("all", "check-pipe", 0, ["check-pipe · 30 ngày qua: 3 lần chặn · bản luật hiện tại còn chặn 2 · "
                                                  "thôi chặn 1", "còn chặn:", "2× python check_agent.py all | tail -1",
                                                  "thôi chặn:", "1× grep -c selftest check_agent.py | head -1"]),
                        ("agy", "check-pipe", 0, ["check-pipe · 30 ngày qua: 1 lần chặn · bản luật hiện tại còn chặn 1 · "
                                                  "thôi chặn 0", "còn chặn:", "1× python check_agent.py all | tail -1"]),
                        ("all", "git-stage-all", 2, ["--replay git-stage-all: không chạy lại được. Luật chạy lại được: "
                                                     "check-pipe (luật khác ghi detail đã cắt hay chỉ một phần lệnh, "
                                                     "chạy lại ra số sai)"])):
                    rbuf = io.StringIO()
                    with contextlib.redirect_stdout(rbuf):
                        rrc = cmd_hooks(argparse.Namespace(days=30, harness=harness, replay=rule))
                    got = [line.strip() for line in rbuf.getvalue().splitlines()]
                    check((rrc, got) == (want_rc, want), f"hooks --replay {rule} ({harness}) sai: {(rrc, got)}")

                # Resilience: calibrate() gặp file không đọc được (PermissionError) không crash
                class _BadPath:
                    def open(self, *a, **kw):
                        raise PermissionError("sandbox blocked")
                    @property
                    def name(self):
                        return "blocked.jsonl"
                try:
                    ratio, n = calibrate([_BadPath()])
                    check(ratio == DEFAULT_RATIO and n == 0, f"calibrate PermissionError trả sai: {(ratio, n)}")
                    picked = _pick_digest_transcript([_BadPath(), a_path])
                    check(picked == a_path, f"_pick_digest_transcript không bỏ qua file bị sandbox chặn: {picked}")
                except PermissionError as ex:
                    check(False, f"calibrate/digest crash trên PermissionError: {ex}")
            finally:
                if old_env is None:
                    os.environ.pop("CLAUDE_PROJECT_DIR", None)
                else:
                    os.environ["CLAUDE_PROJECT_DIR"] = old_env

    # error_of: kết quả JSON `"success": false` — lời lỗi ở khoá nào cũng đọc được, không lời nào vẫn là lỗi
    for shape, want in (({"success": False, "message": "pipe cũ\nGọi lại danh sách"}, "pipe cũ"),
                        ({"success": False, "error": "hết giờ", "message": "phụ"}, "hết giờ"),
                        ({"success": False, "diagnostics": [{"severity": "error", "message": "CS0103: tên lạ"}]},
                         "CS0103: tên lạ"),
                        ({"success": False}, "success: false"),
                        ({"success": False, "message": "", "diagnostics": [{"severity": "error", "message": ""}]},
                         "success: false"),
                        ({"success": True, "message": "xong"}, None)):
        try:
            got = error_of(json.dumps(shape, ensure_ascii=False))
        except IndexError as ex:
            got = f"ném {type(ex).__name__}"
        check(got == want, f"error_of {shape}: {got!r}, mong {want!r}")

    fails += selftest_hook_stretches()
    fails += selftest_hook_rows()
    fails += selftest_background()
    fails += selftest_shell_time()
    fails += selftest_hook_time()
    fails += selftest_hook_ask()
    fails += selftest_commit()
    fails += selftest_timeline()
    if fails:
        for f in fails:
            print("SAI:", f)
        return 1
    print("selftest: OK")
    return 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "sessions", "files", "split"):
        p = sub.add_parser(name)
        p.add_argument("--last", type=int, default=10)
        p.add_argument("--transcripts")
        p.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    ph = sub.add_parser("hooks")
    ph.add_argument("--days", type=int, default=30)
    ph.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    one_rule = ph.add_mutually_exclusive_group()
    one_rule.add_argument("--replay", metavar="LUẬT", help="chạy lại detail của các lần luật này chặn qua bản luật hiện tại")
    one_rule.add_argument("--rows", metavar="LUẬT", help="in từng dòng log của luật này thay cho bảng đếm")
    ph.add_argument("--since", metavar="MỐC", help="YYYY-MM-DD[THH:MM:SS]: in hai bảng, lần chặn trước mốc và từ mốc")
    ph.add_argument("--width", type=int, default=160, help="số ký tự `detail` mỗi dòng của --rows")
    p = sub.add_parser("background")
    p.add_argument("--last", type=int, default=10)
    p.add_argument("--transcripts")
    p.add_argument("--width", type=int, default=100)
    p = sub.add_parser("shell-time")
    p.add_argument("--last", type=int, default=10)
    p.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    p.add_argument("--transcripts")
    p.add_argument("--check", metavar="regex", help="mẫu nhận lệnh kiểm của dự án; mặc định các công cụ kiểm của bộ Agent")
    p.add_argument("--long", type=int, default=0, metavar="N", help="in N lệnh dài nhất của mỗi loại, để đọc ca")
    p.add_argument("--width", type=int, default=160)
    p = sub.add_parser("hook-time")
    p.add_argument("--runs", type=int, default=10)
    p.add_argument("--settings", help="mặc định .claude/settings.json của dự án")
    p = sub.add_parser("hook-ask")
    p.add_argument("calls", metavar="file.jsonl", help='mỗi dòng một lời gọi {"tool_name": …, "tool_input": {…}}, có thể kèm "cwd"')
    p.add_argument("--settings", help="mặc định .claude/settings.json của dự án")
    p = sub.add_parser("digest")
    p.add_argument("--session", help="id phiên (đầu tên file) hay đường dẫn .jsonl; mặc định phiên ghi gần nhất")
    p.add_argument("--transcripts")
    p.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    p.add_argument("--width", type=int, default=160)
    p.add_argument("--show", help="số # trong bản tóm, cách bằng dấu phẩy: in trọn mục đó (lời, lệnh, script, kết quả)")
    p.add_argument("--full", action="store_true", help=f"--show in hết mục dài hơn {SHOW_CHARS} ký tự")
    p.add_argument("--with-subagents", action="store_true", help="Antigravity: tự quét kèm các subagent được gọi trong phiên")
    p = sub.add_parser("grep")
    p.add_argument("pattern", metavar="regex")
    p.add_argument("--session", help="chỉ một phiên: id (đầu tên file) hay đường dẫn .jsonl, kể cả file của subagent")
    p.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    p.add_argument("--last", type=int, default=20)
    p.add_argument("--width", type=int, default=160)
    p.add_argument("--transcripts")
    p = sub.add_parser("rule")
    p.add_argument("rule", metavar="script.py:hàm")
    p.add_argument("--match", default="", metavar="regex", help="chỉ in lệnh trúng có chữ khớp mẫu")
    p.add_argument("--last", type=int, default=20)
    p.add_argument("--width", type=int, default=160)
    p.add_argument("--transcripts")
    p = sub.add_parser("commit")
    p.add_argument("rev", metavar="hash")
    p.add_argument("--repo", help="thư mục git chứa commit; mặc định dự án này")
    p.add_argument("--transcripts")
    p.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    p = sub.add_parser("timeline")
    p.add_argument("--session", help="id phiên (đầu tên file/conversationId) hay đường dẫn .jsonl; mặc định phiên ghi gần nhất")
    p.add_argument("--harness", choices=("claude", "agy", "all"), default="all")
    p.add_argument("--transcripts")
    p.add_argument("--rows", help="chỉ các chặng này, vd. 7-10; cộng và lệnh lâu nhất cũng tính trong đó")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--width", type=int, default=110)
    sub.add_parser("selftest")
    args = ap.parse_args()
    return {"plan": cmd_plan, "sessions": cmd_sessions, "files": cmd_files, "split": cmd_split, "hooks": cmd_hooks,
            "background": cmd_background, "shell-time": cmd_shell_time, "hook-time": cmd_hook_time, "hook-ask": cmd_hook_ask, "digest": cmd_digest,
            "grep": cmd_grep, "rule": cmd_rule, "commit": cmd_commit, "timeline": cmd_timeline,
            "selftest": cmd_selftest}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
