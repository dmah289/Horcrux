"""Đo ngữ cảnh bộ Agent/ nạp cho agent: theo bảng chỉ dẫn (lý thuyết) và theo transcript Claude Code (thực đọc).

    python -X utf8 -I context_audit.py plan
    python -X utf8 -I context_audit.py sessions [--last N] [--transcripts <dir>]
    python -X utf8 -I context_audit.py files    [--last N] [--transcripts <dir>]
    python -X utf8 -I context_audit.py split    [--last N] [--transcripts <dir>]
    python -X utf8 -I context_audit.py hooks    [--days N]
    python -X utf8 -I context_audit.py digest   [--session <id | file.jsonl>] [--width 160] [--show <#,#>]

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
hooks     số lần hook chặn theo luật, từ `Library/HorcruxVerify/hook-log.jsonl` (`agent_hooks.py` ghi).
digest    một phiên (mặc định phiên ghi gần nhất, kể cả phần trước compact) cho bước quét cuối chat (`workflow` › Bàn
          giao): lời developer, kể cả lựa chọn bấm trong hộp hỏi (dòng `[hỏi]`) · lỗi công cụ gộp theo dấu hiệu, lặp
          trước (ứng viên memory) · script viết ngoài dự án, heredoc trong lệnh shell từ 8 dòng, `eval_file` (ứng viên
          công cụ). Bản tóm cắt theo `--width`; `--show` in trọn những mục `#` cần đọc kỹ, thay vì viết script tạm lục
          transcript. Phiên mở từ phiên này (side session) có transcript riêng: gọi lại với `--session` của nó.

Token = byte ÷ tỉ lệ byte/token đo trên chính transcript: lượt chỉ đọc một file .md ≥ 8 KB, lấy phần context tăng ở lượt
sau so với byte kết quả. Dưới 3 mẫu thì dùng 2.3 (tài liệu tiếng Việt của Horcrux, 2026-11). Ước lượng, lệch cỡ ±10%.
Transcript: `~/.claude/projects/<đường dẫn dự án, ký tự ngoài chữ-số thành '-'>/<phiên>.jsonl`, subagent ở
`<phiên>/subagents/`. Gốc dự án: `CLAUDE_PROJECT_DIR`, không có thì tính từ chỗ đặt Agent/.
"""
import argparse
import collections
import importlib.util
import json
import os
import pathlib
import re
import statistics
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
SHELL_PATH = re.compile(r"((?:Agent/)(?:horcrux\.md|(?:Rules|Skills)/[\w-]+/[\w-]+\.md|Memory/[\w-]+\.md)"
                        r"|docs/agent-memory/[\w-]+\.md)")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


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


def key_path(key, project):
    return project / "docs" / "agent-memory" / key[12:] if key.startswith("proj:") else AGENT / key


def file_key(f, project):
    return key_of(f.resolve().as_posix())


def tok(nbytes, ratio):
    return f"{nbytes / ratio / 1000:.1f}k tok"


def kb(nbytes):
    return f"{nbytes / 1024:.1f} KB"


# ---------- plan: theo bảng chỉ dẫn ----------

def routing_rows():
    text = (AGENT / "horcrux.md").read_text(encoding="utf-8")
    block = text.split("## Bảng chỉ dẫn", 1)[1].split("\n## ", 1)[0]
    known = set(check_agent.RULES) | set(check_agent.SKILLS)
    for line in block.splitlines():
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) != 3 or cols[0] in ("Loại việc", "---") or set(cols[0]) <= set("-"):
            continue
        names = lambda col: [n for n in re.findall(r"`([a-z-]+)`", col) if n in known]
        yield cols[0], names(cols[1]), names(cols[2])


def cmd_plan(args):
    project = project_dir()
    ratio = calibrate(transcript_files(args.transcripts, project, 30))[0]
    base = base_files(project)
    claude_md = project / "CLAUDE.md"
    nb = sum(size(f) for f in base) + size(claude_md)
    print(f"tỉ lệ {ratio:.2f} byte/token")
    print(f"nền {kb(nb)} ≈ {tok(nb, ratio)}: CLAUDE.md {kb(size(claude_md))} · " +
          " · ".join(f"{file_key(f, project)} {kb(size(f))}" for f in base))
    print(f"\n{'loại việc':52} {'bắt buộc':>22} {'chạm hết':>22}")
    seen_base = {f.resolve() for f in base}
    rows = list(routing_rows())
    # Việc tạo, sửa có điều đáng ghi thì cuối việc đọc thêm hàng "Ghi bài học": tính vào cột chạm hết.
    lesson = next((m for t, m, _ in rows if t.startswith("Ghi bài học")), [])
    for task, must, extra in rows:
        if must == check_agent.WORK:
            continue
        if not task.startswith("Hỏi, đọc"):
            must, extra = check_agent.WORK + must, extra + lesson
        def load(names):
            fs = {f.resolve() for n in names for f in unit_files(n, project) if f.exists()} - seen_base
            return sum(size(f) for f in fs)
        m, e = nb + load(must), nb + load(must + extra)
        label = task if len(task) <= 50 else task[:49] + "…"
        print(f"{label:52} {kb(m):>9} ≈{tok(m, ratio):>11} {kb(e):>9} ≈{tok(e, ratio):>11}")
    return 0


# ---------- transcript ----------

def transcript_dir(project):
    return pathlib.Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project.resolve()))


def transcript_files(override, project, last):
    d = pathlib.Path(override) if override else transcript_dir(project)
    files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:last]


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
                    elif name in ("Bash", "PowerShell") and SHELL_READ.search(ti.get("command", "")):
                        keys = [k for k in (key_of(f"/{AGENT.parent.name}/{p}" if p.startswith("Agent/") else "/" + p)
                                            for p in SHELL_PATH.findall(ti.get("command", "")))
                                if k and (k.startswith("proj:") or (AGENT / k).exists())]
                        if keys:
                            pending[c["id"]] = ("shell", keys, True, "")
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
        n = results.get(tid, 0)
        for key in (k if what == "shell" else [k]):
            if key:
                events.append(("read", key, n // (len(k) if what == "shell" else 1), whole))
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
            "ctx": [total_in(m["usage"]) for m in msgs if total_in(m["usage"])]}


def calibrate(files):
    samples = []
    for f in files:
        samples += parse(f)["samples"]
    return (statistics.median(samples) if len(samples) >= 3 else DEFAULT_RATIO), len(samples)


def subagent_reads(session):
    total = 0
    for f in (session.with_suffix("") / "subagents").glob("*.jsonl"):
        total += sum(e[2] for e in parse(f)["events"] if e[0] == "read")
    return total


def audit(info, base_keys):
    reads = [e for e in info["events"] if e[0] == "read"]
    first_edit = next((i for i, e in enumerate(info["events"]) if e[0] == "edit"), len(info["events"]))
    before = {e[1] for e in info["events"][:first_edit] if e[0] == "read" and e[3]}
    compacts = [i for i, e in enumerate(info["events"]) if e[0] == "compact"]
    reread = 0
    for i in compacts:
        after = {e[1] for e in info["events"][i + 1:] if e[0] == "read" and e[3]}
        reread += base_keys <= after
    return {"bytes": sum(e[2] for e in reads), "files": {e[1] for e in reads},
            "missing": sorted(base_keys - before) if first_edit < len(info["events"]) else None,
            "compacts": len(compacts), "reread": reread}


def cmd_sessions(args):
    project = project_dir()
    files = transcript_files(args.transcripts, project, args.last)
    if not files:
        print("không có transcript ở", transcript_dir(project))
        return 1
    ratio, n = calibrate(files)
    base_keys = {file_key(f, project) for f in base_files(project)}
    print(f"tỉ lệ {ratio:.2f} byte/token ({n} mẫu{'' if n >= 3 else ', dùng mặc định'}) · nền: {len(base_keys)} file")
    for f in files:
        info = parse(f)
        a = audit(info, base_keys)
        sub = subagent_reads(f)
        title = (info["title"] or f.stem[:8])[:40]
        share = (f" / context sàn {info['first'] / 1000:.0f}k · cuối {info['last'] / 1000:.0f}k · đỉnh {info['peak'] / 1000:.0f}k"
                 if info["peak"] else "")
        if a["missing"] is None:
            base = "không sửa file"
        else:
            base = ("nền đủ" if not a["missing"] else "chưa đọc nền" if len(a["missing"]) == len(base_keys)
                    else "thiếu " + ", ".join(a["missing"]))
            base += " trước lần sửa đầu"
        comp = f" · compact {a['compacts']}, đọc lại nền {a['reread']}" if a["compacts"] else ""
        subs = f" · subagent tự đọc {kb(sub)}" if sub else ""
        print(f"{info['date']}  {title:40}  {kb(a['bytes']):>9} ≈{tok(a['bytes'], ratio)}{share} "
              f"({len(a['files'])} file) · {base}{comp}{subs}")
    return 0


def cmd_files(args):
    project = project_dir()
    files = transcript_files(args.transcripts, project, args.last)
    sessions, total = collections.Counter(), collections.Counter()
    for f in files:
        for e in parse(f)["events"]:
            if e[0] == "read":
                total[e[1]] += e[2]
        sessions.update({e[1] for e in parse(f)["events"] if e[0] == "read"})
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


def cmd_split(args):
    project = project_dir()
    sessions = [c for c in (parse(f)["ctx"] for f in transcript_files(args.transcripts, project, args.last)) if len(c) > 1]
    if not sessions:
        print("không có transcript ở", transcript_dir(project))
        return 1
    real = sum(map(sum, sessions))
    floor = statistics.median(c[0] for c in sessions)
    high = sum(x for c in sessions for x in c if x > 150_000)
    print(f"{len(sessions)} phiên · {sum(map(len, sessions))} lượt · {real / 1e6:.0f}M token context · "
          f"{100 * high / real:.0f}% ở lượt trên 150k · sàn trung vị {floor / 1000:.0f}k")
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


def cmd_hooks(args):
    log = project_dir() / "Library" / "HorcruxVerify" / "hook-log.jsonl"
    if not log.exists():
        print("chưa có", log)
        return 0
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - args.days * 86400))
    count, sessions, last = collections.Counter(), collections.defaultdict(set), {}
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("t", "") < since:
            continue
        count[e["rule"]] += 1
        sessions[e["rule"]].add(e.get("session"))
        last[e["rule"]] = e
    print(f"{args.days} ngày qua")
    print(f"{'luật':22} {'lần':>5} {'phiên':>6}  lần cuối")
    for rule, n in count.most_common():
        print(f"{rule:22} {n:>5} {len(sessions[rule]):>6}  {last[rule]['t']} {last[rule].get('detail', '')[:60]}")
    return 0


# ---------- digest: nguyên liệu cho bước quét cuối chat ----------

EXIT_CODE = re.compile(r"^Exit code (\d+)")
PY_RAISED = re.compile(r"^(?:[\w.]+\.)?\w*(?:Error|Exception|Interrupt)\b:?")
ERROR_WORD = re.compile(r"error|exception|fail|not found|no such|cannot|denied|traceback", re.I)
NOT_SPEECH = ("<system-reminder>", "<local-command", "<command-", "Caveat:", "Base directory for this skill",
              "Tool loaded.", "This session is being continued")
HEREDOC = re.compile(r"""(?:\bcat\s*>\s*["']?(?P<file>[^"'\s]+)["']?\s*)?<<-?\s*["']?\w+["']?[^\n]*\n(?P<body>.*)""", re.S)
# lời harness bọc quanh câu trả lời của hộp hỏi
ANSWER_WRAP = re.compile(r"^\s*(?:Your questions have been answered|The user answered):\s*"
                         r"|\s*(?:You can now continue|Read the answers carefully).*$", re.S)
HEREDOC_LINES = 8  # dưới mức này là lệnh nhỏ gõ tại chỗ, không phải script đáng thành công cụ
SHOW_CHARS = 4000  # một mục --show: đủ một lời developer dài hay một script tạm, không đổ cả log
NOISE = [(re.compile(r"[A-Za-z]:[\\/][^\s'\"]*|/[\w.~-]+(?:/[\w.~%-]+)+"), "<path>"),
         (re.compile(r"\b[0-9a-f]{8,}\b"), "<hex>"),
         (re.compile(r"\d+(?:\.\d+)?"), "#")]


def error_of(text):
    """Dòng lỗi của một kết quả công cụ, hoặc None khi kết quả không phải lỗi. Ba dạng: `Exit code N` (N khác 0) của shell,
    JSON `"success": false` của MCP, traceback Python in ra giữa output thành công."""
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
            return (diag[0] if diag else str(o.get("errorDetails") or o.get("error") or "")).splitlines()[0]
    if "Traceback (most recent call last)" in s:
        raised = [ln.strip() for ln in s.splitlines() if PY_RAISED.match(ln)]
        return raised[-1] if raised else None
    return None


def signature(line):
    for pattern, repl in NOISE:
        line = pattern.sub(repl, line)
    return line[:160]


def cmd_digest(args):
    """Một phiên → lời developer, lỗi công cụ gộp theo dấu hiệu, script tạm đã viết hay chạy. Đọc để chưng cất
    (`workflow` › Bàn giao): lỗi lặp là ứng viên memory, script tạm là ứng viên công cụ, lời developer là thứ đã chốt hay sửa."""
    project = project_dir()
    if args.session and os.path.isfile(args.session):
        path = pathlib.Path(args.session)
    else:
        files = transcript_files(args.transcripts, project, 200)
        path = next((f for f in files if not args.session or f.stem.startswith(args.session)), None)
        if path is None:
            print("không thấy transcript")
            return 1
    names, users, errors, scripts, compacts, idx = {}, [], {}, [], 0, 0
    show = {int(x) for x in args.show.split(",")} if args.show else set()
    shown = []
    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") == "system" and o.get("subtype") == "compact_boundary":
            compacts += 1
        msg = o.get("message") or {}
        content = msg.get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for c in content if isinstance(content, list) else []:
            if not isinstance(c, dict):
                continue
            idx += 1
            kind = c.get("type")
            if idx in show:
                inp = c.get("input") or {}
                body = c.get("text") or inp.get("command") or inp.get("content") or (
                    result_text(c) if kind == "tool_result" else json.dumps(inp, ensure_ascii=False))
                shown.append((idx, kind, c.get("name", ""), body))
            if kind == "text" and msg.get("role") == "user" and not o.get("isMeta"):
                text = c["text"].strip()
                text = " ".join(text.split())
                if text and not text.startswith(NOT_SPEECH) and text not in (u for _, u in users):
                    users.append((idx, text))
            elif kind == "tool_use":
                names[c.get("id")] = c.get("name", "?")
                inp = c.get("input") or {}
                target = inp.get("file_path") or inp.get("file") or ""
                if c.get("name") == "Write" and target and not str(pathlib.Path(target)).startswith(str(project)):
                    first = (inp.get("content") or "").lstrip().splitlines()[:1]
                    scripts.append((idx, "Write", target, first[0] if first else ""))
                elif "eval_file" in c.get("name", ""):
                    scripts.append((idx, "eval_file", target, ""))
                elif c.get("name") in ("Bash", "PowerShell"):
                    m = HEREDOC.search(inp.get("command", ""))
                    body = [ln for ln in (m["body"].splitlines() if m else []) if ln.strip()]
                    if len(body) >= HEREDOC_LINES:
                        scripts.append((idx, "heredoc", m["file"] or f"(chạy thẳng) {body[0].strip()[:60]}", body[0].strip()))
            elif kind == "tool_result":
                result = result_text(c)
                err = error_of(result)
                # Lựa chọn developer bấm trong hộp hỏi là lời chốt như lời gõ, nhưng nằm trong kết quả công cụ.
                if names.get(c.get("tool_use_id")) == "AskUserQuestion" and err is None:
                    answer = "[hỏi] " + " ".join(ANSWER_WRAP.sub("", result).split())
                    if answer not in (u for _, u in users):
                        users.append((idx, answer))
                if err is not None:
                    key = (names.get(c.get("tool_use_id"), "?"), signature(err))
                    hit = errors.setdefault(key, [0, idx, err])
                    hit[0] += 1
    if show:
        for i, kind, name, body in shown:
            print(f"=== #{i} {kind} {name}\n{body[:SHOW_CHARS]}\n")
        return 0
    print(f"phiên {path.stem} · {compacts} lần compact")
    print(f"\nlời developer ({len(users)}):")
    for i, text in users:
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
    return 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "sessions", "files", "split"):
        p = sub.add_parser(name)
        p.add_argument("--last", type=int, default=10)
        p.add_argument("--transcripts")
    sub.add_parser("hooks").add_argument("--days", type=int, default=30)
    p = sub.add_parser("digest")
    p.add_argument("--session", help="id phiên (đầu tên file) hay đường dẫn .jsonl; mặc định phiên ghi gần nhất")
    p.add_argument("--transcripts")
    p.add_argument("--width", type=int, default=160)
    p.add_argument("--show", help="số # trong bản tóm, cách bằng dấu phẩy: in trọn mục đó (lời, lệnh, script, kết quả)")
    args = ap.parse_args()
    return {"plan": cmd_plan, "sessions": cmd_sessions, "files": cmd_files, "split": cmd_split, "hooks": cmd_hooks,
            "digest": cmd_digest}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
