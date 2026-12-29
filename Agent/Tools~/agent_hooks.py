"""Hook Claude Code và Google Antigravity (App + CLI) canh luật của bộ Agent/ bằng máy, và lệnh cài vào dự án.

    python -X utf8 -I agent_hooks.py install [--check] [--extension <Agent/ của phần mở rộng>]
    python -X utf8 -I agent_hooks.py selftest

`install` đưa dự án về khớp Horcrux cho cả hai harness: file mồi `.claude/skills/<việc>/SKILL.md` và
`.agents/skills/<việc>/SKILL.md`, hook trong `.claude/settings.json` và `.agents/hooks.json` (giữ hook khác),
sổ phần mở rộng `.horcrux.json` (tự chuyển từ `.claude/horcrux.json`), và file rule riêng
`.agents/rules/horcrux-ext-<slug>.md` (và `-repo.md` nếu phần mở rộng có `AGENTS.md` riêng) cho mỗi phần mở rộng. `--check` in phần lệch (mã thoát 1 khi `lệch > 0`) và
cảnh báo thủ công (`AGENTS.md`, `CLAUDE.md`, xung đột graphify — không đổi mã thoát).

Không tham số thì là hook: đọc JSON trên stdin, tự nhận harness (Claude snake_case hay Antigravity camelCase protojson),
chuẩn hoá rồi rẽ theo sự kiện (`SessionStart`, `PreToolUse`, `PostToolUse`, `PostInvocation`, `Stop`). Trên Antigravity,
cảnh báo không chặn sau tool (`eol-churn`, `editor-setting`, `graphify-nudge`) ghi vào hàng đợi `pending-notices/` để `PostInvocation`
tiêm `systemMessage` mà giữ nguyên output gốc của tool. Hook hỏng (ngoại lệ) thì fail-open để không chặn việc.

Đối chứng (`docs/Editor/MutateCheck.md` › Bộ ca của `Agent/`): `agent_hooks_cases.json` bỏ từng bước của `check-pipe`,
`hand-replace` (biến gán trong lệnh, biến môi trường đứng trước `python`, đường dẫn tạm/scratchpad), `eol-churn` trước
`git add`/`stage`/`commit` và `partial_commit.py commit`, `install-drift` khi commit dự án chủ, `graphify-nudge` lọc tài
liệu và giới hạn mỗi chặng, luật git, chọn lệnh kiểm theo pathspec, mốc dừng lượt, chặn sửa file khi chưa đọc lại nền sau
compact, lời nhắc shell lúc mở phiên và sau compact.
"""
import difflib
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

TOOLS = pathlib.Path(__file__).resolve().parent
AGENT = TOOLS.parent

# -I bỏ thư mục script khỏi sys.path: nạp check_agent theo đường dẫn để dấu developer-only chỉ định nghĩa một nơi.
# Không ghi __pycache__ cạnh tool trong repo.
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("check_agent", TOOLS / "check_agent.py")
check_agent = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_agent)


def detect_harness(raw):
    if "hookEventName" in raw or "toolCall" in raw or "conversationId" in raw:
        return "antigravity"
    return "claude"


def is_unity_mcp(tool):
    t = (tool or "").lower()
    return (t.startswith("mcp__") or t.startswith("mcp_")) and "unity" in t


def _resolve_hook_path(raw_path, cwd):
    """Giải đường dẫn tương đối theo `ev['cwd']` (Antigravity chạy hook với CWD `.agents/`, không phải gốc dự án)."""
    p = str(raw_path or "")
    if not p:
        return ""
    pp = pathlib.Path(p)
    if pp.is_absolute():
        return p
    base = pathlib.Path(cwd) if cwd else pathlib.Path.cwd()
    return str(base / pp)


def normalize_event(raw):
    """Chuẩn hoá payload hook của Claude Code và Antigravity về cùng một cấu trúc nội bộ."""
    harness = detect_harness(raw)
    if harness == "antigravity":
        tc = raw.get("toolCall") or {}
        raw_tool = tc.get("name") or ""
        args = tc.get("args") or {}
        if raw_tool == "run_command":
            tool_kind = "shell"
        elif raw_tool == "edit_file":
            tool_kind = "edit"
        elif raw_tool == "write_file":
            tool_kind = "write"
        elif raw_tool in ("grep_search", "find_by_name"):
            tool_kind = "search"
        elif raw_tool == "call_mcp_tool" and "unity" in f"{args.get('ServerName', '')} {args.get('ToolName', '')}".lower():
            tool_kind = "unity_mcp"
        elif is_unity_mcp(raw_tool):
            tool_kind = "unity_mcp"
        else:
            tool_kind = "other"
        mcp_label = f"{args.get('ServerName', '')}/{args.get('ToolName', '')}" if raw_tool == "call_mcp_tool" else raw_tool
        raw_edits = args.get("Edits") or ([args] if "Target" in args else [])
        edit_ops = [{"old": str(e.get("Target") or ""), "new": str(e.get("Replacement") or ""), "all": True}
                    for e in raw_edits if isinstance(e, dict)]
        sid = raw.get("conversationId") or "unknown"
        root_sid = raw.get("rootConversationId") or ""
        cwd = raw.get("cwd") or os.getcwd()
        return {
            "_norm": True, "harness": "antigravity", "event": raw.get("hookEventName") or "",
            "session_id": sid, "root_session_id": root_sid, "is_subagent": bool(root_sid and root_sid != sid),
            "cwd": cwd, "workspace_paths": raw.get("workspacePaths") or [],
            "transcript_path": raw.get("transcriptPath") or "", "source": "",
            "stop_active": bool(raw.get("continuationActive")), "termination_reason": raw.get("terminationReason") or "",
            "tool_kind": tool_kind, "raw_tool": raw_tool, "mcp_label": mcp_label, "tool_id": tc.get("id") or "",
            "tool_args": args, "shell_command": args.get("CommandLine") or "", "file_path": _resolve_hook_path(args.get("Path"), cwd),
            "edit_ops": edit_ops, "write_content": args.get("Content") or "", "write_append": bool(args.get("Append")),
        }
    raw_tool = raw.get("tool_name") or ""
    ti = raw.get("tool_input") or {}
    if raw_tool in ("Bash", "PowerShell"):
        tool_kind = "shell"
    elif raw_tool in ("Edit", "MultiEdit"):
        tool_kind = "edit"
    elif raw_tool == "Write":
        tool_kind = "write"
    elif is_unity_mcp(raw_tool):
        tool_kind = "unity_mcp"
    else:
        tool_kind = "other"
    raw_edits = ti.get("edits") or [ti]
    edit_ops = [{"old": str(e.get("old_string") or ""), "new": str(e.get("new_string") or ""), "all": bool(e.get("replace_all"))}
                for e in raw_edits if isinstance(e, dict)]
    cwd = raw.get("cwd") or os.getcwd()
    return {
        "_norm": True, "harness": "claude", "event": raw.get("hook_event_name") or "",
        "session_id": raw.get("session_id") or "unknown", "root_session_id": "", "is_subagent": bool(raw.get("agent_id")),
        "cwd": cwd, "workspace_paths": [],
        "transcript_path": raw.get("transcript_path") or "", "source": raw.get("source") or "",
        "stop_active": bool(raw.get("stop_hook_active")), "termination_reason": "",
        "tool_kind": tool_kind, "raw_tool": raw_tool, "mcp_label": raw_tool, "tool_id": raw.get("tool_use_id") or "",
        "shell_command": ti.get("command") or "", "file_path": _resolve_hook_path(ti.get("file_path"), cwd),
        "edit_ops": edit_ops, "write_content": ti.get("content") or "", "write_append": False,
    }


def _ensure_ev(data):
    return data if data.get("_norm") else normalize_event(data)


def project_dir(data):
    ws = data.get("workspace_paths") or data.get("workspacePaths") or []
    if data.get("harness") == "antigravity" or ws:
        for p in ws:
            cand = pathlib.Path(p)
            if (cand / "ProjectSettings").is_dir() and (cand / "Assets").is_dir():
                return cand
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return pathlib.Path(env)
    if check_agent.PROJECT:
        return check_agent.PROJECT
    for p in ws:
        cand = pathlib.Path(p)
        if cand.is_dir():
            return cand
    return AGENT.parent.parent.parent  # ngoài dự án: coi như <project>/Assets/Horcrux/Agent


def state_dir(data):
    return project_dir(data) / "Library" / "HorcruxVerify"


def record_agy_session(ev):
    """Ghi ánh xạ conversationId → transcriptPath cho context_audit.py tìm đúng phiên Antigravity của dự án."""
    if ev.get("harness") != "antigravity" or not ev.get("transcript_path"):
        return
    try:
        idx = state_dir(ev) / "agy-sessions.json"
        idx.parent.mkdir(parents=True, exist_ok=True)
        try:
            cur = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
            if not isinstance(cur, dict):
                cur = {}
        except (OSError, ValueError):
            cur = {}
        sid = ev["session_id"]
        entry = {"transcript": ev["transcript_path"], "root": ev.get("root_session_id", ""),
                 "updated": time.strftime("%Y-%m-%dT%H:%M:%S")}
        prev = cur.get(sid)
        if not isinstance(prev, dict) or prev.get("transcript") != entry["transcript"] or prev.get("root") != entry["root"]:
            cur[sid] = entry
            tmp_idx = idx.with_name(f".{idx.name}.{os.getpid()}.tmp")
            tmp_idx.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(tmp_idx, idx)
    except OSError:
        pass


def log_event(data, rule, detail=""):
    """Một dòng mỗi lần hook chặn hay nhắc, để `context_audit.py hooks` đếm luật nào bị vấp."""
    ev = _ensure_ev(data)
    try:
        log = state_dir(ev) / "hook-log.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "harness": ev.get("harness", "claude"),
                                "session": ev.get("session_id", ""), "event": ev.get("event", ""), "rule": rule,
                                "detail": " ".join(detail.split())[:200]}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def deny(data, rule, detail, reason):
    ev = _ensure_ev(data)
    log_event(ev, rule, detail)
    if ev["harness"] == "antigravity":
        print(json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False))
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}, ensure_ascii=False))
    return True


def _notice_dir(ev):
    safe = re.sub(r"[^\w.-]", "_", ev.get("session_id") or "unknown")
    return state_dir(ev) / "pending-notices" / safe


def _queue_agy_notice(ev, reason):
    nd = _notice_dir(ev)
    nd.mkdir(parents=True, exist_ok=True)
    tid = re.sub(r"[^\w.-]", "_", ev.get("tool_id") or "") or str(os.getpid())
    nf = nd / f"{tid}-{hashlib.sha1(reason.encode('utf-8')).hexdigest()[:12]}.json"
    tmp_nf = nd / f".{nf.stem}.{os.getpid()}.tmp"
    tmp_nf.write_text(json.dumps([reason], ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_nf, nf)


def emit_post_notice(ev, rule, detail, reason):
    """Claude nhắc ngay ở PostToolUse; Antigravity ghi mỗi lời gọi 1 file riêng để PostInvocation tiêm systemMessage (không đè nhau khi chạy song song)."""
    log_event(ev, rule, detail)
    if ev["harness"] == "antigravity":
        _queue_agy_notice(ev, reason)
        return False
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return True


def transcript_file(ev):
    """Transcript để đọc sự kiện của phiên; Antigravity đưa bản `_full`, bản thường cùng thư mục nhẹ hơn mà đủ sự kiện."""
    tp = pathlib.Path(ev["transcript_path"])
    if tp.name == "transcript_full.jsonl" and tp.with_name("transcript.jsonl").is_file():
        return tp.with_name("transcript.jsonl")
    return tp


def check_agy_compact(ev):
    """Antigravity không phát SessionStart khi compact mà ghi bước `CHECKPOINT` vào transcript. Phát hiện `CHECKPOINT`
    mới để xếp lời nhắc đọc lại luật vào hàng đợi `PostInvocation`, đồng bộ hành vi với Claude `SessionStart(compact)`."""
    if ev.get("harness") != "antigravity" or ev.get("is_subagent") or not ev.get("transcript_path"):
        return
    tp = transcript_file(ev)
    try:
        st = tp.stat()
    except OSError:
        return
    safe = re.sub(r"[^\w.-]", "_", ev.get("session_id") or "unknown")
    cache_f = state_dir(ev) / "agy-compact" / f"{safe}.json"
    prev = {}
    if cache_f.exists():
        try:
            prev = json.loads(cache_f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            prev = {}
    if prev.get("mtime_ns") == st.st_mtime_ns and prev.get("size") == st.st_size:
        return
    checkpoints = 0
    try:
        with tp.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                if "CHECKPOINT" in line:
                    try:
                        if json.loads(line).get("type") == "CHECKPOINT":
                            checkpoints += 1
                    except ValueError:
                        pass
    except OSError:
        return
    prev_cp = int(prev.get("checkpoints") or 0)
    try:
        cache_f.parent.mkdir(parents=True, exist_ok=True)
        tmp_cf = cache_f.with_name(f".{cache_f.name}.{os.getpid()}.tmp")
        tmp_cf.write_text(json.dumps({"mtime_ns": st.st_mtime_ns, "size": st.st_size,
                                      "checkpoints": max(prev_cp, checkpoints)}), encoding="utf-8")
        os.replace(tmp_cf, cache_f)
    except OSError:
        pass
    if checkpoints > prev_cp:
        log_event(ev, "compact-reread", f"checkpoint {prev_cp}->{checkpoints}")
        mark_reread_pending(ev)
        clear_first_time(ev, "graphify-nudge")
        _queue_agy_notice(ev, compact_notice(project_dir(ev), checkpoints))


def post_invocation(ev):
    nd = _notice_dir(ev)
    files = sorted(nd.glob("*.json")) if nd.is_dir() else []
    if not files:
        return False
    items = []
    for qf in files:
        try:
            data = json.loads(qf.read_text(encoding="utf-8"))
            if isinstance(data, list):
                for x in data:
                    if x and x not in items:
                        items.append(str(x))
        except (OSError, ValueError):
            pass
        try:
            qf.unlink()
        except OSError:
            pass
    if nd.is_dir():
        try:
            nd.rmdir()
        except OSError:
            pass
    if not items:
        return False
    joined = "\n\n".join(items)
    print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": joined}}]}, ensure_ascii=False))
    return True


def emit_stop(ev, rule, detail, reason):
    log_event(ev, rule, detail)
    if ev["harness"] == "antigravity":
        print(json.dumps({"decision": "continue", "reason": reason}, ensure_ascii=False))
    else:
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return True


def emit_session_start(ev, msg, show_user=True, agent_only=""):
    """`agent_only`: phần chỉ agent đọc, nối sau `msg` trong context của Claude Code; developer không thấy."""
    context = "\n".join(x for x in (msg, agent_only) if x)
    if ev["harness"] == "antigravity":
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": context}}]}, ensure_ascii=False))
    elif show_user:
        print(json.dumps({"systemMessage": msg, "hookSpecificOutput": {
            "hookEventName": "SessionStart", "additionalContext": context}}, ensure_ascii=False))
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}},
                         ensure_ascii=False))
    return True


# ---------- lệnh shell ----------

HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1.*?^[ \t]*\2[ \t]*$", re.S | re.M)
PS_HERE = re.compile(r"@(['\"])\r?\n.*?\r?\n\1@", re.S)
QUOTED = re.compile(r'"(?:\\.|[^"\\])*"|\'[^\']*\'')
SEP = re.compile(r"&&|\|\||[;|&\n]")
WHOLE_TREE = (".", "./", "*", ":/")
GIT_OPT_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}


def segments(command):
    """Tách lệnh thành các đoạn token; thân heredoc bỏ đi, chuỗi trong nháy giữ nguyên thành một token."""
    text = PS_HERE.sub(" H ", HEREDOC.sub(" H ", command))
    quoted = []

    def keep(m):
        quoted.append(m.group(0)[1:-1])
        return f"\x00{len(quoted) - 1}\x00"

    text = QUOTED.sub(keep, text)
    restore = lambda tok: re.sub(r"\x00(\d+)\x00", lambda m: quoted[int(m.group(1))], tok)
    return [[restore(t) for t in seg.split()] for seg in SEP.split(text) if seg.strip()]


def native(path):
    """Đường dẫn trong lệnh shell về dạng của hệ điều hành: Git Bash viết ổ đĩa là `/d/x`, pathlib trên Windows hiểu thành
    `D:/d/x` — thư mục không có, mọi câu hỏi git ở đó trả rỗng và phép kiểm im lặng bỏ qua."""
    return re.sub(r"^/([a-zA-Z])(?=/|$)", r"\1:/", path) if os.name == "nt" else path


WRAPPERS = {"env", "sudo", "command", "exec", "nohup", "time", "then", "do", "else", "!", "{", "("}
SHELLS = {"bash", "sh", "zsh", "bash.exe", "sh.exe"}


def unwrap(toks):
    """Bỏ thứ đứng trước lệnh thật: ngoặc subshell, `VAR=x`, `env`, `sudo`, `then`… kèm cờ của chúng."""
    toks, wrapped = list(toks), False
    while toks:
        head = toks[0].lstrip("(") or "("
        if head != toks[0]:
            toks[0] = head
        elif re.match(r"[A-Za-z_]\w*=", head) or head in WRAPPERS or (wrapped and head.startswith("-")):
            wrapped = wrapped or head in WRAPPERS
            toks.pop(0)
        else:
            break
    return toks


def fill_vars(text, values):
    return re.sub(r"\$\{?(\w+)\}?", lambda m: values.get(m.group(1), m.group(0)), text)


def strip_assigns(toks, values):
    """Bỏ `X=<giá trị>` đứng riêng hay đứng trước lệnh ở đầu đoạn, ghi vào `values`."""
    while toks and re.match(r"\w+=", toks[0]):
        var, value = toks[0].split("=", 1)
        values[var] = fill_vars(value, values)
        toks = toks[1:]
    return toks


def git_calls(command, cwd):
    """(thư mục chạy, lệnh con, tham số) cho mỗi lần gọi git; theo `cd`, `Set-Location`, `-C`, qua `env`, `sudo`, subshell
    và chuỗi của `bash -c`; đường dẫn viết bằng biến gán ngay trong lệnh (`X=<thư mục>; cd $X`) cũng đọc được."""
    here, values = pathlib.Path(cwd), {}
    for seg in segments(command):
        toks = unwrap(strip_assigns(seg, values))
        if not toks:
            continue
        if pathlib.PurePath(toks[0]).name.lower() in SHELLS:
            at = next((i for i, t in enumerate(toks) if re.fullmatch(r"-[a-z]*c", t)), None)
            if at is not None and at + 1 < len(toks):
                yield from git_calls(toks[at + 1], here)
            continue
        if toks[0] in ("cd", "Set-Location", "pushd") and len(toks) > 1:
            here = (here / native(fill_vars(toks[-1], values))).resolve()
            continue
        if pathlib.PurePath(toks[0]).name.lower() not in ("git", "git.exe"):
            continue
        i, where = 1, here
        while i < len(toks) and toks[i].startswith("-"):
            if toks[i] == "-C" and i + 1 < len(toks):
                where = (where / native(fill_vars(toks[i + 1], values))).resolve()
            i += 2 if toks[i] in GIT_OPT_VALUE else 1
        if i < len(toks):
            yield where, toks[i], toks[i + 1:]


def git(where, *args):
    r = subprocess.run(["git", "-C", str(where), *args], capture_output=True)
    return r.stdout.decode("utf-8").strip() if r.returncode == 0 else None


def in_merge(where):
    for name in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD"):
        p = git(where, "rev-parse", "--git-path", name)
        if p and (pathlib.Path(where) / p).exists():
            return True
    return False


def short_flags(args, letter):
    return any(re.fullmatch(r"-[a-zA-Z]+", a) and letter in a[1:] for a in args)


def message_only_amend(where, args):
    """`--amend` khi index không lệch HEAD: chỉ đổi lời hay gộp với chính nó, không cuốn file nào developer đã stage."""
    if "--amend" not in args:
        return False
    return subprocess.run(["git", "-C", str(where), "diff", "--cached", "--quiet"], capture_output=True).returncode == 0


def agent_check_command(top, paths=()):
    """Lệnh kiểm bộ Agent/ của repo `top`: Horcrux thì `check_agent.py`, repo phần mở rộng thì lệnh `check` nó khai.
    Commit Horcrux không chạm `Agent/` thì chỉ soát tên, type dự án trong chính các file sắp commit.
    Horcrux chạy `--own`: lỗi của phần mở rộng in theo đường dẫn dưới `Agent/` của nó, trùng đường dẫn tương đối với file
    Horcrux nên lọc theo đường dẫn không tách được."""
    agent = top / "Agent"
    if (agent / "horcrux.md").exists():
        full = [p.resolve() for p in paths]
        if full and not any(p == agent.resolve() or agent.resolve() in p.parents or p in agent.resolve().parents for p in full):
            return [str(agent / "Tools~" / "check_agent.py"), "leaks", *map(str, full)]
        return [str(agent / "Tools~" / "check_agent.py"), "all", "--base", "HEAD", "--own"]
    try:
        script, *args = json.loads((agent / "extension.json").read_text(encoding="utf-8"))["check"].split()
    except (OSError, ValueError, KeyError):
        return None
    return [str(agent / script), *args]


def agent_errors(top, paths, command):
    """Dòng lỗi của lệnh kiểm thuộc chính các file sắp commit trong repo `top` (cả dưới Agent/ lẫn file khác của Horcrux)."""
    top_rels, agent_rels = [], []
    for p in paths:
        rp = p.resolve()
        try:
            top_rels.append(rp.relative_to(top.resolve()).as_posix())
        except ValueError:
            continue
        try:
            agent_rels.append(rp.relative_to((top / "Agent").resolve()).as_posix())
        except ValueError:
            pass
    if not top_rels:
        return []
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", *command], capture_output=True, cwd=top)
    keys = set(top_rels) | set(agent_rels)
    keys |= {parts[1] for parts in (rel.split("/") for rel in agent_rels) if len(parts) > 2 and parts[0] in ("Rules", "Skills")}
    out = []
    for line in r.stdout.decode("utf-8").replace("\\", "/").splitlines():
        if not check_agent.is_error_line(line):
            continue
        if "developer-only" in line:
            if "horcrux.md" in keys or "Agent/horcrux.md" in keys:
                out.append(line.strip())
        elif any(re.search(rf"(^|[\s/]){re.escape(k)}($|[\s/:])", line) for k in keys):
            out.append(line.strip())
    return out


PYTHON = re.compile(r"(^|[\s;&|(/\\])(python3?|py)(\.exe)?\s", re.I)
STR_REPLACE = re.compile(r"\.replace\(\s*(?![bB]['\"])")
FILE_WRITE = re.compile(r"\.write_text\(|\.write_bytes\(|\.write\(")
REPLACE_ARGS_RE = re.compile(r"\.replace\(\s*(?:[rRbBuU]?(['\"])(?:\\.|(?!\1).)*\1\s*,\s*){1,2}")
PATH_CALL_RE = re.compile(r"\b(?:(?:Pure|Posix|Windows)?Path|open|join)\(\s*[rRuU]?(['\"])([^'\"]+)\1")
VAR_STR_RE = re.compile(r"(?:^|[;\n])\s*([A-Za-z_]\w*)\s*=\s*(?:[\w.]*Path\(\s*)?[rRuU]?(['\"])([^'\"\n]+)\2")
ENVIRON_VAR_RE = re.compile(r"\bos\.environ(?:\.get)?\(\s*['\"](\w+)['\"]")
TEMPFILE_API_RE = re.compile(r"\btempfile\.(?:gettempdir|mkdtemp|NamedTemporaryFile|TemporaryDirectory)\b")


def _segments_with_heredocs(command):
    """Tách lệnh thành các đoạn token như `segments`, nhưng đánh số từng heredoc `\x01H0\x01`… để gắn với biến và `cd`."""
    heredocs = []

    def sub_hd(m):
        heredocs.append(m.group(0))
        return f" \x01H{len(heredocs) - 1}\x01 "

    text = PS_HERE.sub(sub_hd, HEREDOC.sub(sub_hd, command))
    quoted = []

    def keep(m):
        quoted.append(m.group(0)[1:-1])
        return f"\x00{len(quoted) - 1}\x00"

    text = QUOTED.sub(keep, text)
    restore = lambda tok: re.sub(r"\x00(\d+)\x00", lambda m: quoted[int(m.group(1))], tok)
    return [[restore(t) for t in seg.split()] for seg in SEP.split(text) if seg.strip()], heredocs


def _python_runs(command, cwd="."):
    """[(code, effective_cwd, values, extra_args, cd_temp)] cho mỗi đoạn Python viết thẳng (`-c`, heredoc) hay script `.py` ở thư mục tạm."""
    temp = pathlib.Path(tempfile.gettempdir()).resolve()
    here, values, out = pathlib.Path(cwd), {}, []
    cd_temp = any(s.lower() in ("scratchpad", "scratch") for s in here.parts)
    segs, heredocs = _segments_with_heredocs(command)
    for seg in segs:
        toks = unwrap(strip_assigns(seg, values))
        if not toks:
            continue
        low0 = pathlib.PurePath(toks[0]).name.lower()
        if low0 in SHELLS:
            at = next((i for i, t in enumerate(toks) if re.fullmatch(r"-[a-z]*c", t)), None)
            if at is not None and at + 1 < len(toks):
                out.extend(_python_runs(toks[at + 1], here))
            continue
        if toks[0] in ("cd", "Set-Location", "pushd") and len(toks) > 1:
            cd_arg = toks[-1]
            here = (here / native(os.path.expandvars(fill_vars(cd_arg, values)))).resolve()
            cd_temp = _is_temp_str(cd_arg, values) or any(s.lower() in ("scratchpad", "scratch") for s in here.parts)
            continue
        if not PYTHON.search(" " + toks[0] + " "):
            continue
        snap = dict(values)
        if "-c" in toks[:-1]:
            ci = toks.index("-c")
            out.append((toks[ci + 1], here, snap, toks[ci + 2:], cd_temp))
        h_idxs = [int(m.group(1)) for t in toks[1:] for m in [re.fullmatch(r"\x01H(\d+)\x01", t)] if m]
        if h_idxs:
            extra = [t for t in toks[1:] if t != "-" and not t.startswith("-") and not re.fullmatch(r"\x01H\d+\x01", t)]
            for hi in h_idxs:
                out.append((heredocs[hi], here, snap, extra, cd_temp))
            continue
        if "-c" in toks[:-1]:
            continue
        name = next((t for t in toks[1:] if t.endswith(".py")), None)
        if name is None:
            continue
        si = toks.index(name, 1)
        path = (here / native(os.path.expandvars(fill_vars(name, snap)))).resolve()
        if temp in path.parents and path.is_file():
            code = path.read_text(encoding="utf-8", errors="replace")
            if r"\r\n" in code:
                out.append((code, here, snap, toks[si + 1:], cd_temp))
    return out


def inline_python(command):
    """Mã Python viết thẳng trong lệnh: thân heredoc của dòng gọi python, và chuỗi sau `python -c`."""
    codes = [m.group(0) for m in HEREDOC.finditer(command)
             if PYTHON.search(command[command.rfind("\n", 0, m.start()) + 1:m.start()] + " ")]
    for toks in segments(command):
        toks = unwrap(strip_assigns(toks, {}))
        if toks and PYTHON.search(" " + toks[0] + " ") and "-c" in toks[:-1]:
            codes.append(toks[toks.index("-c") + 1])
    return codes


def script_python(command, cwd):
    """Mã của script `.py` trong thư mục tạm mà lệnh chạy, chỉ lấy script tự xử lý CRLF."""
    temp = pathlib.Path(tempfile.gettempdir()).resolve()
    codes, values = [], {}
    for toks in segments(command):
        toks = unwrap(strip_assigns(toks, values))
        if not (toks and PYTHON.search(" " + toks[0] + " ")):
            continue
        name = next((t for t in toks[1:] if t.endswith(".py")), None)
        if name is None:
            continue
        path = (pathlib.Path(cwd) / native(os.path.expandvars(fill_vars(name, values)))).resolve()
        if temp in path.parents and path.is_file():
            code = path.read_text(encoding="utf-8", errors="replace")
            codes += [code] if r"\r\n" in code else []
    return codes


def _in_repo_or_project(norm_path):
    """Đường dẫn nằm trong một repo git hoặc dự án Unity (kể cả repo dựng tạm trong `%TEMP%`)."""
    try:
        cur = pathlib.Path(norm_path)
    except OSError:
        return False
    sys_tmp = pathlib.Path(tempfile.gettempdir()).resolve()
    check_dir = cur if cur.is_dir() else cur.parent
    for d in (check_dir, *check_dir.parents):
        if (d / ".git").exists() or (d / "ProjectSettings").is_dir():
            return True
        if d == sys_tmp:
            break
    return False


def _is_temp_str(raw_p, values):
    """Đường dẫn `raw_p` (sau khi thế biến gán trong lệnh) nằm rõ ràng trong thư mục tạm hoặc scratchpad (ngoài repo)."""
    expanded = fill_vars(str(raw_p or "").strip(), values)
    low_raw = expanded.replace("\\", "/").lower()
    if low_raw.startswith(("$temp/", "$tmp/", "${temp}/", "${tmp}/", "%temp%/", "%tmp%/")) or low_raw in (
            "$temp", "$tmp", "${temp}", "${tmp}", "%temp%", "%tmp%"):
        return ".." not in low_raw.split("/")
    expanded = os.path.expandvars(expanded)
    norm = native(expanded).replace("\\", "/").rstrip("/")
    parts = [p for p in norm.split("/") if p and p != "."]
    if ".." in parts:
        return False
    low_parts = [p.lower() for p in parts]
    low = norm.lower()
    if "/.gemini/antigravity/brain/" in (low + "/") or "/.gemini/antigravity-cli/brain/" in (low + "/"):
        return True
    is_abs = norm.startswith("/") or bool(re.match(r"^[A-Za-z]:/", norm))
    if is_abs and any(seg in ("scratchpad", "scratch") for seg in low_parts):
        return True
    if is_abs and _in_repo_or_project(norm):
        return False
    sys_tmp = pathlib.Path(tempfile.gettempdir()).resolve().as_posix().lower().rstrip("/")
    if low == sys_tmp or low.startswith(sys_tmp + "/"):
        return True
    if low in ("/tmp", "/var/tmp") or low.startswith(("/tmp/", "/var/tmp/")):
        return True
    if "/appdata/local/temp/" in (low + "/"):
        return True
    return False


def _is_temp_target(raw_p, here, values, cd_temp=False):
    expanded = os.path.expandvars(fill_vars(str(raw_p or "").strip(), values))
    norm = native(expanded).replace("\\", "/")
    if ".." in norm.split("/"):
        return False
    if _is_temp_str(raw_p, values):
        return True
    if cd_temp and not norm.startswith("/") and not re.match(r"^[A-Za-z]:", norm):
        if _is_temp_str(here.as_posix(), values):
            return not _in_repo_or_project((here / norm).as_posix())
    return False


def _only_writes_temp(code, here, values, extra_args, cd_temp=False):
    """True khi mọi đường dẫn đích trong đoạn mã Python đều nằm rõ ràng ở thư mục tạm / scratchpad."""
    scrubbed = REPLACE_ARGS_RE.sub(".replace(", code)
    if re.search(r"\bsys\.argv\b", scrubbed):
        if not extra_args or not all(_is_temp_target(a, here, values, cd_temp) for a in extra_args):
            return False
    targets = [m.group(2) for m in PATH_CALL_RE.finditer(scrubbed)]
    for m in VAR_STR_RE.finditer(scrubbed):
        var, val = m.group(1), m.group(3)
        if "/" in val or "\\" in val or val.startswith(("$", "%")) or re.search(
                rf"\b(?:(?:Pure|Posix|Windows)?Path|open|join)\(\s*{re.escape(var)}\b", scrubbed):
            targets.append(val)
    for m in ENVIRON_VAR_RE.finditer(scrubbed):
        var = m.group(1)
        targets.append(values[var] if var in values else f"${var}")
    if TEMPFILE_API_RE.search(scrubbed) and not targets:
        targets.append(tempfile.gettempdir())
    return bool(targets) and all(_is_temp_target(t, here, values, cd_temp) for t in targets)


CHECK_TOOL_FILES = (r"(?:verify\.sh|check_agent\.py|agent_evals\.py|plan_check\.py|mutate_check\.py|"
                    r"mutate\.py|selftests?\.py)")
MULTI_TOOL_FILES = r"(?:agent_hooks\.py|context_audit\.py|repo_audit\.py)"
MULTI_CHECK_RE = (r"\bagent_hooks\.py\b[^|;&\n]*(?:(?<=\s)--check(?=\s|$)|\bselftest\b)"
                  r"|\brepo_audit\.py\b[^|;&\n]*\b(?:selftest|vocab|pages|commands)\b"
                  r"|\bcontext_audit\.py\b[^|;&\n]*\bselftest\b")
CHECK_TOOL_RE = re.compile(rf"\b{CHECK_TOOL_FILES}\b|{MULTI_CHECK_RE}|\bselftest\b")
# cả cặp nháy là một đường dẫn tới công cụ kiểm (đường có dấu cách, có biến): giữ lại khi xoá các chuỗi trong nháy
QUOTED_TOOL_RE = re.compile(rf"^(?:[^|;&\n`]*[/\\])?(?:{CHECK_TOOL_FILES}|{MULTI_TOOL_FILES})$")
HELP_FLAG_RE = re.compile(r"(?:^|\s)(?:--help|-h)(?=\s|$)")
RUNS_AFTER_RE = re.compile(r"\s-(?:exec|execdir|ok|okdir)\s+(.*)", re.S)
PIPE_FILTER_RE = re.compile(r"^\s*(?:tail|head|grep|egrep|fgrep|Select-Object|Select-String)\b", re.I)
# lệnh chỉ đọc, liệt kê: tên công cụ kiểm sau nó là file được đọc, không phải lệnh được chạy
READ_COMMAND_RE = re.compile(r"^(?:grep|egrep|fgrep|rg|cat|head|tail|sed|awk|wc|ls|find|git|diff|findstr|"
                             r"Select-String|Get-Content)(?:\.exe)?$", re.I)


def reads_only(left):
    """Từ ở vị trí lệnh (sau các phép gán biến môi trường) là một lệnh đọc. Lệnh lạ, trình thông dịch, đường dẫn trong
    nháy, biến đều không phải: chưa chắc thì coi là chạy công cụ kiểm."""
    words = left.replace("(", " ").split()
    while words and re.match(r"^\w+=", words[0]):
        words.pop(0)
    if not words or not READ_COMMAND_RE.match(re.split(r"[/\\]", words[0])[-1]):
        return False
    runs = RUNS_AFTER_RE.search(left)  # `find … -exec <lệnh>` chạy lệnh đứng sau: đọc hay chạy là theo lệnh đó
    return reads_only(runs.group(1)) if runs else True


def check_pipe_hits(command):
    """Lệnh chạy công cụ kiểm nối thẳng qua pipe vào `tail`/`head`/`grep`: nuốt mã thoát đỏ và giữ output tới cuối
    lượt. Lệnh đọc một file mang tên công cụ kiểm (`grep -n x check_agent.py | head`) không chạy nó, lệnh xem trợ giúp
    (`--help`, `-h`) không chạy phép kiểm: không tính."""
    keep_tool = lambda m: m.group(0) if QUOTED_TOOL_RE.match(m.group(0)[1:-1]) else '""'
    # `\;` đóng `find -exec`, không ngắt câu lệnh
    clean = QUOTED.sub(keep_tool, PS_HERE.sub(" H ", HEREDOC.sub(" H ", command))).replace("\\;", " ")
    hits = []
    for stmt in re.split(r"&&|\|\||[;\n]", clean):
        parts = re.split(r"\|(?![|])", stmt)
        for left, right in zip(parts, parts[1:]):
            if (CHECK_TOOL_RE.search(left) and not reads_only(left) and not HELP_FLAG_RE.search(left)
                    and PIPE_FILTER_RE.search(right.lstrip("&"))):
                hits.append(f"{left.strip()} | {right.strip()}")
    return hits


# Luật chạy lại được từ hook-log (`context_audit.py hooks --replay <luật>`): hàm nhận `detail` đã ghi, trả giá trị thật
# khi bản luật hiện tại còn chặn. Chỉ luật ghi `detail` đủ để phán lại mới vào bảng: luật ghi cả lệnh bị cắt ở 200 ký
# tự hay chỉ dòng đầu của heredoc thì chạy lại ra số sai (đo 2026-12: `hand-replace` 36 lần chặn chạy lại còn 0).
REPLAY = {"check-pipe": check_pipe_hits}


def hand_replace(command, cwd="."):
    """Script tay thay chuỗi trên str rồi ghi file — việc `text_edit.py` làm sẵn. Thay trên bytes hay ghi file tạm/scratchpad để qua."""
    return [c for c, here, values, extra, cd_temp in _python_runs(command, cwd)
            if STR_REPLACE.search(c) and FILE_WRITE.search(c) and not _only_writes_temp(c, here, values, extra, cd_temp)]


def first_time(data, kind, key):
    """True ở lần đầu gặp `key` trong phiên (ghi lại); lần sau False — nhắc một lần, agent chạy lại nguyên lệnh thì qua."""
    seen_file = state_dir(data) / kind / f"{data.get('session_id', 'unknown')}.txt"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()
    seen = set(seen_file.read_text(encoding="utf-8").split()) if seen_file.exists() else set()
    if digest in seen:
        return False
    seen_file.parent.mkdir(parents=True, exist_ok=True)
    with seen_file.open("a", encoding="utf-8") as f:
        f.write(digest + "\n")
    return True


def clear_first_time(data, kind):
    seen_file = state_dir(data) / kind / f"{data.get('session_id', 'unknown')}.txt"
    try:
        seen_file.unlink(missing_ok=True)
    except OSError:
        pass


def partial_commit_calls(command, cwd):
    """(thư mục chạy, danh sách đường dẫn hoặc None) cho mỗi lần gọi `partial_commit.py commit`."""
    here, values = pathlib.Path(cwd), {}
    for seg in segments(command):
        toks = unwrap(strip_assigns(seg, values))
        if not toks:
            continue
        if pathlib.PurePath(toks[0]).name.lower() in SHELLS:
            at = next((i for i, t in enumerate(toks) if re.fullmatch(r"-[a-z]*c", t)), None)
            if at is not None and at + 1 < len(toks):
                yield from partial_commit_calls(toks[at + 1], here)
            continue
        if toks[0] in ("cd", "Set-Location", "pushd") and len(toks) > 1:
            here = (here / native(fill_vars(toks[-1], values))).resolve()
            continue
        idx = next((i for i, t in enumerate(toks) if pathlib.PurePath(t).name.lower() == "partial_commit.py"), None)
        if idx is None:
            continue
        tail = [a.rstrip(")") if a.strip(")") else a for a in toks[idx + 1:]]
        if "commit" not in tail or "--help" in tail or "-h" in tail:
            continue
        where = here
        for j, tok in enumerate(tail):
            if tok in ("-C", "--repo") and j + 1 < len(tail):
                where = (here / native(fill_vars(tail[j + 1], values))).resolve()
            elif tok.startswith("--repo="):
                where = (here / native(fill_vars(tok.split("=", 1)[1], values))).resolve()
        named = [p for p in tail[tail.index("--") + 1:] if p != ")"] if "--" in tail else []
        paths = [where / native(fill_vars(p, values)) for p in named] if named else None
        yield where, paths


def pre_eol_churn(ev, top, paths=None):
    """Chặn `git add`/`stage`/`commit` (và `partial_commit.py commit`) khi file sắp đưa vào commit có ≥ 10 dòng đổi chỉ vì CR."""
    top = pathlib.Path(top).resolve()
    rel_paths = None
    if paths is not None:
        rel_paths = []
        for p in paths:
            rp = p.resolve()
            if rp == top:
                rel_paths = None
                break
            try:
                rel_paths.append(rp.relative_to(top).as_posix())
            except ValueError:
                continue
        if rel_paths is not None and not rel_paths:
            return False
    base = "HEAD" if git(top, "rev-parse", "--verify", "HEAD") else None
    churn = eol_churn(top, rel_paths, base=base)
    if not churn:
        return False
    fresh = {}
    for p, n in sorted(churn.items()):
        fp = top / p
        stamp = str(fp.stat().st_mtime_ns) if fp.exists() else "idx"
        if first_time(ev, "eol-churn", f"{fp.resolve()}:{stamp}"):
            fresh[p] = n
    if not fresh:
        return False
    listed = ", ".join(f"{pathlib.Path(p).name} ({n // 2} dòng)" for p, n in list(fresh.items())[:5]) + (" …" if len(fresh) > 5 else "")
    return deny(
        ev, "eol-churn", " ".join(str(top / p) for p in fresh),
        f"Git ghi nhận dòng đổi chỉ vì CR cuối dòng: {listed}. Trả lại kiểu xuống dòng gốc bằng Python "
        "`read_bytes`/`write_bytes` (hoặc `sed -i -b`), kiểm `git diff --numstat` khớp "
        "`git diff --numstat --ignore-cr-at-eol` trước khi stage/commit; nếu chủ đích chuẩn hoá EOL thì chạy lại nguyên lệnh này để qua.")


def _touches_agent_install(proj, paths):
    proj = proj.resolve()
    agent_r = AGENT.resolve()
    try:
        ext_roots = [root.resolve() for root, _ in registered(proj)[0]]
    except (OSError, ValueError, KeyError):
        ext_roots = []
    anchors = [agent_r, *ext_roots]
    for p in paths:
        rp = p.resolve()
        if rp.name in ("SKILL.md", "extension.json", "agent_hooks.py", "AGENTS.md", "CLAUDE.md", ".horcrux.json"):
            return True
        if "Skills" in rp.parts:
            return True
        if rp != proj and any(rp == a or rp in a.parents or a in rp.parents for a in anchors):
            return True
    return False


def pre_install_drift(ev, top, paths):
    """Chặn commit dự án chủ dời submodule / sửa cấu hình Agent khi `.claude/` hoặc `.agents/` còn lệch `install`."""
    proj = project_dir(ev).resolve()
    if pathlib.Path(top).resolve() != proj:
        return False
    if not ((proj / ".claude").exists() or (proj / ".agents").exists() or check_agent.registry_path(proj)):
        return False
    if not _touches_agent_install(proj, paths):
        return False
    try:
        acts, _ = plan(proj)
    except (OSError, ValueError, KeyError):
        return False
    if not acts:
        return False
    what = ", ".join(f"{v} {p.relative_to(proj).as_posix()}" for v, p, _ in acts[:4]) + (" …" if len(acts) > 4 else "")
    return deny(
        ev, "install-drift", what,
        f"Bộ Agent của dự án chủ đang lệch Horcrux ({len(acts)} mục: {what}). Chạy "
        f"`python -X utf8 -I {agent_rel(proj)}/Tools~/agent_hooks.py install` (thêm `--check` để xem trước) và đưa phần đổi ở `.claude/`, `.agents/` "
        "(cùng `.horcrux.json` nếu có) vào commit này.")


def pre_shell(data):
    ev = _ensure_ev(data)
    command = ev["shell_command"]
    if check_pipe := check_pipe_hits(command):
        return deny(ev, "check-pipe", check_pipe[0][:200],
                    f"Không nối lệnh kiểm qua pipe (`{check_pipe[0][:80]}`): pipe che mã thoát đỏ và giữ toàn bộ dòng "
                    "tới khi lệnh xong. Chạy lệnh kiểm thẳng (hoặc ghi ra file rồi kiểm mã thoát).")
    # 2026-12, một lượt chạy Plan: 11 heredoc tự viết hàm thay chuỗi (agent chính 5, subagent 6) dù tool đã có.
    if hand_replace(command, ev["cwd"]) and first_time(ev, "hand-replace", command):
        return deny(ev, "hand-replace", command[:200],
                    f"Script Python tự thay chuỗi rồi ghi file: dùng `python -X utf8 -I {text_edit_rel(project_dir(ev))} apply <spec.json>` — "
                    "spec ghi bằng file write: JSON `{\"<file>\": [[\"<cũ>\", \"<mới>\"], …]}`, hay chữ thô không phải thoát ký tự "
                    "(`=== <file>`, rồi mỗi chỗ `<<<<` cũ `====` mới `>>>>`, mốc đứng riêng dòng; thay cả đoạn dài thì phần cũ là dòng "
                    "đầu, `....`, dòng cuối); tool soát mọi cặp khớp đúng một lần "
                    "rồi mới ghi, giữ CRLF, BOM, sửa nhiều file một lệnh. Sửa vài chỗ một file thì dùng tool sửa file. Cần regex hay "
                    "logic tool không làm được thì chạy lại nguyên lệnh này: lần hai sẽ qua.")
    if "partial_commit.py" in command:
        for where, pc_paths in partial_commit_calls(command, ev["cwd"]):
            top = git(where, "rev-parse", "--show-toplevel")
            if top and pre_eol_churn(ev, pathlib.Path(top), pc_paths):
                return True
    if "git" not in command:
        return False
    for where, sub, args in git_calls(command, ev["cwd"]):
        args = [a.rstrip(")") if a.strip(")") else a for a in args]
        if sub in ("add", "stage"):
            bad = [a for a in args if a in ("-A", "--all", "-u", "--update", *WHOLE_TREE) or
                   short_flags([a], "A") or short_flags([a], "u")]
            if bad:
                return deny(ev, "git-add-all", command,
                            f"`git add {' '.join(bad)}` gom cả file developer đang sửa. Add từng file: "
                            "`git add -- <file mới>` (workflow › tra cứu › Git).")
            if not ("--dry-run" in args or short_flags([a for a in args if not a.startswith("--")], "n")):
                named_add = [p for p in (args[args.index("--") + 1:] if "--" in args else [a for a in args if not a.startswith("-")])
                             if p != ")"]
                top = git(where, "rev-parse", "--show-toplevel") if named_add else None
                if top and pre_eol_churn(ev, pathlib.Path(top), [where / native(p) for p in named_add]):
                    return True
        if sub != "commit":
            continue
        if "--all" in args or short_flags([a for a in args if not a.startswith("--")], "a"):
            return deny(ev, "git-commit-all", command,
                        "`git commit -a` lấy mọi file đã sửa. Commit theo pathspec: `git commit -m … -- <paths>`.")
        if "--" in args:
            named = [p for p in args[args.index("--") + 1:] if p != ")"]
            if not named or set(named) & set(WHOLE_TREE):
                return deny(ev, "commit-whole-tree", command,
                            "Pathspec sau `--` trống hoặc là cả cây: commit vẫn cuốn file developer đang sửa. Ghi rõ từng "
                            "đường dẫn: `git commit -m … -- <paths>`.")
            paths = [where / native(p) for p in named]
        elif any(a.startswith("--pathspec-from-file") for a in args) or in_merge(where) or message_only_amend(where, args):
            continue
        else:
            return deny(ev, "commit-no-pathspec", command,
                        "Commit không pathspec lấy cả index, kể cả file developer đã stage. Ghi rõ phần của việc: "
                        "`git commit -m … -- <paths>` (workflow › tra cứu › Git).")
        top = git(where, "rev-parse", "--show-toplevel")
        if top:
            top_path = pathlib.Path(top)
            if pre_eol_churn(ev, top_path, paths):
                return True
            if pre_install_drift(ev, top_path, paths):
                return True
        check = agent_check_command(pathlib.Path(top), paths) if top else None
        if check:
            errs = agent_errors(pathlib.Path(top), paths, check)
            if errs:
                return deny(ev, "agent-check", "; ".join(errs),
                            "Lệnh kiểm bộ Agent/ báo lỗi ở file sắp commit — sửa trước khi commit:\n" + "\n".join(errs))
    return False


# ---------- sửa file ----------

def is_horcrux_md(path):
    p = pathlib.Path(path)
    return p.name == "horcrux.md" and p.parent.name == "Agent" and (p.parent / "Rules").is_dir()


# Quá số lần chặn này thì cho qua: transcript đổi định dạng làm hook không thấy lần đọc thì agent không bị khoá sửa file.
REREAD_DENY_MAX = 5


def reread_pending_file(ev):
    return state_dir(ev) / "reread-pending" / (re.sub(r"[^\w.-]", "_", ev.get("session_id") or "unknown") + ".txt")


def mark_reread_pending(ev):
    """Phiên vừa compact: nợ một lần đọc lại `horcrux.md`. File giữ số lần đã chặn vì khoản nợ này."""
    f = reread_pending_file(ev)
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("0", encoding="utf-8")
    except OSError:
        pass


def horcrux_reread(ev):
    """`horcrux.md` đã được đọc trọn sau lần compact cuối trong transcript chưa; None khi transcript không cho biết. Dùng
    chung bộ phân tích với số đo của `context_audit.py sessions` để máy canh và số đo không nói khác nhau."""
    if not ev["transcript_path"] or not transcript_file(ev).is_file():
        return None
    spec = importlib.util.spec_from_file_location("context_audit", TOOLS / "context_audit.py")
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    events = audit.parse_any(transcript_file(ev))["events"]
    last = max((i for i, e in enumerate(events) if e[0] == "compact"), default=None)
    if last is None:
        return None
    # e[2] là số byte kết quả: 0 khi lần đọc nằm cùng lượt với lệnh sửa, agent chưa thấy nội dung lúc viết lệnh sửa.
    return any(e[0] == "read" and e[1] == "horcrux.md" and e[3] and e[2] for e in events[last + 1:])


def pre_reread(ev):
    """Chặn sửa file khi phiên đã compact mà chưa đọc lại trọn `horcrux.md`. Đo 2026-12 trên 48 chặng sau compact có sửa
    file: 4 chặng sửa trước khi đọc dù lời nhắc đã tiêm ngay sau compact. Subagent có context riêng nên không nợ."""
    pending = reread_pending_file(ev)
    if ev["is_subagent"] or not pending.is_file():
        return False
    denied = int(pending.read_text(encoding="utf-8") or 0)
    if horcrux_reread(ev) is not False or denied >= REREAD_DENY_MAX:
        pending.unlink()
        return False
    pending.write_text(str(denied + 1), encoding="utf-8")
    return deny(ev, "compact-unread", ev["file_path"],
                f"Phiên đã compact mà chưa đọc lại trọn `{agent_rel(project_dir(ev))}/horcrux.md`: nội dung luật trong context "
                "chỉ còn bản tóm tắt. Đọc trọn file đó (không offset, limit) và chỉ rule, skill (kèm memory) của đúng miền "
                "đang sửa tiếp, rồi ở lượt sau chạy lại lệnh sửa này.")


def pre_edit(data):
    ev = _ensure_ev(data)
    path = ev["file_path"]
    if not path or not is_horcrux_md(path):
        return False
    old = pathlib.Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    if ev["tool_kind"] == "write":
        content = ev["write_content"].replace("\r\n", "\n")
        new = (old + content) if ev["write_append"] else content
    else:
        new = old
        for e in ev["edit_ops"]:
            a, b = e["old"].replace("\r\n", "\n"), e["new"].replace("\r\n", "\n")
            if not a or a not in new:
                return False  # tool sửa file sẽ tự báo không khớp
            new = new.replace(a, b) if e["all"] else new.replace(a, b, 1)
    if check_agent.dev_block(old) != check_agent.dev_block(new):
        return deny(ev, "dev-only", path,
                    "Mục developer-only của horcrux.md chỉ developer gõ. Thấy lỗi ở đó thì báo trong chat, không sửa.")
    return False


def post_edit(data):
    ev = _ensure_ev(data)
    path = ev["file_path"]
    if not path.endswith(".cs"):
        return False
    log = state_dir(ev) / "agent-edits" / f"{ev['session_id']}.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    seen = set(log.read_text(encoding="utf-8").splitlines()) if log.exists() else set()
    if path not in seen:
        with log.open("a", encoding="utf-8") as f:
            f.write(path + "\n")
    return False


# ---------- kiểu xuống dòng ----------

# Dưới ngưỡng này là vài dòng sửa thật lẫn CR, không phải đổi kiểu cả file.
EOL_CHURN_MIN_LINES = 10


def numstat(repo, paths, *extra, base=None):
    """{đường dẫn trong repo: dòng thêm + bớt} của file tracked đang sửa; file nhị phân bỏ qua."""
    # quotepath=false: tên có dấu không bị git đổi thành chuỗi bát phân trong nháy.
    out = git(repo, "-c", "core.quotepath=false", "diff", "--numstat", *extra,
              *([base] if base else []), *(["--", *paths] if paths else [])) or ""
    counts = {}
    for line in out.splitlines():
        added, deleted, path = line.split("\t", 2)
        if added != "-":
            counts[path] = int(added) + int(deleted)
    return counts


def eol_churn(repo, paths=None, base=None):
    """{đường dẫn: số dòng git ghi đổi chỉ vì CR cuối dòng}. Đo trên diff, không trên byte: `core.autocrlf=true`
    chuẩn hoá CR nên đổi kiểu xuống dòng không thành diff; `autocrlf=false` hay file `-text` thì thành diff cả file."""
    raw = numstat(repo, paths, base=base)
    if not any(n >= EOL_CHURN_MIN_LINES for n in raw.values()):
        return {}
    real = numstat(repo, paths, "--ignore-cr-at-eol", base=base)
    return {p: n - real.get(p, 0) for p, n in raw.items() if n - real.get(p, 0) >= EOL_CHURN_MIN_LINES}


def post_eol(data):
    """Sau công cụ sửa/ghi file: xét ngay riêng file vừa sửa (~20 ms). Lệnh shell không quét sau từng lệnh mà kiểm ở
    `pre_shell` lúc `git add`/`stage`/`commit` và `partial_commit.py commit`."""
    ev = _ensure_ev(data)
    if ev["tool_kind"] not in ("edit", "write"):
        return False
    path = pathlib.Path(ev["file_path"])
    top = git(path.parent, "rev-parse", "--show-toplevel") if path.parent.is_dir() else None
    if not top:
        return False
    churn = {pathlib.Path(top) / p: n for p, n in eol_churn(top, [str(path)]).items()}
    if not churn:
        return False
    # Mỗi file báo một lần cho mỗi lần sửa (mtime), không lặp lại.
    seen_file = state_dir(ev) / "eol-reported" / f"{ev['session_id']}.json"
    seen = json.loads(seen_file.read_text(encoding="utf-8")) if seen_file.exists() else {}
    fresh = {}
    for p, lines in churn.items():
        stamp = str(p.stat().st_mtime) if p.exists() else ""
        if seen.get(str(p)) != stamp:
            fresh[p] = lines
            seen[str(p)] = stamp
    if not fresh:
        return False
    seen_file.parent.mkdir(parents=True, exist_ok=True)
    seen_file.write_text(json.dumps(seen, ensure_ascii=False), encoding="utf-8")
    # Diff đếm mỗi dòng hai lần (bớt bản cũ, thêm bản mới).
    listed = ", ".join(f"{p.name} ({n // 2} dòng)" for p, n in list(fresh.items())[:5]) + (" …" if len(fresh) > 5 else "")
    return emit_post_notice(
        ev, "eol-churn", " ".join(str(p) for p in fresh),
        f"Git ghi nhận dòng đổi chỉ vì CR cuối dòng: {listed}. Lệnh vừa chạy đã đổi kiểu xuống dòng "
        "của file. Trả lại kiểu gốc bằng cách đọc ghi bytes (`sed -i -b`, Python `read_bytes`/"
        "`write_bytes`), rồi kiểm `git diff --numstat` khớp với `git diff --numstat --ignore-cr-at-eol`.")


# ---------- cài đặt Editor ----------

def dirty_settings(project):
    """{đường dẫn từ gốc dự án: mtime} của file trong `ProjectSettings/` mà `git status` báo. Đo bằng status, không bằng
    diff: `autocrlf=true`, bản làm việc CRLF mà Unity ghi lại LF thì status báo sửa còn `git diff` trống (đo 2026-12)."""
    r = subprocess.run(["git", "-C", str(project), "status", "--porcelain", "-z", "--untracked-files=all", "--",
                        "ProjectSettings"], capture_output=True)
    entries = r.stdout.decode("utf-8").split("\0") if r.returncode == 0 else []
    names, skip = [], False
    for e in entries:
        if skip or len(e) < 4:  # sau dòng rename là tên cũ
            skip = False
            continue
        names.append(e[3:])
        skip = e[0] in "RC"
    return {n: (project / n).stat().st_mtime if (project / n).exists() else 0 for n in names}


def snapshot_file(data):
    ev = _ensure_ev(data)
    key = ev["tool_id"] or f"{ev['session_id']}-{ev['mcp_label']}"
    return state_dir(ev) / "settings-snap" / (re.sub(r"[^\w.-]", "_", key) + ".json")


def pre_mcp(data):
    ev = _ensure_ev(data)
    snap = snapshot_file(ev)
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(json.dumps(dirty_settings(project_dir(ev)), ensure_ascii=False), encoding="utf-8")
    return False


def post_mcp(data):
    """Lệnh MCP của Unity vừa ghi file trong `ProjectSettings/`: cài đặt Editor (Run In Background, auto-tick…) lưu trong
    file của project, Unity ghi ngay trong lệnh, đặt lại đúng giá trị cũ vẫn ghi lại bằng LF nên file còn hiện sửa
    (đo 2026-12). So với ảnh chụp trước lệnh nên chỉ báo file chính lệnh này ghi; file sạch trước lệnh mới được khuyên
    `git checkout`, file đã sửa từ trước có thể là việc của developer."""
    ev = _ensure_ev(data)
    snap = snapshot_file(ev)
    if not snap.exists():
        return False
    before = json.loads(snap.read_text(encoding="utf-8"))
    snap.unlink()
    project = project_dir(ev)
    changed = [p for p, t in dirty_settings(project).items() if before.get(p) != t]
    if not changed:
        return False
    mine_file = state_dir(ev) / "settings-dirtied" / f"{ev['session_id']}.json"
    mine = set(json.loads(mine_file.read_text(encoding="utf-8"))) if mine_file.exists() else set()
    mine |= {p for p in changed if p not in before}
    mine_file.parent.mkdir(parents=True, exist_ok=True)
    mine_file.write_text(json.dumps(sorted(mine), ensure_ascii=False), encoding="utf-8")
    lines = []
    for p in changed:
        tracked = git(project, "ls-files", "--", p)
        real = not tracked or subprocess.run(["git", "-C", str(project), "diff", "--quiet", "--ignore-cr-at-eol", "HEAD",
                                              "--", p], capture_output=True).returncode != 0
        if p in mine and not real:
            lines.append(f"`{p}` chỉ khác HEAD ở xuống dòng và sạch trước khi phiên này ghi nó: `git checkout -- {p}`")
        elif p in mine:
            lines.append(f"`{p}` đổi giá trị: task không nhờ đổi cài đặt này thì đặt lại giá trị cũ bằng chính lệnh đó")
        elif real:
            lines.append(f"`{p}` đã sửa từ trước lệnh này (có thể của developer), giờ bị ghi thêm: đặt lại giá trị cũ "
                         "bằng lệnh, không checkout")
    if not lines:
        return False
    return emit_post_notice(
        ev, "editor-setting", f"{ev['mcp_label']}: {' '.join(changed)}",
        f"`{ev['mcp_label']}` vừa ghi cài đặt Editor vào file của project:\n- " + "\n- ".join(lines)
        + "\nTrả lại trước khi báo xong; vào Play để kiểm thì runner của Probe tự trả.")


GRAPHIFY_STMT_SEP = re.compile(r"&&|\|\||[;\n]")
GRAPHIFY_PIPE_SEP = re.compile(r"\|(?![|])")
GRAPHIFY_SEARCH_CMDS = {"rg", "grep", "egrep", "fgrep", "ag", "ack", "fd", "findstr", "select-string", "sls"}
GRAPHIFY_LIST_CMDS = {"get-childitem", "gci", "ls", "dir"}
CODE_EXTS = {".py", ".cs", ".js", ".ts", ".jsx", ".tsx", ".shader", ".hlsl", ".cginc", ".sh", ".ps1", ".c", ".cpp", ".h"}
NON_CODE_EXTS = {".md", ".json", ".jsonl", ".txt", ".yaml", ".yml", ".meta", ".uss", ".uxml", ".asset", ".prefab",
                 ".unity", ".mat", ".png", ".jpg", ".jpeg", ".wav", ".mp3", ".ttf", ".otf", ".xml", ".csv"}
NON_CODE_DIRS = {"agent", "docs", "games", "gamemaker", "plans", ".agents", ".claude", "memory", "library",
                 "projectsettings", "logs"}
GENERATED_NON_CODE_DIRS = {"library", "temp", "obj", "logs", "projectsettings", "graphify-out"}
CLI_SKIP_VAL_FLAGS = {"-e", "--regexp", "-f", "--file", "-m", "--max-count", "-a", "-b", "-c", "--context",
                      "--after-context", "--before-context", "--max-depth", "--threads", "-j", "--color", "--encoding"}
PS_SKIP_VAL_FLAGS = {"-pattern", "-context", "-encoding", "-exclude", "-depth", "-erroraction"}
PS_PATH_FLAGS = {"-path", "-literalpath"}
PS_FILTER_FLAGS = {"-filter", "-include"}


def _is_non_code_one(p):
    p = str(p or "").strip("'\"").replace("\\", "/").strip()
    if not p:
        return False
    parts = [s.lower() for s in p.split("/") if s and s not in (".", "*", "**")]
    if any(s in GENERATED_NON_CODE_DIRS for s in parts):
        return True
    ext = pathlib.PurePosixPath(p).suffix.lower()
    if ext in CODE_EXTS:
        return False
    if ext in NON_CODE_EXTS:
        return True
    if any(s.endswith("~") for s in parts):
        return False
    return any(s in NON_CODE_DIRS for s in parts)


def _is_non_code_target(raw):
    if isinstance(raw, list):
        return bool(raw) and all(_is_non_code_target(x) for x in raw)
    parts = [x for x in str(raw or "").split(",") if x.strip()]
    return bool(parts) and all(_is_non_code_one(x) for x in parts)


def _shell_pipelines(cmd):
    """[[toks_stage_0, toks_stage_1, ...], ...] giữ nguyên chuỗi trong nháy như một token và biết đoạn nào đứng sau pipe."""
    text = PS_HERE.sub(" H ", HEREDOC.sub(" H ", cmd))
    quoted = []

    def keep(m):
        quoted.append(m.group(0)[1:-1])
        return f"\x00{len(quoted) - 1}\x00"

    text = QUOTED.sub(keep, text)
    restore = lambda tok: re.sub(r"\x00(\d+)\x00", lambda m: quoted[int(m.group(1))], tok)
    pipes = []
    for stmt in GRAPHIFY_STMT_SEP.split(text):
        if not stmt.strip():
            continue
        stages = [[restore(t) for t in st.split()] for st in GRAPHIFY_PIPE_SEP.split(stmt) if st.strip()]
        if stages:
            pipes.append(stages)
    return pipes


def _shell_searches_code(cmd):
    """True khi lệnh shell tìm kiếm/quét mã nguồn (bỏ qua lệnh gọi graphify và lệnh chỉ nhắm tài liệu, dữ liệu)."""
    if not cmd:
        return False
    pipelines = _shell_pipelines(cmd)
    for stages in pipelines:
        for toks in stages:
            if toks and re.sub(r"\.exe$", "", pathlib.PurePath(toks[0]).name.lower()) == "graphify":
                return False
    for stages in pipelines:
        for stage_idx, toks in enumerate(stages):
            i = 0
            while i < len(toks):
                low_i = toks[i].lower()
                if ("=" in toks[i] and not toks[i].startswith("-")) or low_i in ("env", "sudo"):
                    i += 1
                elif low_i == "timeout":
                    i += 2 if i + 1 < len(toks) else 1
                else:
                    break
            if i >= len(toks):
                continue
            head = re.sub(r"\.exe$", "", pathlib.PurePath(toks[i]).name.lower())
            rest = toks[i + 1:]
            piped_in = stage_idx > 0
            if head in GRAPHIFY_LIST_CMDS:
                if not any(t.lower() in ("-recurse", "-r") or t.lower().startswith("-rec") for t in rest):
                    continue
                paths, filters, k = [], [], 0
                while k < len(rest):
                    t, low = rest[k], rest[k].lower()
                    if low in PS_PATH_FLAGS and k + 1 < len(rest):
                        paths.append(rest[k + 1]); k += 2
                    elif low in PS_FILTER_FLAGS and k + 1 < len(rest):
                        filters.append(rest[k + 1]); k += 2
                    elif low in PS_SKIP_VAL_FLAGS and k + 1 < len(rest):
                        k += 2
                    elif not t.startswith("-"):
                        paths.append(t); k += 1
                    else:
                        k += 1
                if filters and all(_is_non_code_target(f) for f in filters):
                    continue
                if paths and all(_is_non_code_target(p) for p in paths):
                    continue
                return True
            if head in GRAPHIFY_SEARCH_CMDS:
                is_ps = head in ("select-string", "sls")
                paths, filters, pos, has_pat, after_dd, k = [], [], [], False, False, 0
                while k < len(rest):
                    t, low = rest[k], rest[k].lower()
                    if after_dd:
                        pos.append(t); k += 1; continue
                    if t == "--":
                        after_dd = True; k += 1; continue
                    if is_ps:
                        if low == "-pattern" and k + 1 < len(rest):
                            has_pat = True; k += 2
                        elif low in PS_PATH_FLAGS and k + 1 < len(rest):
                            paths.append(rest[k + 1]); k += 2
                        elif low in PS_FILTER_FLAGS and k + 1 < len(rest):
                            filters.append(rest[k + 1]); k += 2
                        elif low in PS_SKIP_VAL_FLAGS and k + 1 < len(rest):
                            k += 2
                        elif t.startswith("-"):
                            k += 1
                        else:
                            pos.append(t); k += 1
                    else:
                        if head == "fd" and low in ("-e", "--extension") and k + 1 < len(rest):
                            filters.append("*." + rest[k + 1].lstrip(".")); k += 2
                        elif low in ("-e", "--regexp", "-f", "--file") and k + 1 < len(rest):
                            has_pat = True; k += 2
                        elif low.startswith(("--regexp=", "--file=")):
                            has_pat = True; k += 1
                        elif low in ("-g", "--glob", "--iglob") and k + 1 < len(rest):
                            if not rest[k + 1].startswith("!"):
                                filters.append(rest[k + 1])
                            k += 2
                        elif low.startswith(("--glob=", "--iglob=", "--include=")):
                            val = t.split("=", 1)[1]
                            if not val.startswith("!"):
                                filters.append(val)
                            k += 1
                        elif low in ("-t", "--type") and k + 1 < len(rest):
                            filters.append("*." + rest[k + 1].lstrip(".")); k += 2
                        elif low.startswith("--type="):
                            filters.append("*." + t.split("=", 1)[1].lstrip(".")); k += 1
                        elif low in CLI_SKIP_VAL_FLAGS and k + 1 < len(rest):
                            k += 2
                        elif t.startswith("-"):
                            k += 1
                        else:
                            pos.append(t); k += 1
                paths.extend(pos if has_pat else pos[1:])
                if piped_in and not paths and not filters:
                    continue
                if filters and all(_is_non_code_target(f) for f in filters):
                    continue
                if paths and all(_is_non_code_target(p) for p in paths):
                    continue
                return True
    return False


def _search_tool_targets_code(ev):
    args = ev.get("tool_args") or {}
    filters = [args[k] for k in ("Includes", "Extensions", "Pattern") if args.get(k)]
    if filters and all(_is_non_code_target( (["*." + str(x).lstrip(".") for x in f] if isinstance(f, list) and k == "Extensions" else f) )
                       for k in ("Includes", "Extensions", "Pattern") for f in ([args[k]] if args.get(k) else [])):
        return False
    paths = [args[k] for k in ("SearchPath", "SearchDirectory") if args.get(k)]
    if paths and all(_is_non_code_target(p) for p in paths):
        return False
    return True


def post_graphify_nudge(data):
    """Trên Antigravity, nhắc dùng `graphify query/path/explain` tối đa một lần mỗi chặng khi dự án có `graphify-out/graph.json`
    và `## graphify` trong `AGENTS.md`, tương đương `graphify hook-guard` trên Claude Code (không chặn, xếp hàng đợi `PostInvocation`)."""
    ev = _ensure_ev(data)
    if ev["harness"] != "antigravity":
        return False
    project = project_dir(ev)
    if not (project / "graphify-out" / "graph.json").is_file():
        return False
    agents_md = project / "AGENTS.md"
    if not agents_md.is_file() or not re.search(r"(?m)^## graphify\b", agents_md.read_text(encoding="utf-8", errors="replace")):
        return False
    if ev["tool_kind"] == "search" and _search_tool_targets_code(ev):
        detail = ev["raw_tool"]
    elif ev["tool_kind"] == "shell" and _shell_searches_code(ev["shell_command"]):
        detail = ev["shell_command"]
    else:
        return False
    if not first_time(ev, "graphify-nudge", "stretch"):
        return False
    return emit_post_notice(
        ev, "graphify-nudge", detail,
        "Dự án có `graphify-out/graph.json`: với câu hỏi về codebase, ưu tiên chạy "
        "`graphify query \"<câu hỏi>\"` / `graphify path` / `graphify explain` trước khi grep hoặc quét file thô (`AGENTS.md` › graphify).")


# ---------- dừng lượt ----------

def compiled(data, path):
    """Unity chỉ compile file dưới `Assets/`, `Packages/` của dự án, trừ thư mục đuôi `~`. File khác (script probe trong
    `docs/`, script ở thư mục tạm) không vào assembly nào: verify không nói gì về nó, nhắc chạy là báo giả."""
    try:
        parts = pathlib.Path(path).resolve().relative_to(project_dir(data).resolve()).parts
    except (ValueError, OSError):
        return False
    return parts[:1] in (("Assets",), ("Packages",)) and not any(part.endswith("~") for part in parts)


def alive(pid):
    """Tiến trình còn chạy. Windows không dùng os.kill(pid, 0): ở đó nó gọi TerminateProcess."""
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        ok = kernel.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel.CloseHandle(handle)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def running_verify(data):
    """Giờ bắt đầu (epoch) của lượt verify.sh đang chạy, None khi không có. Dấu do verify.sh ghi và xoá khi thoát; tiến
    trình chết không kịp xoá (kill -9) thì kiểm pid. Quá 3 giờ coi là dấu cũ: pid có thể đã bị tiến trình khác dùng lại."""
    try:
        pid, started = (int(x) for x in (state_dir(data) / "running").read_text(encoding="utf-8").split()[:2])
    except (OSError, ValueError):
        return None
    return started if time.time() - started < 3 * 3600 and alive(pid) else None


def stop(data):
    ev = _ensure_ev(data)
    if ev["stop_active"]:
        return False
    if ev["harness"] == "antigravity" and ev["termination_reason"] not in ("", "NO_TOOL_CALL"):
        return False
    log = state_dir(ev) / "agent-edits" / f"{ev['session_id']}.txt"
    if not log.exists():
        return False
    # Mốc là lượt verify chạy tới cuối gần nhất, xanh hay đỏ: agent đã có kết quả để báo. Chỉ tính lượt xanh thì fail
    # ngoài task (dữ liệu asset, test có sẵn đổi nhãn) làm hook ép chạy lại mỗi lượt dừng — đo 2026-11: 35 lần chặn/6 phiên.
    marks = [state_dir(ev) / name for name in ("last-ok", "last-run")]
    ok_time = max((m.stat().st_mtime for m in marks if m.exists()), default=0)
    stale = [p for p in log.read_text(encoding="utf-8").splitlines()
             if compiled(ev, p) and os.path.exists(p) and os.path.getmtime(p) > ok_time]
    note = ""
    started = running_verify(ev) if stale else None
    if started is not None:
        # Lượt đang chạy nền phủ file sửa trước giờ nó bắt đầu; xong thì báo agent và ghi mốc. Chặn lúc này chỉ ép agent
        # trả lời giữa lúc chờ (2026-12: bốn lần). Cùng giây với giờ bắt đầu thì chưa chắc phủ: vẫn chặn.
        uncovered = [p for p in stale if os.path.getmtime(p) >= started]
        if not uncovered:
            log_event(ev, "verify-running", " ".join(stale))
            return False
        stale = uncovered
        note = " verify.sh đang chạy nền nhưng bắt đầu trước lần sửa này, nên không phủ: chờ lượt đó xong rồi chạy lại."
    if stale:
        names = ", ".join(pathlib.Path(p).name for p in stale[:5]) + (" …" if len(stale) > 5 else "")
        return emit_stop(
            ev, "verify-stale", " ".join(stale),
            f"Có {len(stale)} file .cs sửa sau lần verify.sh cuối ({names}). Chạy compile-check "
            "(`verify.sh` theo lệnh của dự án) và dán dòng kết quả vào báo cáo; không chạy được "
            "(Editor đóng, thiếu builder) thì nói rõ là chưa kiểm." + note)
    return False


# ---------- cài vào dự án ----------

HOOKS = [  # (sự kiện, matcher, timeout giây); mọi sự kiện gọi cùng một lệnh cho Claude Code
    ("SessionStart", "startup|compact", 10),
    ("PreToolUse", "Bash|PowerShell|Edit|MultiEdit|Write|mcp__.*[Uu]nity.*", 30),
    ("PostToolUse", "Edit|MultiEdit|Write|mcp__.*[Uu]nity.*", 10),
    ("Stop", None, 10),
]
AGY_TOOL_MATCHER = "run_command|edit_file|write_file|call_mcp_tool|mcp_.*[Uu]nity.*"
AGY_POST_MATCHER = AGY_TOOL_MATCHER + "|grep_search|find_by_name"
STUB_TAIL = "; file này chỉ để agent tìm thấy"
LEGACY_STUB_TAIL = "; file này chỉ để Claude Code tìm thấy"
STUB_MARK = "Bản gốc nằm trong Horcrux" + STUB_TAIL
EXT_RULE_MARK = "<!-- managed by horcrux agent_hooks.py -->"
# Mỗi lần gọi model gửi lại cả context: phiên dài trung vị 200–540k token × 350–420 lần gọi là ~2/3 hạn mức (đo 2026-11,
# 12 phiên). Compact ở cửa sổ 300k giữ context dưới đó; dự án đã tự đặt giá trị khác thì giữ.
ENV_DEFAULTS = {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "300000"}


def ext_slug(root, manifest):
    raw = (manifest.get("name") or root.parent.name).lower()
    return re.sub(r"[^a-z0-9-]+", "-", raw).strip("-") or "ext"


def agent_rel(project):
    return rel(AGENT, project)


def text_edit_rel(project):
    return rel(AGENT.parent / "Editor" / "TextEdit" / "Tools~" / "text_edit.py", project)


def rel(path, project):
    try:
        return pathlib.Path(os.path.relpath(path, project)).as_posix()
    except ValueError:
        return pathlib.Path(path).resolve().as_posix()


def stub_text(name, desc, files, mark):
    listed = ", ".join(f"`{f}`" for f in files[:-1]) + f" và\n`{files[-1]}`"
    return (f"---\nname: {name}\ndescription: {desc}\n---\n\n"
            f"Đọc toàn bộ {listed} (nếu có) rồi làm theo. {mark}\nskill, không chép nội dung.\n")


def wanted_stubs(project, exts):
    """{tên skill: nội dung file mồi} của Horcrux và mọi phần mở rộng. Skill của Horcrux đọc kèm memory cùng tên mà
    phần mở rộng đặt ở `Agent/Memory/` của nó; skill của phần mở rộng đọc memory dự án ở thư mục manifest khai."""
    a, want = agent_rel(project), {}
    for skill in sorted((AGENT / "Skills").glob("*/SKILL.md")):
        name = skill.parent.name
        files = [f"{a}/Skills/{name}/SKILL.md", f"{a}/Memory/{name}.md"]
        files += [f"{rel(root, project)}/Memory/{name}.md" for root, _ in exts if (root / "Memory" / f"{name}.md").exists()]
        want[name] = (skill, files + [f"docs/agent-memory/{name}.md"], STUB_MARK)
    for root, manifest in exts:
        e, memory = rel(root, project), manifest.get("project_memory", "docs/agent-memory")
        mark = f"Bản gốc nằm trong phần mở rộng {manifest['name']}" + STUB_TAIL
        for skill in sorted(root.glob("Skills/*/SKILL.md")):
            name = skill.parent.name
            files = [f"{e}/Skills/{name}/SKILL.md", f"{e}/Memory/{name}.md", f"{memory}/{name}.md"]
            want.setdefault(name, (skill, files, mark))
    out = {}
    for name, (skill, files, mark) in want.items():
        desc = re.search(r"^description: (.*)$", skill.read_text(encoding="utf-8"), re.M).group(1)
        out[name] = stub_text(name, desc, files, mark)
    return out


HOOK_SCRIPT = re.compile(r"os\.environ\['CLAUDE_PROJECT_DIR'\]\+'/([^']+)'")


def hook_command(script):
    # Claude Code chạy hook bằng bash hoặc PowerShell tuỳ bản và máy: `$CLAUDE_PROJECT_DIR` trong PowerShell là biến
    # rỗng, python không mở được file thì thoát mã 2, mà mã 2 là "chặn" — mọi lệnh của agent bị chặn. Đọc biến môi
    # trường trong Python thì hai shell như nhau; thiếu file thì FileNotFoundError, mã 1, không chặn.
    return (f"python -X utf8 -I -c \"import os,runpy;runpy.run_path("
            f"os.environ['CLAUDE_PROJECT_DIR']+'/{script}',run_name='__main__')\"")


def agy_hook_command(script):
    # Antigravity luôn chạy hook với CWD là thư mục chứa hooks.json (`.agents/`), nên `..` luôn là gốc dự án.
    target = script if (script.startswith("/") or (len(script) >= 2 and script[1] == ":")) else f"../{script}"
    return f'python -X utf8 -I "{target}"'


def wanted_hooks(project, exts):
    """[(sự kiện, matcher, timeout, script từ gốc dự án)]: hook của Horcrux, rồi hook mỗi phần mở rộng khai."""
    own = f"{agent_rel(project)}/Tools~/agent_hooks.py"
    out = [(event, matcher, timeout, own) for event, matcher, timeout in HOOKS]
    for root, manifest in exts:
        out += [(h["event"], h.get("matcher"), h.get("timeout", 10), f"{rel(root, project)}/{h['script']}")
                for h in manifest.get("hooks", [])]
    return out


def merge_hooks(settings, wanted, project):
    """Mỗi (sự kiện, script) đúng một dòng lệnh. Dòng lệnh cùng dạng mà script đã mất, hoặc là script đang quản mà sự
    kiện không còn khai, thì gỡ; hook dạng khác giữ nguyên."""
    hooks = settings.setdefault("hooks", {})
    managed = {script for _, _, _, script in wanted}
    keep = {(event, script) for event, _, _, script in wanted}

    def stays(event, hook):
        m = HOOK_SCRIPT.search(hook.get("command", ""))
        if not m:
            return True
        return (event, m.group(1)) in keep if m.group(1) in managed else (project / m.group(1)).exists()

    for event, groups in list(hooks.items()):
        for group in groups:
            group["hooks"] = [h for h in group.get("hooks", []) if stays(event, h)]
        hooks[event] = [g for g in groups if g.get("hooks")]
        if not hooks[event]:
            del hooks[event]
    for event, matcher, timeout, script in wanted:
        groups = hooks.setdefault(event, [])
        want = {"type": "command", "command": hook_command(script), "timeout": timeout}
        mine = [(g, h) for g in groups for h in g.get("hooks", [])
                for m in [HOOK_SCRIPT.search(h.get("command", ""))] if m and m.group(1) == script]
        if not mine:
            groups.append({"matcher": matcher, "hooks": [want]} if matcher else {"hooks": [want]})
            continue
        group, hook = mine[0]
        hook.clear()
        hook.update(want)
        if matcher:
            group["matcher"] = matcher
        else:
            group.pop("matcher", None)
    return settings


def merge_agy_hooks(existing, project, exts):
    """Quản lý khối `horcrux` và `horcrux-ext-<slug>` trong `.agents/hooks.json`; giữ nguyên mọi key khác."""
    out = {k: v for k, v in existing.items() if k != "horcrux" and not k.startswith("horcrux-ext-")}
    own_cmd = agy_hook_command(f"{agent_rel(project)}/Tools~/agent_hooks.py")
    out["horcrux"] = {
        "SessionStart": [{"type": "command", "command": own_cmd, "timeout": 10}],
        "PreToolUse": [{"matcher": AGY_TOOL_MATCHER, "hooks": [{"type": "command", "command": own_cmd, "timeout": 30}]}],
        "PostToolUse": [{"matcher": AGY_POST_MATCHER, "hooks": [{"type": "command", "command": own_cmd, "timeout": 10}]}],
        "PostInvocation": [{"type": "command", "command": own_cmd, "timeout": 10}],
        "Stop": [{"type": "command", "command": own_cmd, "timeout": 10}],
    }
    for root, manifest in exts:
        spec = {}
        for h in manifest.get("hooks", []):
            if h.get("antigravity") is False or (
                not h.get("antigravity") and not h.get("antigravity_matcher") and not h.get("antigravity_event")
            ):
                continue
            ev = h.get("antigravity_event") or h["event"]
            handler = {"type": "command", "command": agy_hook_command(f"{rel(root, project)}/{h['script']}"),
                       "timeout": h.get("timeout", 10)}
            if ev in ("PreToolUse", "PostToolUse"):
                matcher = h.get("antigravity_matcher") or h.get("matcher") or ".*"
                spec.setdefault(ev, []).append({"matcher": matcher, "hooks": [handler]})
            else:
                spec.setdefault(ev, []).append(handler)
        if spec:
            out[f"horcrux-ext-{ext_slug(root, manifest)}"] = spec
    return out


def registered(project, add=None):
    """(phần mở rộng đã đăng ký kèm `add`, nội dung sổ mới cần ghi hoặc None, đường dẫn sổ cũ cần xoá hoặc None)."""
    src = check_agent.registry_path(project)
    dest = project / check_agent.REGISTRY
    legacy = project / check_agent.LEGACY_REGISTRY
    old = json.loads(src.read_text(encoding="utf-8")) if src else {}
    paths = list(old.get("extensions", []))
    if add and rel(pathlib.Path(add).resolve(), project) not in paths:
        paths.append(rel(pathlib.Path(add).resolve(), project))
    need_write = (paths != old.get("extensions", [])) or (src == legacy and legacy.exists())
    text = json.dumps({**old, "extensions": paths}, indent=2) + "\n" if need_write else None
    drop_legacy = legacy if (legacy.exists() and legacy != dest) else None
    exts = [(project / path, json.loads((project / path / "extension.json").read_text(encoding="utf-8")))
            for path in paths]
    return exts, text, drop_legacy


def horcrux_copies(project, exts):
    """Các bản Horcrux Unity sẽ compile trong dự án: bản này, `Assets/Horcrux`, bản lồng cạnh `Agent/` phần mở rộng.
    Hai bản là hai assembly `com.horcrux.editor`, Unity từ chối cả hai."""
    spots = {AGENT.parent.resolve(), (project / "Assets" / "Horcrux").resolve()}
    spots |= {(root.parent / "Horcrux").resolve() for root, _ in exts}
    return sorted(s for s in spots if (s / "Editor" / "com.horcrux.editor.asmdef").exists())


def advisories_for(project, exts):
    """[(mã, lời cảnh báo)] cho file thủ công `install` không tự ghi đè."""
    adv = []
    agents_md = project / "AGENTS.md"
    claude_md = project / "CLAUDE.md"
    agents_text = agents_md.read_text(encoding="utf-8", errors="replace") if agents_md.exists() else ""
    claude_text = claude_md.read_text(encoding="utf-8", errors="replace") if claude_md.exists() else ""
    if not agents_md.exists():
        adv.append(("missing-agents-md", "Thiếu `AGENTS.md` ở gốc dự án — Antigravity không đọc `CLAUDE.md` (xem `Agent/SETUP.md` › 1)."))
    elif not claude_md.exists() or "@AGENTS.md" not in claude_text:
        adv.append(("missing-claude-bridge", "`CLAUDE.md` chưa nhập `@AGENTS.md` — Claude Code và Antigravity có thể đọc khác luật."))
    for root, manifest in exts:
        entry_rel = rel(root / manifest["entry"], project)
        if claude_md.exists() and f"@{entry_rel}" not in claude_text:
            adv.append(("missing-claude-ext", f"`CLAUDE.md` chưa có `@{entry_rel}` cho phần mở rộng `{manifest['name']}`."))
    if re.search(r"(?m)^## graphify\b", agents_text):
        conflicts = [p for p in (".agents/rules/graphify.md", ".agents/workflows/graphify.md") if (project / p).exists()]
        cl_sub = project / ".claude" / "CLAUDE.md"
        if cl_sub.exists() and "graphify" in cl_sub.read_text(encoding="utf-8", errors="replace").lower():
            conflicts.append(".claude/CLAUDE.md")
        if conflicts:
            adv.append(("graphify-conflict",
                        f"Xung đột graphify: đã có `## graphify` trong `AGENTS.md` nhưng còn {', '.join(f'`{c}`' for c in conflicts)} — xoá các file này để Claude và Antigravity nạp cùng một nguồn."))
    return adv


def plan(project, add=None):
    """(acts, advisories): `acts` là [(việc, đường dẫn, nội dung hoặc None khi xoá)] để đồng bộ `.claude/` và `.agents/`."""
    acts = []
    exts, registry_text, drop_legacy = registered(project, add)
    if registry_text:
        acts.append(("đăng ký", project / check_agent.REGISTRY, registry_text))
    if drop_legacy:
        acts.append(("xoá cũ", drop_legacy, None))

    want = wanted_stubs(project, exts)
    for skills_dir in (project / ".claude" / "skills", project / ".agents" / "skills"):
        for name, text in want.items():
            stub = skills_dir / name / "SKILL.md"
            if not stub.exists():
                acts.append(("tạo", stub, text))
            elif stub.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
                acts.append(("cập nhật", stub, text))
        if skills_dir.exists():
            for stub in sorted(skills_dir.glob("*/SKILL.md")):
                body = stub.read_text(encoding="utf-8")
                if stub.parent.name not in want and (STUB_TAIL in body or LEGACY_STUB_TAIL in body):
                    acts.append(("xoá", stub, None))

    # File rule riêng mỗi phần mở rộng dưới `.agents/rules/` (mỗi file một trần 24 KB độc lập của Antigravity).
    rules_dir = project / ".agents" / "rules"
    want_rules = {}
    for root, manifest in exts:
        slug = ext_slug(root, manifest)
        entry_rel = rel(root / manifest["entry"], project)
        want_rules[f"horcrux-ext-{slug}.md"] = (
            f"---\ntrigger: always_on\n---\n{EXT_RULE_MARK}\n@[{manifest['name']}](../../{entry_rel})\n"
        )
        sub_agents = root.parent / "AGENTS.md"
        if sub_agents.is_file() and sub_agents.resolve() != (project / "AGENTS.md").resolve():
            sub_rel = rel(sub_agents, project)
            want_rules[f"horcrux-ext-{slug}-repo.md"] = (
                f"---\ntrigger: always_on\n---\n{EXT_RULE_MARK}\n@[{manifest['name']}-repo](../../{sub_rel})\n"
            )
    for fname, text in sorted(want_rules.items()):
        rf = rules_dir / fname
        if not rf.exists():
            acts.append(("tạo", rf, text))
        elif rf.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            acts.append(("cập nhật", rf, text))
    if rules_dir.exists():
        for rf in sorted(rules_dir.glob("horcrux-ext-*.md")):
            if rf.name not in want_rules and EXT_RULE_MARK in rf.read_text(encoding="utf-8"):
                acts.append(("xoá", rf, None))

    path = project / ".claude" / "settings.json"
    raw = path.read_bytes().decode("utf-8-sig") if path.exists() else ""  # read_text nuốt \r\n, mất kiểu xuống dòng gốc
    old = json.loads(raw) if raw.strip() else {}
    new = merge_hooks(json.loads(json.dumps(old)), wanted_hooks(project, exts), project)
    env = new.setdefault("env", {})
    for key, value in ENV_DEFAULTS.items():
        env.setdefault(key, value)
    if new != old:
        text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
        acts.append(("ghi hook, env", path, text.replace("\n", "\r\n") if "\r\n" in raw else text))

    agy_path = project / ".agents" / "hooks.json"
    agy_raw = agy_path.read_bytes().decode("utf-8-sig") if agy_path.exists() else ""
    agy_old = json.loads(agy_raw) if agy_raw.strip() else {}
    agy_new = merge_agy_hooks(json.loads(json.dumps(agy_old)), project, exts)
    if agy_new != agy_old:
        text = json.dumps(agy_new, indent=2, ensure_ascii=False) + "\n"
        acts.append(("ghi hook agy", agy_path, text.replace("\n", "\r\n") if "\r\n" in agy_raw else text))

    return acts, advisories_for(project, exts)


def act_diff(path, text):
    """Dòng `+`/`-` của mục sắp ghi đè file đang có; mục tạo mới, xoá thì tên việc đã nói đủ."""
    if text is None or not path.exists():
        return []
    old = path.read_bytes().decode("utf-8-sig")
    return list(difflib.unified_diff(old.splitlines(), text.splitlines(), lineterm="", n=2))[2:]


def install(check, add=None):
    project = project_dir({})
    acts, advisories = plan(project, add)
    copies = horcrux_copies(project, registered(project, add)[0])
    if len(copies) > 1:
        print("HAI BẢN HORCRUX trong một dự án:", ", ".join(rel(c, project) for c in copies),
              "— giữ một bản (bản lồng thì không checkout submodule đó) rồi cài lại.")
        return 1
    for verb, path, text in acts:
        print(f"{verb:12} {path.relative_to(project).as_posix()}")
        for line in act_diff(path, text):
            print("    " + line)
    for _, msg in advisories:
        print(f"cảnh báo:    {msg}")
    if check:
        print("lệch:", len(acts))
        return 1 if acts else 0
    for verb, path, text in acts:
        if text is None:
            path.unlink()
            if not any(path.parent.iterdir()):
                path.parent.rmdir()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8"))
    print("đã cài:", len(acts), "thay đổi" if acts else "(đã khớp)")
    return 0


def reread_list(project):
    a = agent_rel(project)
    files = [f"{a}/horcrux.md"]
    for name in check_agent.ALWAYS:
        files += [f"{a}/Rules/{name}/RULE.md", f"{a}/Memory/{name}.md", f"docs/agent-memory/{name}.md"]
    return [f for f in files if (project / f).exists()]


def shell_hint(project):
    """Hai luật shell hook chặn nhiều nhất, nhắc trước khi agent vấp. Đo 2026-12 trên hook-log 14 ngày của một dự án: 430
    trong 493 lần chặn của các luật shell là lần đầu của phiên (189) hoặc lần đầu sau một lần compact (241), mỗi lần tốn
    một lượt gọi."""
    return ("Lệnh shell — hook chặn lệnh sai (`workflow` › tra cứu › Shell trên Windows):\n"
            "- lệnh kiểm (`verify.sh`, `check_agent.py`, `selftest`, …) chạy riêng, không nối `| tail`, `| head`, "
            "`| grep`: cần lọc thì ghi output ra file rồi đọc file.\n"
            f"- thay chuỗi trong file bằng công cụ sửa file hoặc `{text_edit_rel(project)}`, không viết script Python thay chuỗi "
            "rồi ghi file.")


def compact_notice(project, count):
    """Lời nhắc sau compact, chung cho hai harness. `count`: số lần compact của phiên tính cả lần này; từ lần thứ hai
    thêm một câu, vì compact lặp lại là dấu hiệu phiên đã dài và mỗi lần lại trả giá đọc lại nền. Kết bằng lời nhắc
    shell: bản tóm sau compact không giữ nó."""
    msg = ("Phiên vừa compact: nội dung luật trong context chỉ còn bản tóm tắt. Trước bước tiếp, đọc lại trọn "
           + ", ".join(f"`{f}`" for f in reread_list(project))
           + ", và chỉ rule, skill (kèm memory) của đúng miền đang sửa tiếp (không đọc lại miền của các bước trước đã xong).")
    if count >= 2:
        msg += (f" Phiên đã compact {count} lần: ở cổng ra kế tiếp, phần còn lại nhiều lượt thì đề xuất phiên mới kèm "
                "brief (`workflow` › Chia phiên).")
    return msg + "\n" + shell_hint(project)


def bump_compact_count(ev):
    """Claude Code: số lần compact của phiên, tính cả lần này; mỗi phiên một file đếm. Antigravity đếm `CHECKPOINT`
    trong transcript (`check_agy_compact`)."""
    safe = re.sub(r"[^\w.-]", "_", ev.get("session_id") or "unknown")
    count_f = state_dir(ev) / "compact-count" / f"{safe}.txt"
    try:
        count = int(count_f.read_text(encoding="utf-8")) + 1
    except (OSError, ValueError):
        count = 1
    try:
        count_f.parent.mkdir(parents=True, exist_ok=True)
        count_f.write_text(str(count), encoding="utf-8")
    except OSError:
        pass
    return count


def session_start(data):
    ev = _ensure_ev(data)
    if ev["is_subagent"]:
        return False
    project = project_dir(ev)
    if ev["harness"] == "claude" and ev["source"] == "compact":
        # Luật đọc bằng Read chỉ còn bản tóm tắt sau compact; CLAUDE.md thì được nạp lại nguyên văn.
        count = bump_compact_count(ev)
        mark_reread_pending(ev)
        log_event(ev, "compact-reread", f"lần {count}")
        return emit_session_start(ev, compact_notice(project, count), show_user=False)
    acts, advisories = plan(project)
    parts = []
    if acts:
        log_event(ev, "install-drift", ", ".join(f"{v} {p.name}" for v, p, _ in acts))
        what = ", ".join(f"{verb} {path.relative_to(project).as_posix()}" for verb, path, _ in acts[:4])
        parts.append(f"Bộ Agent của dự án lệch Horcrux ({len(acts)} mục: {what}{' …' if len(acts) > 4 else ''}). Chạy "
                     f"`python -X utf8 -I {agent_rel(project)}/Tools~/agent_hooks.py install` rồi commit phần đổi.")
    active_codes = {"graphify-conflict"} | (
        {"missing-agents-md"} if ev["harness"] == "antigravity" else {"missing-claude-bridge", "missing-claude-ext"})
    shown_adv = [(code, msg) for code, msg in advisories if code in active_codes]
    if shown_adv:
        log_event(ev, "setup-advisory", ", ".join(code for code, _ in shown_adv))
        parts.extend(msg for _, msg in shown_adv)
    # Claude bỏ qua phiên resume; Antigravity dùng first_time để không tiêm lặp nếu SessionStart phát lại trong cùng phiên.
    want_hint = (ev["source"] != "resume") if ev["harness"] == "claude" else first_time(ev, "shell-hint", "start")
    hint = shell_hint(project) if want_hint else ""
    if parts:
        return emit_session_start(ev, "\n".join(parts), show_user=True, agent_only=hint)
    return emit_session_start(ev, hint, show_user=False) if hint else False


def _rmtree(path):
    """Xoá cây thư mục tạm kể cả file `.git/objects/*` mang cờ read-only trên Windows."""
    import shutil
    p = pathlib.Path(path)
    if not p.exists():
        return

    def _clear_ro(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=_clear_ro)
    else:
        shutil.rmtree(p, onerror=_clear_ro)


def selftest():
    """Dự án tạm: bản chép `Agent/` này trong repo git riêng, cộng một phần mở rộng đã đăng ký có `Memory/workflow.md`
    vượt trần và mang con trỏ hụt — cùng đường dẫn tương đối với file Horcrux sắp commit. Commit file Horcrux phải qua;
    chính file Horcrux vượt trần thì phải chặn. Gọi thẳng lệnh kiểm và lọc lỗi, không ghi `hook-log.jsonl`."""
    import shutil
    import tempfile
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        project = tmp / "zzhookproj"
        (project / "ProjectSettings").mkdir(parents=True)
        top = project / "Assets" / "Horcrux"
        shutil.copytree(AGENT, top / "Agent", ignore=shutil.ignore_patterns("__pycache__"))
        ext = project / "Assets" / "Ext" / "Agent"
        (ext / "Memory").mkdir(parents=True)
        (ext / "Tools~").mkdir()
        (project / ".claude").mkdir()
        (project / ".claude" / "horcrux.json").write_text(json.dumps({"extensions": ["Assets/Ext/Agent"]}), "utf-8")
        (ext / "extension.json").write_text(json.dumps({"name": "ext", "entry": "entry.md",
                                                        "check": "Tools~/check.py all"}), "utf-8")
        (ext / "entry.md").write_text("# entry\n", "utf-8")
        # lệnh kiểm riêng của phần mở rộng: in trần vượt theo đường dẫn dưới Agent/ của nó, như check_agent của Horcrux
        (ext / "Tools~" / "check.py").write_text(
            "import pathlib, sys\nsys.stdout.reconfigure(encoding='utf-8')\n"
            "root = pathlib.Path(__file__).resolve().parent.parent\nbad = 0\n"
            "for f in sorted((root / 'Memory').glob('*.md')):\n"
            "    size = len(f.read_bytes()); over = size > 9 * 1024; bad += over\n"
            "    print(f\"{size:7d}           {'VƯỢT TRẦN' if over else ''} Memory/{f.name}\")\n"
            "print('lỗi:', bad)\nsys.exit(1 if bad else 0)\n", "utf-8")
        big = "# workflow — kinh nghiệm\n\n`workflow` › Mục không có\n" + "x" * (check_agent.CEIL["memory"] + 300) + "\n"
        (ext / "Memory" / "workflow.md").write_text(big, "utf-8")
        own = top / "Agent" / "Memory" / "workflow.md"
        own.write_text("# workflow — kinh nghiệm\n", "utf-8")
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", "-C", str(top), *args], check=True, capture_output=True)
        bad = []
        check = agent_check_command(top)
        errs = agent_errors(top, [own], check)
        if errs:
            bad.append("lỗi của phần mở rộng chặn commit file Horcrux cùng đường dẫn: " + " | ".join(errs))
        own.write_text(big, "utf-8")
        if not any("VƯỢT TRẦN" in e for e in agent_errors(top, [own], check)):
            bad.append("file Horcrux vượt trần mà không bị chặn")
        (project / "Assets").mkdir(exist_ok=True)
        leak_doc = top / "docs" / "Leak.md"
        leak_doc.parent.mkdir(parents=True, exist_ok=True)
        leak_doc.write_text("Nhắc tên dự án zzhookproj trong tài liệu Horcrux.\n", "utf-8")
        light = agent_check_command(top, [leak_doc])
        if light[1] != "leaks" or agent_check_command(top, [leak_doc, own])[1] != "all" or agent_check_command(top, [top])[1] != "all":
            bad.append(f"chọn sai lệnh kiểm theo pathspec: {light}")
        if not any("TÊN DỰ ÁN TRONG HORCRUX" in e for e in agent_errors(top, [leak_doc], light)):
            bad.append("commit file ngoài Agent/ chứa tên dự án không bị chặn")
        bad += selftest_git_rules(top, leak_doc)
        leak_doc.unlink()
        bad += selftest_hand_replace() + selftest_check_pipe(project) + selftest_editor_setting(project) + selftest_stop(project)
        bad += selftest_eol_churn(tmp) + selftest_install_drift_commit(tmp)
        bad += selftest_git_dir(top)
        bad += selftest_antigravity_pre_shell(project) + selftest_antigravity_dev_only(top, project)
        bad += selftest_antigravity_post_queue(project) + selftest_antigravity_compact(project) + selftest_antigravity_stop(project)
        bad += selftest_claude_compact(project) + selftest_shell_hint(project)
        bad += selftest_claude_reread(project) + selftest_antigravity_reread(project)
        bad += selftest_antigravity_graphify_nudge(tmp)
        bad += selftest_dual_install_and_advisories(tmp)
        bad += selftest_cli_invocation()
    finally:
        _rmtree(tmp)
    for b in bad:
        print("SAI", b)
    print("selftest:", "OK" if not bad else f"{len(bad)} ca sai")
    return 1 if bad else 0


def _run_hook(payload):
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        handle_event(payload)
    return buf.getvalue().strip()


def selftest_antigravity_pre_shell(project):
    bad = []
    base = {"hookEventName": "PreToolUse", "conversationId": "agy-sh", "cwd": str(project),
            "workspacePaths": [str(project)]}
    out = _run_hook({**base, "toolCall": {"id": "c1", "name": "run_command", "args": {"CommandLine": "git add -A"}}})
    res = json.loads(out) if out else {}
    if res.get("decision") != "deny" or "hookSpecificOutput" in res or not res.get("reason"):
        bad.append(f"agy git add -A output sai: {out[:160]}")
    # hand-replace chặn lần đầu, lần hai cho qua
    hr = "python -c \"import pathlib; p=pathlib.Path('a'); p.write_text(p.read_text().re" + "place('x','y'))\""
    out1 = _run_hook({**base, "toolCall": {"id": "c3", "name": "run_command", "args": {"CommandLine": hr}}})
    out2 = _run_hook({**base, "toolCall": {"id": "c4", "name": "run_command", "args": {"CommandLine": hr}}})
    if json.loads(out1 or "{}").get("decision") != "deny" or out2 != "{}":
        bad.append(f"agy hand-replace sai: {out1[:80]} | {out2[:80]}")
    return bad


def selftest_antigravity_dev_only(top, project):
    bad = []
    hx = top / "Agent" / "horcrux.md"
    base = {"hookEventName": "PreToolUse", "conversationId": "agy-dev", "cwd": str(project),
            "workspacePaths": [str(project)]}
    dev_line = check_agent.dev_block(hx.read_text(encoding="utf-8")).splitlines()[2]
    # 1. edit_file single Target/Replacement sửa mục dev-only -> deny
    o1 = _run_hook({**base, "toolCall": {"id": "e1", "name": "edit_file",
                                         "args": {"Path": str(hx), "Target": dev_line, "Replacement": "- bị sửa"}}})
    if json.loads(o1 or "{}").get("decision") != "deny":
        bad.append(f"agy edit_file single không chặn dev-only: {o1[:120]}")
    # 2. edit_file Edits mảng, mục thứ hai đụng dev-only -> deny
    o2 = _run_hook({**base, "toolCall": {"id": "e2", "name": "edit_file",
                                         "args": {"Path": str(hx), "Edits": [
                                             {"Target": "# horcrux.md", "Replacement": "# horcrux.md"},
                                             {"Target": dev_line, "Replacement": "- sửa 2"}]}}})
    if json.loads(o2 or "{}").get("decision") != "deny":
        bad.append(f"agy edit_file Edits không chặn dev-only: {o2[:120]}")
    # 3. write_file Overwrite=True xoá khối dev-only -> deny; Append=True sau END -> allow; Append làm đổi khối dev -> deny
    o3 = _run_hook({**base, "toolCall": {"id": "e3", "name": "write_file",
                                         "args": {"Path": str(hx), "Content": "# mất khối dev\n", "Overwrite": True}}})
    if json.loads(o3 or "{}").get("decision") != "deny":
        bad.append(f"agy write_file không chặn dev-only: {o3[:120]}")
    o3b = _run_hook({**base, "toolCall": {"id": "e3b", "name": "write_file",
                                          "args": {"Path": str(hx), "Content": "\n", "Append": True}}})
    if o3b != "{}":
        bad.append(f"agy write_file Append sau END bị chặn oan: {o3b[:120]}")
    # Nếu file đang kết thúc bên trong khối dev-only (thiếu END), Append nối thêm chữ vào dev-only phải bị chặn
    hx_orig = hx.read_text(encoding="utf-8")
    try:
        hx.write_text(hx_orig.replace("<!-- DEVELOPER-ONLY: END -->", ""), encoding="utf-8")
        o3c = _run_hook({**base, "toolCall": {"id": "e3c", "name": "write_file",
                                              "args": {"Path": str(hx), "Content": "- thêm lén\n<!-- DEVELOPER-ONLY: END -->\n",
                                                       "Append": True}}})
        if json.loads(o3c or "{}").get("decision") != "deny":
            bad.append(f"agy write_file Append vào khối dev-only không chặn: {o3c[:120]}")
    finally:
        hx.write_text(hx_orig, encoding="utf-8")
    # Claude: cùng luật, payload khác. Thư mục dự án đặt về cây tạm, không thì lần chặn ghi vào hook-log của dự án thật
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    try:
        for new, want in (("- bị sửa", True), (dev_line, False)):
            out = _run_hook({"hook_event_name": "PreToolUse", "session_id": "cl-dev", "cwd": str(project),
                             "tool_name": "Edit",
                             "tool_input": {"file_path": str(hx), "old_string": dev_line, "new_string": new}})
            if ('"deny"' in out) != want:
                bad.append(f"claude Edit dev-only {'không chặn' if want else 'chặn oan'}: {out[:120]}")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    # 4. edit_file ngoài khối dev-only -> allow ({})
    o4 = _run_hook({**base, "toolCall": {"id": "e4", "name": "edit_file",
                                         "args": {"Path": str(hx), "Target": "# horcrux.md", "Replacement": "# horcrux.md"}}})
    if o4 != "{}":
        bad.append(f"agy edit_file ngoài dev-only bị chặn oan: {o4[:120]}")
    return bad


def selftest_antigravity_post_queue(project):
    bad = []
    # Chuẩn bị file ProjectSettings trong repo git của project (tạo ở selftest_editor_setting hoặc tự init nếu chưa)
    ps = project / "ProjectSettings"
    ps.mkdir(exist_ok=True)
    cfg = ps / "AgyCfg.json"
    cfg.write_bytes(b'{\r\n  "on": false\r\n}\r\n')
    if not (project / ".git").exists():
        for args in (["init", "-q"], ["config", "core.autocrlf", "true"]):
            subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)
    for args in (["add", "--", "ProjectSettings/AgyCfg.json"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "agy-cfg"]):
        subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)
    # File có 12 dòng LF tracked với autocrlf=false ở file riêng để eol-churn kêu
    eol_f = project / "eol_test.txt"
    eol_f.write_bytes(b"".join(f"line {i}\n".encode() for i in range(15)))
    subprocess.run(["git", "-C", str(project), "config", "core.autocrlf", "false"], check=True, capture_output=True)
    for args in (["add", "--", "eol_test.txt"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "eol"]):
        subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)

    base = {"conversationId": "agy-q", "cwd": str(project), "workspacePaths": [str(project)],
            "transcriptPath": str(project / "fake_transcript_full.jsonl")}
    # 1. PostToolUse edit_file gây eol-churn -> trả {}, đưa vào queue
    eol_f.write_bytes(b"".join(f"line {i}\r\n".encode() for i in range(15)))
    o_eol = _run_hook({**base, "hookEventName": "PostToolUse",
                       "toolCall": {"id": "q1", "name": "edit_file", "args": {"Path": str(eol_f)}}})
    if o_eol != "{}":
        bad.append(f"agy PostToolUse eol-churn không trả {{}}: {o_eol[:120]}")
    # 2. PreToolUse + PostToolUse call_mcp_tool (unity) ghi ProjectSettings -> nối thêm notice thứ 2, vẫn trả {}
    os.utime(cfg, (1e9, 1e9))  # mtime phải khác lần ghi dưới
    _run_hook({**base, "hookEventName": "PreToolUse",
               "toolCall": {"id": "q2", "name": "call_mcp_tool",
                            "args": {"ServerName": "unity-editor", "ToolName": "set_pref"}}})
    cfg.write_bytes(b'{\n  "on": true\n}\n')
    o_mcp = _run_hook({**base, "hookEventName": "PostToolUse",
                       "toolCall": {"id": "q2", "name": "call_mcp_tool",
                                    "args": {"ServerName": "unity-editor", "ToolName": "set_pref"}}})
    if o_mcp != "{}":
        bad.append(f"agy PostToolUse call_mcp_tool không trả {{}}: {o_mcp[:120]}")
    # 3. PostInvocation pop cả 2 notice vào injectSteps.systemMessage
    o_inv = _run_hook({**base, "hookEventName": "PostInvocation"})
    res = json.loads(o_inv or "{}")
    steps = res.get("injectSteps") or []
    msg = steps[0].get("systemMessage", {}).get("systemMessage", "") if steps else ""
    if "CR cuối dòng" not in msg or "AgyCfg.json" not in msg:
        bad.append(f"agy PostInvocation thiếu một trong hai notice: {o_inv[:200]}")
    # 4. PostInvocation kế tiếp trống -> {}
    if _run_hook({**base, "hookEventName": "PostInvocation"}) != "{}":
        bad.append("agy PostInvocation lần hai không trống")
    # 5. Queue bị hỏng JSON -> fail-open trả {}
    qf = project / "Library" / "HorcruxVerify" / "pending-notices" / "agy-q" / "x.json"
    qf.parent.mkdir(parents=True, exist_ok=True)
    qf.write_text("{corrupt", encoding="utf-8")
    if _run_hook({**base, "hookEventName": "PostInvocation"}) != "{}":
        bad.append("agy PostInvocation queue hỏng JSON không fail-open")
    # 6. Kiểm agy-sessions.json đã ghi transcriptPath
    idx = project / "Library" / "HorcruxVerify" / "agy-sessions.json"
    if not idx.exists() or "agy-q" not in json.loads(idx.read_text(encoding="utf-8")):
        bad.append("agy-sessions.json không ghi conversationId")
    return bad


def selftest_check_pipe(project):
    bad = []
    cases = [
        ("bash Assets/Horcrux/Editor/CompileCheck/Tools~/verify.sh --csproj A | tail -20", True),
        ("python -X utf8 -I Assets/Horcrux/Agent/Tools~/check_agent.py all | tail -1 && git commit -m x -- a", True),
        ("python -X utf8 -I repo_audit.py selftest | grep -v ok", True),
        ("python -X utf8 -I check_agent.py selftest | Select-Object -Last 5", True),
        ("bash verify.sh --csproj A > verify.log 2>&1", False),
        ("python check_agent.py all || echo red", False),
        ("git log --oneline | head -5", False),
        ("echo 'verify.sh | tail' > note.txt", False),
        # đọc một file mang tên công cụ kiểm không phải chạy nó
        ('grep -n "def " Agent/Tools~/check_agent.py | head', False),
        ("cd Agent/Tools~ && LC_ALL=C grep -c selftest context_audit.py | tail -1", False),
        ("git log --oneline -- Agent/Tools~/agent_hooks.py | head -5", False),
        ("sed -n 1,40p mutate_check.py | grep selftest", False),
        ("n=$(grep -c selftest check_agent.py | head -1)", False),
        ("/usr/bin/grep -n def verify.sh | head -3", False),
        # chạy qua đường dẫn trong nháy, biến, lệnh bọc, hay sau một lệnh đọc trong cùng chuỗi pipe: vẫn là chạy
        ('"C:/Python/python.exe" check_agent.py all | tail -3', True),
        ("$PY mutate_check.py selftest | tail -1", True),
        ("timeout 300 python agent_hooks.py selftest | tail -2", True),
        ("PYTHONUTF8=1 python context_audit.py selftest | grep SAI", True),
        ("cat names.txt | xargs python check_agent.py | tail", True),
        # đường dẫn công cụ kiểm nằm trong nháy, `find -exec` chạy nó: vẫn là chạy
        ('python -X utf8 -I "D:/x y/Agent/Tools~/check_agent.py" all | tail -3', True),
        ("bash '$H/Editor/CompileCheck/Tools~/verify.sh' --csproj A | tail -20", True),
        ('find . -name "*.py" -exec python check_agent.py {} \\; | tail', True),
        ("find Agent -name check_agent.py -exec python {} all + | tail -3", True),
        # … còn chuỗi trong nháy chỉ nhắc tên công cụ, lệnh đọc nhận đường dẫn trong nháy, `find -exec` chạy lệnh đọc: không
        ('echo "xong verify.sh" | tail -1', False),
        ('echo "cd Tools~; bash ./verify.sh" | tail -1', False),
        ('grep -n "def " "Agent/Tools~/check_agent.py" | head', False),
        ('find . -name "*.py" -exec grep -l selftest {} + | head', False),
        ("find . -name check_agent.py | head", False),
        # xem trợ giúp của công cụ kiểm không chạy phép kiểm; cờ trợ giúp ở câu lệnh khác thì không miễn
        ("python -X utf8 -I Agent/Tools~/context_audit.py digest --help 2>&1 | head -30", False),
        ("python check_agent.py -h | head -20", False),
        ("python check_agent.py all | tail -1 && python context_audit.py -h", True),
        ("python -X utf8 -I Agent/Tools~/agent_evals.py load --harness claude | tail -3", True),
        # công cụ đa năng: lệnh truy vấn, báo cáo, cài đặt được nối pipe; chỉ lệnh kiểm mới chặn; thêm mutate.py
        ("python -X utf8 -I Agent/Tools~/context_audit.py plan --harness claude | tail -3", False),
        ("python -X utf8 -I Agent/Tools~/context_audit.py digest --session abc | head -30", False),
        ("python -X utf8 -I Agent/Tools~/context_audit.py grep foo | Select-Object -First 10", False),
        ("python -X utf8 -I Agent/Tools~/agent_hooks.py install | tail -5", False),
        ("python -X utf8 -I Agent/Tools~/agent_hooks.py install --check | tail -5", True),
        ("python -X utf8 -I repo_audit.py dupes Assets | head -20", False),
        ("python -X utf8 -I repo_audit.py commands | tail -10", True),
        ("python -X utf8 -I repo_audit.py vocab | head -10", True),
        ("python -X utf8 -I repo_audit.py pages | tail -10", True),
        ("python -X utf8 -I Tools~/mutate.py selftest | tail -5", True),
        ("python -X utf8 -I Tools~/mutate.py run | tail -5", True),
    ]
    for cmd, want in cases:
        if bool(check_pipe_hits(cmd)) != want:
            bad.append(f"check-pipe {'sót' if want else 'bắt nhầm'}: {cmd}")
    ag_out = _run_hook({"hookEventName": "PreToolUse", "conversationId": "cp1", "cwd": str(project),
                        "workspacePaths": [str(project)],
                        "toolCall": {"id": "p1", "name": "run_command",
                                     "args": {"CommandLine": "python check_agent.py all | tail -1"}}})
    if json.loads(ag_out or "{}").get("decision") != "deny":
        bad.append(f"agy PreToolUse không chặn check-pipe: {ag_out[:120]}")
    return bad


def selftest_antigravity_compact(project):
    bad = []
    tpath = project / "compact_transcript.jsonl"
    tpath.write_text(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "hi"}) + "\n", encoding="utf-8")
    base = {"conversationId": "agy-cmp", "cwd": str(project), "workspacePaths": [str(project)],
            "transcriptPath": str(tpath)}
    if _run_hook({**base, "hookEventName": "PostInvocation"}) != "{}":
        bad.append("agy compact nhắc oan khi chưa có CHECKPOINT")
    with tpath.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"step_index": 1, "source": "SYSTEM", "type": "CHECKPOINT", "content": "# compact"}) + "\n")
    o1 = _run_hook({**base, "hookEventName": "PostInvocation"})
    if "horcrux.md" not in o1 or "compact" not in o1:
        bad.append(f"agy compact không tiêm nhắc sau CHECKPOINT 1: {o1[:160]}")
    if SHELL_MARK not in o1:
        bad.append(f"agy compact: thiếu lời nhắc shell: {o1[-200:]}")
    if _run_hook({**base, "hookEventName": "PostInvocation"}) != "{}":
        bad.append("agy compact nhắc lặp khi chưa có CHECKPOINT mới")
    with tpath.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"step_index": 2, "source": "SYSTEM", "type": "CHECKPOINT", "content": "# compact 2"}) + "\n")
    o2 = _run_hook({**base, "hookEventName": "PostInvocation"})
    if "horcrux.md" not in o2:
        bad.append(f"agy compact không tiêm nhắc sau CHECKPOINT 2: {o2[:160]}")
    if "Chia phiên" in o1 or "đã compact 2 lần" not in o2 or "Chia phiên" not in o2:
        bad.append(f"agy compact: câu đề xuất phiên mới phải vắng ở lần 1, có ở lần 2: {o1[-120:]} / {o2[-160:]}")
    return bad


def selftest_claude_compact(project):
    """Claude Code: lời nhắc sau compact đếm theo phiên; câu trỏ Chia phiên chỉ có từ lần thứ hai của chính phiên đó."""
    bad = []

    def compact(session):
        out = _run_hook({"hook_event_name": "SessionStart", "source": "compact", "session_id": session,
                         "cwd": str(project)})
        return json.loads(out or "{}").get("hookSpecificOutput", {}).get("additionalContext", "")
    # file đếm nằm dưới dự án của hook: trỏ vào dự án tạm, không thì ghi vào dự án thật và lượt selftest sau đếm tiếp
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    try:
        first, second, third, other = compact("cmp-a"), compact("cmp-a"), compact("cmp-a"), compact("cmp-b")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    if not (project / "Library" / "HorcruxVerify" / "compact-count" / "cmp-a.txt").is_file():
        bad.append("claude compact: file đếm không nằm dưới dự án của hook")
    if "horcrux.md" not in first or "Chia phiên" in first:
        bad.append(f"claude compact lần 1: phải nhắc đọc lại, chưa có câu phiên mới: {first[-160:]}")
    if "horcrux.md" not in second or "đã compact 2 lần" not in second or "`workflow` › Chia phiên" not in second:
        bad.append(f"claude compact lần 2: thiếu câu đề xuất phiên mới kèm số lần: {second[-200:]}")
    if "đã compact 3 lần" not in third:
        bad.append(f"claude compact lần 3: số lần không tăng: {third[-160:]}")
    if "Chia phiên" in other:
        bad.append(f"claude compact: phiên khác bị đếm chung: {other[-160:]}")
    return bad


SHELL_MARK = "không nối `| tail`"  # câu của lời nhắc shell, để ca kiểm nhận ra nó trong output của hook


def selftest_shell_hint(project):
    """Lời nhắc shell: phiên Claude/Antigravity mới và sau compact nhận, phiên nối lại hoặc phát lại không nhận lần hai."""
    bad = []

    def start(source):
        out = _run_hook({"hook_event_name": "SessionStart", "source": source, "session_id": "hint-a", "cwd": str(project)})
        return json.loads(out or "{}").get("hookSpecificOutput", {}).get("additionalContext", "")
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    try:
        opened, resumed, compacted = start("startup"), start("resume"), start("compact")
        agy1 = _run_hook({"hookEventName": "SessionStart", "conversationId": "hint-agy", "cwd": str(project),
                          "workspacePaths": [str(project)]})
        agy2 = _run_hook({"hookEventName": "SessionStart", "conversationId": "hint-agy", "cwd": str(project),
                          "workspacePaths": [str(project)]})
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    if SHELL_MARK not in opened or "Editor/TextEdit/Tools~/text_edit.py" not in opened:
        bad.append(f"lời nhắc shell: phiên mới không nhận đủ: {opened[-200:]}")
    if SHELL_MARK in resumed:
        bad.append("lời nhắc shell: phiên nối lại nhận lần hai")
    if SHELL_MARK not in compacted or "horcrux.md" not in compacted:
        bad.append(f"lời nhắc shell: sau compact phải đi cùng lời nhắc đọc lại: {compacted[-200:]}")
    if SHELL_MARK not in agy1 or SHELL_MARK in agy2:
        bad.append(f"lời nhắc shell Antigravity: lần 1 phải có, lần 2 phải im lặng: {agy1[:120]} | {agy2[:120]}")
    return bad


def _denied(payload):
    out = json.loads(_run_hook(payload) or "{}")
    return out.get("decision") == "deny" or out.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"


def selftest_claude_reread(project):
    """Sau compact: sửa file bị chặn tới khi transcript có lần đọc trọn `horcrux.md` kèm kết quả, đứng sau lần compact cuối."""
    bad, tpath = [], project / "reread_transcript.jsonl"
    base = {"session_id": "rr-a", "cwd": str(project), "transcript_path": str(tpath)}
    edit = {**base, "hook_event_name": "PreToolUse", "tool_name": "Write",
            "tool_input": {"file_path": str(project / "a.md"), "content": "x"}}
    start = {**base, "hook_event_name": "SessionStart", "source": "compact"}
    pending = project / "Library" / "HorcruxVerify" / "reread-pending" / "rr-a.txt"

    def add(*lines):
        with tpath.open("a", encoding="utf-8") as f:
            f.writelines(json.dumps(x) + "\n" for x in lines)

    def use(cid, **extra):
        return {"type": "assistant", "message": {"id": cid, "content": [
            {"type": "tool_use", "id": cid, "name": "Read", "input": {"file_path": str(AGENT / "horcrux.md"), **extra}}]}}

    def result(cid):
        return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": cid, "content": "# horcrux"}]}}

    def expect(want, label, payload=edit):
        if _denied(payload) != want:
            bad.append(f"claude đọc lại nền: {label}: phải {'chặn' if want else 'qua'}")

    boundary = {"type": "system", "subtype": "compact_boundary"}
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    try:
        add(use("r0"), result("r0"))
        expect(False, "phiên chưa compact")
        add(boundary)
        _run_hook(start)
        expect(True, "chỉ đọc trước compact")
        expect(False, "subagent của phiên đang nợ", {**edit, "agent_id": "sub-1"})
        expect(False, "phiên khác", {**edit, "session_id": "rr-b"})
        add(use("r1", limit=20), result("r1"))
        expect(True, "mới đọc một đoạn")
        add(use("r2"))
        expect(True, "lần đọc chưa có kết quả")
        add(result("r2"))
        expect(False, "đã đọc trọn")
        if pending.exists():
            bad.append("claude đọc lại nền: đọc rồi mà còn ghi nợ, mỗi lần sửa lại phân tích transcript")
        add(boundary)
        _run_hook(start)
        for i in range(REREAD_DENY_MAX):
            expect(True, f"compact lần hai, lần sửa {i + 1}")
        expect(False, "quá số lần chặn")
        _run_hook(start)
        expect(False, "không có transcript", {**edit, "transcript_path": str(project / "khong-co.jsonl")})
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    return bad


def selftest_antigravity_reread(project):
    """Antigravity: bước `CHECKPOINT` trong transcript mở khoản nợ, lần `read_file` trọn sau đó trả nợ."""
    bad, tpath = [], project / "agy_reread.jsonl"
    edit = {"conversationId": "agy-rr", "cwd": str(project), "workspacePaths": [str(project)], "transcriptPath": str(tpath),
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "e1", "name": "write_file", "args": {"Path": str(project / "a.md"), "Content": "x"}}}
    steps = [{"step_index": 0, "type": "USER_INPUT", "content": "hi"}]
    for want, label, more in (
            (False, "chưa có CHECKPOINT", []),
            (True, "sau CHECKPOINT", [{"step_index": 1, "source": "SYSTEM", "type": "CHECKPOINT", "content": "# c"}]),
            (False, "đã đọc trọn", [
                {"step_index": 2, "type": "PLANNER_RESPONSE",
                 "tool_calls": [{"name": "read_file", "args": {"Path": str(AGENT / "horcrux.md")}}]},
                {"step_index": 3, "type": "GENERIC", "content": "# horcrux"}])):
        steps += more
        tpath.write_text("".join(json.dumps(s) + "\n" for s in steps), encoding="utf-8")
        if _denied(edit) != want:
            bad.append(f"agy đọc lại nền: {label}: phải {'chặn' if want else 'qua'}")
    return bad


def selftest_antigravity_stop(project):
    bad = []
    cs = project / "Assets" / "Game" / "AgyStop.cs"
    cs.parent.mkdir(parents=True, exist_ok=True)
    cs.write_text("// agy\n", encoding="utf-8")
    base = {"conversationId": "agy-stop", "cwd": str(project), "workspacePaths": [str(project)]}
    _run_hook({**base, "hookEventName": "PostToolUse",
               "toolCall": {"id": "s1", "name": "edit_file", "args": {"Path": str(cs)}}})
    o_go = _run_hook({**base, "hookEventName": "Stop", "continuationActive": False, "terminationReason": "NO_TOOL_CALL"})
    if json.loads(o_go or "{}").get("decision") != "continue":
        bad.append(f"agy Stop NO_TOOL_CALL phải continue: {o_go[:120]}")
    for label, extra in (("USER_CANCELED", {"continuationActive": False, "terminationReason": "USER_CANCELED"}),
                         ("ERROR", {"continuationActive": False, "terminationReason": "ERROR"}),
                         ("continuationActive", {"continuationActive": True, "terminationReason": "NO_TOOL_CALL"})):
        o = _run_hook({**base, "hookEventName": "Stop", **extra})
        if o != "{}":
            bad.append(f"agy Stop {label} chặn oan: {o[:120]}")
    return bad


def selftest_dual_install_and_advisories(tmp):
    import contextlib
    import io
    import shutil
    bad = []
    proj = tmp / "dualproj"
    (proj / "ProjectSettings").mkdir(parents=True)
    (proj / "Assets").mkdir(parents=True)
    # 2 extension: ext1 opt-in antigravity, ext2 claude-only
    for name, agy in (("ext1", True), ("ext2", False)):
        ea = proj / "Assets" / name / "Agent"
        (ea / "Skills" / f"{name}-sk").mkdir(parents=True)
        (ea / "Skills" / f"{name}-sk" / "SKILL.md").write_text(f"---\nname: {name}-sk\ndescription: desc {name}\n---\n", "utf-8")
        (ea / "entry.md").write_text(f"# {name}\n", "utf-8")
        hook = {"event": "PreToolUse", "matcher": "Bash", "timeout": 15, "script": "Tools~/h.py"}
        if agy:
            hook["antigravity"] = True
            hook["antigravity_matcher"] = "run_command"
        hooks = [hook]
        if agy:
            (ea.parent / "AGENTS.md").write_text(f"# {name} repo rules\n", "utf-8")
            hooks.append({"event": "UserPromptSubmit", "antigravity": True, "antigravity_event": "PreInvocation",
                          "timeout": 10, "script": "Tools~/h.py"})
        (ea / "extension.json").write_text(json.dumps({"name": name, "entry": "entry.md", "hooks": hooks}), "utf-8")
    # Legacy .claude/horcrux.json + obsolete Claude stub + existing user hook trong .agents/hooks.json + graphify conflict
    (proj / ".claude" / "skills" / "old-skill").mkdir(parents=True)
    (proj / ".claude" / "skills" / "old-skill" / "SKILL.md").write_text(
        "---\nname: old-skill\ndescription: old\n---\nBản gốc nằm trong Horcrux; file này chỉ để Claude Code tìm thấy skill.\n", "utf-8")
    (proj / ".claude" / "horcrux.json").write_text(
        json.dumps({"extensions": ["Assets/ext1/Agent", "Assets/ext2/Agent"]}), "utf-8")
    (proj / ".agents" / "rules").mkdir(parents=True)
    (proj / ".agents" / "hooks.json").write_text(json.dumps({"user-hook": {"Stop": [{"type": "command", "command": "echo ok"}]}}), "utf-8")
    (proj / ".agents" / "rules" / "graphify.md").write_text("# conflict\n", "utf-8")
    (proj / "AGENTS.md").write_text("# Rules\n\n## graphify\nrules\n", "utf-8")
    (proj / "CLAUDE.md").write_text("# legacy claude\n", "utf-8")

    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(proj)
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc1 = install(False)
        if rc1 != 0:
            bad.append(f"dual install mã thoát {rc1}: {out.getvalue()[:160]}")
        if not (proj / ".horcrux.json").exists() or (proj / ".claude" / "horcrux.json").exists():
            bad.append("không migrate .claude/horcrux.json sang .horcrux.json")
        if (proj / ".claude" / "skills" / "old-skill" / "SKILL.md").exists():
            bad.append("không xoá stub cũ mang câu Claude Code")
        if not (proj / ".agents" / "skills" / "compile-check" / "SKILL.md").exists():
            bad.append("thiếu stub .agents/skills/compile-check/SKILL.md")
        if not (proj / ".agents" / "rules" / "horcrux-ext-ext1.md").exists() or not (proj / ".agents" / "rules" / "horcrux-ext-ext2.md").exists():
            bad.append("thiếu file rule riêng theo từng extension")
        if not (proj / ".agents" / "rules" / "horcrux-ext-ext1-repo.md").exists() or (proj / ".agents" / "rules" / "horcrux-ext-ext2-repo.md").exists():
            bad.append("rule submodule AGENTS.md (-repo.md) sai")
        agy_hooks = json.loads((proj / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        if "user-hook" not in agy_hooks or "horcrux" not in agy_hooks or "horcrux-ext-ext1" not in agy_hooks or "horcrux-ext-ext2" in agy_hooks:
            bad.append(f".agents/hooks.json sai key: {sorted(agy_hooks)}")
        if "PreInvocation" not in agy_hooks.get("horcrux-ext-ext1", {}):
            bad.append(f"antigravity_event không sinh PreInvocation cho ext1: {agy_hooks.get('horcrux-ext-ext1')}")
        # Không còn đăng ký `PostToolUseFailure` hay `Bash|PowerShell` ở `PostToolUse` của Claude Code.
        cl_hooks = json.loads((proj / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        if "PostToolUseFailure" in cl_hooks:
            bad.append(f"install vẫn đăng ký PostToolUseFailure: {cl_hooks['PostToolUseFailure']}")
        post_own = [g for g in cl_hooks.get("PostToolUse", []) if any("Tools~/agent_hooks.py" in h.get("command", "") for h in g.get("hooks", []))]
        if len(post_own) != 1 or re.search(post_own[0].get("matcher", ""), "Bash"):
            bad.append(f"PostToolUse Claude vẫn móc vào lệnh shell: {post_own}")
        # install --check phải trả 0 dù còn advisory (thiếu @AGENTS.md ở CLAUDE.md + graphify conflict)
        chk = io.StringIO()
        with contextlib.redirect_stdout(chk):
            rc2 = install(True)
        if rc2 != 0 or "lệch: 0" not in chk.getvalue() or "cảnh báo:" not in chk.getvalue():
            bad.append(f"install --check sai với advisory: rc={rc2} out={chk.getvalue()[:200]}")
        # install --check in dòng +/- của file sắp ghi đè, không ghi gì: hook bị bớt hay thêm phải thấy được trước khi cài.
        settings_f = proj / ".claude" / "settings.json"
        fresh = settings_f.read_bytes()
        stale = json.loads(fresh.decode("utf-8"))
        for group in stale["hooks"]["PostToolUse"]:
            group["matcher"] = "Cu|" + group.get("matcher", "")
        settings_f.write_text(json.dumps(stale, indent=2, ensure_ascii=False) + "\n", "utf-8")
        before = settings_f.read_bytes()
        chk = io.StringIO()
        with contextlib.redirect_stdout(chk):
            install(True)
        shown = [line.strip() for line in chk.getvalue().splitlines()]
        if (not any(s.startswith("-") and '"matcher": "Cu|' in s for s in shown)
                or not any(s.startswith("+") and '"matcher": ' in s for s in shown) or settings_f.read_bytes() != before):
            bad.append(f"install --check không in phần sẽ đổi của settings.json: {chk.getvalue()[:300]}")
        settings_f.write_bytes(fresh)
        # SessionStart Antigravity phải báo graphify conflict kèm lời nhắc shell lần đầu; Claude cũng báo thiếu @AGENTS.md + graphify conflict
        ss_agy = _run_hook({"hookEventName": "SessionStart", "conversationId": "ss1", "cwd": str(proj), "workspacePaths": [str(proj)]})
        if "graphify" not in ss_agy or SHELL_MARK not in ss_agy:
            bad.append(f"SessionStart agy thiếu graphify conflict hoặc lời nhắc shell: {ss_agy[:200]}")
        ss_cl = _run_hook({"hook_event_name": "SessionStart", "session_id": "ss-cl", "cwd": str(proj)})
        if "@AGENTS.md" not in ss_cl or "graphify" not in ss_cl:
            bad.append(f"SessionStart claude không báo thiếu @AGENTS.md + graphify: {ss_cl[:200]}")
        cl = json.loads(ss_cl or "{}")
        if (SHELL_MARK not in cl.get("hookSpecificOutput", {}).get("additionalContext", "")
                or SHELL_MARK in cl.get("systemMessage", "")):
            bad.append("SessionStart claude có cảnh báo: lời nhắc shell phải tới agent và không hiện cho developer")
        # Dự án Claude-only chưa migrate (không có AGENTS.md, không có graphify.md): Claude SessionStart không spam
        import tempfile
        cl_only = pathlib.Path(tempfile.mkdtemp(prefix="horcrux-clonly-"))
        try:
            (cl_only / "ProjectSettings").mkdir()
            (cl_only / "Assets").mkdir()
            (cl_only / "CLAUDE.md").write_text("# legacy\n", "utf-8")
            os.environ["CLAUDE_PROJECT_DIR"] = str(cl_only)
            with contextlib.redirect_stdout(io.StringIO()):
                install(False)
            ss_legacy = _run_hook({"hook_event_name": "SessionStart", "session_id": "ss-leg", "cwd": str(cl_only)})
            legacy = json.loads(ss_legacy or "{}")
            if "systemMessage" in legacy:
                bad.append(f"SessionStart claude-only bị spam: {ss_legacy[:160]}")
            if SHELL_MARK not in legacy.get("hookSpecificOutput", {}).get("additionalContext", ""):
                bad.append(f"SessionStart claude không cảnh báo nào: thiếu lời nhắc shell cho agent: {ss_legacy[:160]}")
        finally:
            os.environ["CLAUDE_PROJECT_DIR"] = str(proj)
            _rmtree(cl_only)
        # Gỡ ext1 khỏi .horcrux.json -> install xoá cả horcrux-ext-ext1.md lẫn key horcrux-ext-ext1 trong .agents/hooks.json
        (proj / ".horcrux.json").write_text(json.dumps({"extensions": ["Assets/ext2/Agent"]}), "utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            install(False)
        agy_after = json.loads((proj / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        if (proj / ".agents" / "rules" / "horcrux-ext-ext1.md").exists() or (proj / ".agents" / "rules" / "horcrux-ext-ext1-repo.md").exists() or "horcrux-ext-ext1" in agy_after:
            bad.append("không dọn horcrux-ext-ext1*.md và horcrux-ext-ext1 trong .agents/hooks.json khi gỡ ext1")
        # antigravity: false phải thắng dù có antigravity_matcher hay antigravity_event
        optout_ext = proj / "Assets" / "ext3" / "Agent"
        optout_ext.mkdir(parents=True)
        (optout_ext / "ext.py").write_text("print('{}')\n", "utf-8")
        optout_m = {"name": "ext3", "hooks": [
            {"event": "PreToolUse", "script": "ext.py", "antigravity": False, "antigravity_matcher": "run_command"},
            {"event": "UserPromptSubmit", "script": "ext.py", "antigravity": False, "antigravity_event": "PreInvocation"},
        ]}
        if "horcrux-ext-ext3" in merge_agy_hooks({}, proj, [(optout_ext, optout_m)]):
            bad.append("antigravity: false vẫn lọt vào .agents/hooks.json khi có antigravity_matcher/event")
        # agy_hook_command phải bọc nháy đường dẫn có dấu cách
        quoted_cmd = agy_hook_command("Assets/My Dir/hook.py")
        if '"../Assets/My Dir/hook.py"' not in quoted_cmd:
            bad.append(f"agy_hook_command không bọc nháy đường dẫn có dấu cách: {quoted_cmd}")
        # normalize_event giải đường dẫn tương đối theo cwd và không nổ với Edits chứa null
        ev_rel = normalize_event({
            "hookEventName": "PreToolUse", "conversationId": "rel1", "cwd": str(proj),
            "toolCall": {"id": "r1", "name": "edit_file", "args": {
                "Path": "Assets/Horcrux/Agent/horcrux.md",
                "Edits": [{"Target": None, "Replacement": None}],
            }},
        })
        if not pathlib.Path(ev_rel["file_path"]).is_absolute() or ev_rel["edit_ops"] != [{"old": "", "new": "", "all": True}]:
            bad.append(f"normalize_event xử lý Path tương đối hoặc Edits null sai: {ev_rel['file_path']} {ev_rel['edit_ops']}")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
        _rmtree(proj)
    return bad


def selftest_antigravity_graphify_nudge(tmp):
    bad = []
    proj = tmp / "agy-graphify"
    (proj / "ProjectSettings").mkdir(parents=True)
    (proj / "Assets").mkdir()
    (proj / "AGENTS.md").write_text("# Rules\n\n## graphify\nUse graphify.\n", "utf-8")
    (proj / "graphify-out").mkdir()
    (proj / "graphify-out" / "graph.json").write_text("{}", "utf-8")
    tpath = proj / "g_transcript.jsonl"
    tpath.write_text(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "hi"}) + "\n", encoding="utf-8")
    try:
        def run_case(cid, tool, args, tp=""):
            base = {"conversationId": cid, "cwd": str(proj), "workspacePaths": [str(proj)], "transcriptPath": tp}
            _run_hook({**base, "hookEventName": "PostToolUse", "toolCall": {"id": "t1", "name": tool, "args": args}})
            return _run_hook({**base, "hookEventName": "PostInvocation"})

        for cid, tool, args, want in (
            ("g1", "run_command", {"CommandLine": "Select-String -Path Assets/*.cs -Pattern Foo"}, True),
            ("g2", "run_command", {"CommandLine": "rg Foo Assets"}, True),
            ("g3", "run_command", {"CommandLine": "Get-ChildItem Assets -Recurse"}, True),
            ("g4", "grep_search", {"Query": "Foo"}, True),
            ("g5", "find_by_name", {"Pattern": "*.cs"}, True),
            ("g6", "run_command", {"CommandLine": 'graphify query "Foo"'}, False),
            ("g7", "run_command", {"CommandLine": 'git commit -m "avoid grep" -- a.cs'}, False),
            ("g8", "run_command", {"CommandLine": "git status --short"}, False),
            ("g10", "run_command", {"CommandLine": 'Select-String -Path "Assets/Horcrux/Agent/Rules/workflow/reference.md" -Pattern "^## "'}, False),
            ("g11", "run_command", {"CommandLine": 'Select-String -Path "Assets/App/Editor/Window/SamplePane.cs" -Pattern "Load"'}, True),
            ("g12", "run_command", {"CommandLine": "rg Foo docs/"}, False),
            ("g13", "run_command", {"CommandLine": "Get-ChildItem Assets -Recurse -Filter *.meta"}, False),
            ("g14", "run_command", {"CommandLine": "Get-ChildItem Library/PackageCache -Recurse -Filter *.cs"}, False),
        ):
            out = run_case(cid, tool, args)
            got = "graphify query" in out
            if got != want:
                bad.append(f"agy graphify-nudge {cid} ({tool}) {'sót' if want else 'nhắc nhầm'}: {out[:140]}")
        # Cùng một chặng chỉ nhắc tối đa 1 lần; sau CHECKPOINT mới nhắc lại tối đa 1 lần.
        if "graphify query" not in run_case("g-rate", "run_command", {"CommandLine": "rg Foo Assets"}, str(tpath)):
            bad.append("agy graphify-nudge không nhắc lần đầu trong chặng")
        if "graphify query" in run_case("g-rate", "run_command", {"CommandLine": "rg Bar Assets"}, str(tpath)):
            bad.append("agy graphify-nudge spam lặp trong cùng chặng")
        with tpath.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"step_index": 1, "source": "SYSTEM", "type": "CHECKPOINT", "content": "# compact"}) + "\n")
        _run_hook({"conversationId": "g-rate", "cwd": str(proj), "workspacePaths": [str(proj)],
                   "transcriptPath": str(tpath), "hookEventName": "PostInvocation"})
        if "graphify query" not in run_case("g-rate", "run_command", {"CommandLine": "rg Baz Assets"}, str(tpath)):
            bad.append("agy graphify-nudge không reset sau CHECKPOINT")
        (proj / "graphify-out" / "graph.json").unlink()
        out_missing = run_case("g9", "run_command", {"CommandLine": "rg Foo Assets"})
        if "graphify query" in out_missing:
            bad.append(f"agy graphify-nudge vẫn nhắc khi không có graph.json: {out_missing[:140]}")
    finally:
        _rmtree(proj)
    return bad


def selftest_hand_replace():
    edit = "p.write_text(p.read_text().re" + "place('a', 'b'))"  # nối chuỗi: tự file này không thành mẫu bị bắt
    td = pathlib.Path(tempfile.gettempdir()).resolve().as_posix()
    c_users = "C:/" + "Users/u/AppData/Local/Temp/claude/s/1/scratchpad"
    cases = [  # (lệnh, phải bắt)
        (f"cd x && python -X utf8 - <<'EOF'\nimport pathlib\np = pathlib.Path('f')\n{edit}\nEOF", True),
        (f'python3 -c "import pathlib; p = pathlib.Path(1); {edit}"', True),
        (f'python -c "import pathlib; p=pathlib.Path(\'Tools~/core/x.py\'); {edit}"', True),
        (f'python -c "import pathlib; p=pathlib.Path(r\'{td}/scratchpad/draft.py\'); {edit}"', False),
        (f'S="{c_users}"; python - <<\'E\'\nimport pathlib\np=pathlib.Path(r\'$S/a.py\')\n{edit}\nE', False),
        (f"cd \"{td}/scratchpad\" && python - <<'E'\ns=open('draft.py').read().re" + "place('a','b')\nopen('draft.py','w').write(s)\nE", False),
        (f"python - <<'EOF'\np.write_bytes(p.read_bytes().re" + "place(b'\\r\\n', b'\\n'))\nEOF", False),  # sửa xuống dòng
        (f"python - <<'EOF'\nprint('x'.re" + "place('a', 'b'))\nEOF", False),  # không ghi file
        (f"cat > f.txt <<'EOF'\n{edit}\nEOF", False),  # heredoc không đưa vào python
        ("python -X utf8 -I text_edit.py apply spec.json", False),
    ]
    bad = [f"hand-replace {'sót' if want else 'bắt nhầm'}: {cmd[:60]!r}"
           for cmd, want in cases if bool(hand_replace(cmd)) != want]
    crlf = "s = s.re" + r"place('\r\n', '\n')" + "\n"
    with tempfile.TemporaryDirectory() as tmp:
        for name, code, want in (("edit.py", crlf + edit, True), ("mutate.py", edit, False), ("read.py", crlf, False)):
            (pathlib.Path(tmp) / name).write_text(code, encoding="utf-8")
            folder = pathlib.Path(tmp).as_posix()
            for cmd in (f"python -X utf8 -I {name}", f'python "{folder}/{name}" x', f'S="{folder}"; python -I $S/{name} && ls',
                        f'S={folder}\npython "${{S}}/{name}"', f'S="{folder}"; PYTHONUTF8=1 python "$S/{name}"',
                        f'S="{folder}" python "$S/{name}"'):
                if bool(hand_replace(cmd, tmp)) != want:
                    bad.append(f"hand-replace {'sót' if want else 'bắt nhầm'} script tạm: {cmd[:60]!r}")
    return bad


def selftest_eol_churn(tmp):
    """`PostToolUse` chỉ xét công cụ sửa/ghi file (0 lần gọi git trên mọi lệnh shell); `PreToolUse` chặn `eol-churn` ở
    `git add`/`stage`/`commit` và `partial_commit.py commit` đúng trên file sắp commit, miễn lần thử lại chủ đích."""
    proj = tmp / "eolproj"
    names = ["other/refs.jsonl", "own.txt", "stage.txt", "pc.txt", "edit.txt", "clean.txt"]
    for d in ("ProjectSettings", "Assets", "other"):
        (proj / d).mkdir(parents=True)
    for n in names:
        (proj / n).write_bytes(b"".join(f"line {i}\n".encode() for i in range(15)))
    for args in (["init", "-q"], ["config", "core.autocrlf", "false"], ["add", "--", *names],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "eol"]):
        subprocess.run(["git", "-C", str(proj), *args], check=True, capture_output=True)
    bad, old_env = [], os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(proj)
    try:
        for n in ("other/refs.jsonl", "own.txt", "stage.txt", "pc.txt", "edit.txt"):
            (proj / n).write_bytes(b"".join(f"line {i}\r\n".encode() for i in range(15)))
        (proj / "clean.txt").write_bytes(b"".join(f"line {i}\n".encode() for i in range(14)) + b"changed 14\n")
        # 1. PostToolUse trên lệnh shell (cả đọc lẫn ghi) không gọi numstat lần nào.
        calls, real_numstat = [], numstat
        globals()["numstat"] = lambda *a, **kw: calls.append(a) or {}
        try:
            for cmd in ("git status", "python build.py"):
                _run_hook({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(proj),
                           "tool_input": {"command": cmd}})
                _run_hook({"hookEventName": "PostToolUse", "conversationId": "sh-0", "cwd": str(proj),
                           "workspacePaths": [str(proj)],
                           "toolCall": {"id": "s1", "name": "run_command", "args": {"CommandLine": cmd}}})
        finally:
            globals()["numstat"] = real_numstat
        if calls:
            bad.append(f"PostToolUse của lệnh shell vẫn gọi git diff --numstat {len(calls)} lần")
        # 2. PostToolUse trên Edit báo ngay cho file vừa sửa.
        edit_out = _run_hook({"hook_event_name": "PostToolUse", "session_id": "eol-ed", "tool_name": "Edit",
                              "cwd": str(proj), "tool_input": {"file_path": str(proj / "edit.txt")}})
        if "edit.txt (15 dòng)" not in edit_out or "refs.jsonl" in edit_out:
            bad.append(f"PostToolUse Edit không báo đúng file vừa sửa: {edit_out[:120]}")
        # 3. File khác trong repo (`other/refs.jsonl`) bị đổi CR không chặn lệnh add/commit file sạch (`clean.txt`).
        for cmd in ("git add -- clean.txt", "git commit -m ok -- clean.txt"):
            if _denied({"hook_event_name": "PreToolUse", "session_id": "eol-pre", "tool_name": "Bash",
                        "cwd": str(proj), "tool_input": {"command": cmd}}):
                bad.append(f"eol-churn chặn oan file sạch vì file khác trong repo: {cmd}")
        # 4. git add, git stage, git commit, partial_commit.py commit chặn lần đầu, chạy lại lần hai (chủ đích) thì qua.
        for sid, cmd, expect_name in (
            ("eol-add", "git add -- own.txt", "own.txt"),
            ("eol-stg", "git stage -- stage.txt", "stage.txt"),
            ("eol-cmt", "git commit -m x -- own.txt", "own.txt"),
            ("eol-pc", "python Tools~/partial_commit.py commit -m x -- pc.txt", "pc.txt"),
        ):
            payload = {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": "Bash",
                       "cwd": str(proj), "tool_input": {"command": cmd}}
            o1 = _run_hook(payload)
            o2 = _run_hook(payload)
            if '"deny"' not in o1 or f"{expect_name} (15 dòng)" not in o1 or '"deny"' in o2:
                bad.append(f"pre_shell eol-churn sai cho {cmd!r}: lần 1={o1[:100]} | lần 2={o2[:80]}")
        # Waive ở `git add` rồi chạy tiếp `git commit` trên cùng bản sửa không bị chặn lần hai; sửa mới (đổi mtime) thì chặn lại.
        if _denied({"hook_event_name": "PreToolUse", "session_id": "eol-add", "tool_name": "Bash",
                    "cwd": str(proj), "tool_input": {"command": "git commit -m norm -- own.txt"}}):
            bad.append("eol-churn đã waive ở git add mà vẫn chặn lại ở git commit cùng mtime")
        os.utime(proj / "own.txt", ns=((proj / "own.txt").stat().st_mtime_ns + 1_000_000,
                                       (proj / "own.txt").stat().st_mtime_ns + 1_000_000))
        if not _denied({"hook_event_name": "PreToolUse", "session_id": "eol-add", "tool_name": "Bash",
                        "cwd": str(proj), "tool_input": {"command": "git commit -m norm -- own.txt"}}):
            bad.append("eol-churn không chặn lại khi file bị ghi mới (mtime mới)")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    return bad


def selftest_install_drift_commit(tmp):
    """Commit trong submodule không bị khoá chéo; commit dự án chủ dời submodule / sửa cấu hình khi `install` lệch thì chặn."""
    import contextlib
    import io
    bad = []
    proj = tmp / "driftproj"
    sub = proj / "Assets" / "Ext"
    (proj / "ProjectSettings").mkdir(parents=True)
    (sub / "Agent" / "Skills" / "ext-sk").mkdir(parents=True)
    (sub / "Agent" / "Skills" / "ext-sk" / "SKILL.md").write_text("---\nname: ext-sk\ndescription: v1\n---\n", "utf-8")
    (sub / "Agent" / "entry.md").write_text("# ext\n", "utf-8")
    (sub / "Agent" / "extension.json").write_text(json.dumps({"name": "ext", "entry": "entry.md"}), "utf-8")
    (proj / ".horcrux.json").write_text(json.dumps({"extensions": ["Assets/Ext/Agent"]}), "utf-8")
    (proj / "AGENTS.md").write_text("# rules\n", "utf-8")
    (proj / "Assets" / "Play.cs").write_text("// ok\n", "utf-8")
    for repo in (sub, proj):
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"]):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(proj)
    try:
        # 1. Submodule commit không bị khoá dù dự án chủ chưa chạy `install`.
        if _denied({"hook_event_name": "PreToolUse", "session_id": "dr-1", "tool_name": "Bash", "cwd": str(sub),
                    "tool_input": {"command": "git commit -m sub -- Agent/Skills/ext-sk/SKILL.md"}}):
            bad.append("install-drift khoá chéo commit bên trong submodule")
        # 2. Commit code gameplay không liên quan ở dự án chủ không bị chặn.
        if _denied({"hook_event_name": "PreToolUse", "session_id": "dr-2", "tool_name": "Bash", "cwd": str(proj),
                    "tool_input": {"command": "git commit -m code -- Assets/Play.cs"}}):
            bad.append("install-drift chặn oan commit gameplay không chạm Agent/submodule")
        # 3. Commit dự án chủ chạm AGENTS.md hay thư mục submodule khi chưa chạy `install` -> phải chặn.
        out = _run_hook({"hook_event_name": "PreToolUse", "session_id": "dr-3", "tool_name": "Bash", "cwd": str(proj),
                         "tool_input": {"command": "git commit -m host -- AGENTS.md"}})
        if '"deny"' not in out or "agent_hooks.py install" not in out:
            bad.append(f"install-drift không chặn commit dự án chủ khi chưa install: {out[:140]}")
        # 4. Sau khi chạy `install`, commit dự án chủ được phép qua.
        with contextlib.redirect_stdout(io.StringIO()):
            install(False)
        if _denied({"hook_event_name": "PreToolUse", "session_id": "dr-4", "tool_name": "Bash", "cwd": str(proj),
                    "tool_input": {"command": "git commit -m host -- AGENTS.md .claude .agents"}}):
            bad.append("install-drift vẫn chặn sau khi đã chạy agent_hooks.py install")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
        _rmtree(proj)
    return bad


def selftest_git_rules(top, leak_doc):
    """Luật git đi trọn đường hook: (lệnh, luật phải chặn hay None). Dựng trên repo `top` sạch index, `leak_doc` mang tên dự án."""
    repo = top.resolve().as_posix()
    cases = [
        ("git add -A", "git-add-all"), ("git add ./", "git-add-all"), ("git stage -A", "git-add-all"),
        ("env GIT_PAGER=cat git add -A", "git-add-all"), ("FOO=1 git add -u", "git-add-all"),
        ("sudo -E git add .", "git-add-all"), ("(git status && git add -A)", "git-add-all"),
        ("bash -lc 'git add -A'", "git-add-all"), ("if true; then git add -A; fi", "git-add-all"),
        ("git add -- a.md", None), ("echo 'git add -A'", None), ("env | grep git", None),
        ("git commit -am x", "git-commit-all"), ("git commit -m x", "commit-no-pathspec"),
        ("git commit -m x --", "commit-whole-tree"), ("git commit -m x -- .", "commit-whole-tree"),
        ("bash -c 'git commit -m x'", "commit-no-pathspec"), ("git commit --amend --no-edit", None),
        ("git commit --amend -m x", None), ("git commit -m x --pathspec-from-file=f.txt", None),
        (f"git commit -m x -- {leak_doc.resolve().relative_to(top.resolve()).as_posix()}", "agent-check"),
    ]
    bad, rules = [], []
    real = globals()["deny"]
    globals()["deny"] = lambda data, rule, detail, reason: rules.append(rule) or True
    try:
        def run(cmd):
            rules.clear()
            pre_shell({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": repo, "session_id": "git-rules"})
            return rules[0] if rules else None
        for cmd, want in cases:
            if (got := run(cmd)) != want:
                bad.append(f"luật git, {cmd!r}: mong {want}, ra {got}")
        staged = top / "staged.txt"
        staged.write_text("x\n", "utf-8")
        subprocess.run(["git", "-C", repo, "add", "--", "staged.txt"], check=True, capture_output=True)
        if (got := run("git commit --amend --no-edit")) != "commit-no-pathspec":
            bad.append(f"amend cuốn file đã stage mà không chặn: {got}")
        head = top / ".git" / "MERGE_HEAD"
        head.write_text("0" * 40 + "\n", "utf-8")
        if (got := run("git commit -m x")) is not None:
            bad.append(f"commit giữa merge bị chặn oan: {got}")
        head.unlink()
        subprocess.run(["git", "-C", repo, "rm", "-q", "-f", "--cached", "--", "staged.txt"], check=True, capture_output=True)
        staged.unlink()
    finally:
        globals()["deny"] = real
    return bad


def selftest_git_dir(top):
    """Thư mục chạy git phải là `top` dù lệnh viết đường dẫn kiểu Windows hay Git Bash: sai thì commit merge bị chặn nhầm
    và commit thường lọt qua lệnh kiểm bộ Agent/ mà không báo gì."""
    win = top.resolve().as_posix()
    forms = [win]
    if os.name == "nt":
        forms.append(f"/{win[0].lower()}{win[2:]}")
    bad = []
    for form in forms:
        for cmd in (f"cd {form} && git commit -m x", f'cd "{form}" && git commit -m x', f"git -C {form} commit -m x",
                    f"cd {form}/Agent && cd .. && git commit -m x", f"X={form}; cd $X || exit 1\ngit commit -m x",
                    f'X="{form}"; git -C "${{X}}" commit -m x', f"R={form}; A=$R/Agent; cd $A/.. && git commit -m x"):
            got = [where for where, _, _ in git_calls(cmd, str(top.parent))]
            if got != [top.resolve()]:
                bad.append(f"thư mục git, {cmd[:60]!r}: {got}")
    return bad


def selftest_stop(project):
    """Chưa có mốc verify: file Unity compile thì chặn dừng lượt, file không vào assembly nào thì im lặng. Có mốc, hay có
    lượt verify đang chạy: chỉ chặn khi file sửa sau mốc, sau giờ lượt đó bắt đầu."""
    import contextlib
    import io
    cases = [  # (đường dẫn từ gốc dự án, phải chặn)
        ("Assets/Game/A.cs", True),
        ("Packages/com.x/Editor/A.cs", True),
        ("Assets/Lib/Tools~/A.cs", False),
        ("docs/tools/x_probe/a.cs", False),
        ("../ngoai_du_an/a.cs", False),
    ]
    bad, data = [], {"session_id": "stop"}
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    try:
        for path, want in cases:
            file = project / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("// a\n", "utf-8")
            log = state_dir(data) / "agent-edits" / "stop.txt"
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(str(file) + "\n", "utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                stop(data)
            if bool(out.getvalue()) != want:
                bad.append(f"dừng lượt {'sót' if want else 'chặn nhầm'}: {path}")
        file, now = project / "Assets/Game/A.cs", int(time.time())
        log.write_text(str(file) + "\n", "utf-8")
        for mark, body, at, edited, want in [  # (file mốc, nội dung, mtime của mốc, file .cs sửa lúc, phải chặn)
            ("last-run", "x", now - 50, now - 100, False), ("last-ok", "x", now - 50, now - 100, False),
            ("last-run", "x", now - 200, now - 100, True), ("running", "hỏng", now, now - 100, True),
            ("running", f"{os.getpid()} {now - 50}", now, now - 100, False),
            ("running", f"{os.getpid()} {now - 150}", now, now - 100, True),
            ("running", f"{os.getpid()} {now - 4 * 3600}", now, now - 5 * 3600, True),
        ]:
            os.utime(file, (edited, edited))
            f = state_dir(data) / mark
            f.write_text(body, "utf-8")
            os.utime(f, (at, at))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                stop(data)
            f.unlink()
            if bool(out.getvalue()) != want:
                bad.append(f"dừng lượt {'sót' if want else 'chặn nhầm'} với {mark} {body!r}, mốc cách file {at - edited} s")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    return bad


def selftest_editor_setting(project):
    """Repo git tạm có hai file cài đặt, `autocrlf=true`, bản làm việc CRLF như checkout trên Windows; mỗi bước là một
    lệnh MCP ghi (hoặc không ghi) file, so lời nhắc mong đợi. Unity ghi LF nên bước trả giá trị chỉ khác xuống dòng."""
    import contextlib
    import io
    bad, ps = [], project / "ProjectSettings"
    cfg, dev = ps / "Editor.json", ps / "Dev.asset"
    cfg.write_bytes(b'{\r\n  "on": false\r\n}\r\n')
    dev.write_bytes(b"a: 1\r\n")
    for args in (["init", "-q"], ["config", "core.autocrlf", "true"], ["add", "--", "ProjectSettings"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)
    dev.write_bytes(b"a: 2\r\n")  # developer sửa từ trước phiên
    old_env = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    try:
        steps = [  # (tên, việc lệnh làm, chữ phải có trong lời nhắc; None = im lặng)
            ("bật cài đặt", lambda: cfg.write_bytes(b'{\n  "on": true\n}\n'), "đổi giá trị"),
            ("trả giá trị, còn khác LF", lambda: cfg.write_bytes(b'{\n  "on": false\n}\n'), "git checkout"),
            ("lệnh không ghi gì", lambda: None, None),
            ("ghi vào file developer đang sửa", lambda: dev.write_bytes(b"a: 3\r\n"), "không checkout"),
        ]
        for i, (name, act, want) in enumerate(steps):
            for f in (cfg, dev):
                os.utime(f, (1e9 + i, 1e9 + i))  # mtime phải khác lần ghi dưới
            data = {"session_id": "t", "tool_use_id": f"u{i}", "tool_name": "mcp__unity-editor__set_x"}
            pre_mcp(data)
            act()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                post_mcp(data)
            text = out.getvalue()
            if (want is None) != (not text) or (want and want not in text) or ("Editor.json" in text and "Dev.asset" in text):
                bad.append(f"editor-setting, {name}: {text.strip()[:160] or 'im lặng'}")
    finally:
        if old_env is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = old_env
    return bad


def handle_event(raw):
    ev = normalize_event(raw)
    record_agy_session(ev)
    if ev["event"] in ("PreToolUse", "PostToolUse", "PostInvocation"):
        check_agy_compact(ev)
    event, kind = ev["event"], ev["tool_kind"]
    emitted = False
    if event == "PreToolUse" and kind == "shell":
        emitted = bool(pre_shell(ev))
    elif event == "PreToolUse" and kind in ("edit", "write"):
        emitted = bool(pre_reread(ev)) or bool(pre_edit(ev))
    elif event == "PostToolUse" and kind in ("edit", "write"):
        post_edit(ev)
        emitted = bool(post_eol(ev))
    elif event == "PostToolUse" and kind in ("shell", "search"):
        emitted = bool(post_graphify_nudge(ev))
    elif event == "PreToolUse" and kind == "unity_mcp":
        emitted = bool(pre_mcp(ev))
    elif event == "PostToolUse" and kind == "unity_mcp":
        emitted = bool(post_mcp(ev))
    elif event == "PostInvocation":
        emitted = bool(post_invocation(ev))
    elif event == "Stop":
        emitted = bool(stop(ev))
    elif event == "SessionStart":
        emitted = bool(session_start(ev))
    if ev["harness"] == "antigravity" and not emitted:
        print("{}")
    return emitted


def selftest_cli_invocation():
    """Gọi CLI với `-h`, `--help` hay tham số lạ phải thoát ngay kể cả khi stdin mở chờ (không treo đọc JSON hook)."""
    bad = []
    script = str(pathlib.Path(__file__).resolve())
    for args, want_rc, want_out in ((["-h"], 0, "agent_hooks.py install"),
                                    (["--help"], 0, "agent_hooks.py selftest"),
                                    (["lenh-la"], 2, "agent_hooks: tham số lạ")):
        p = subprocess.Popen([sys.executable, "-X", "utf8", "-I", script, *args],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            out, _ = p.communicate(timeout=5)
            txt = out.decode("utf-8", "replace")
            if p.returncode != want_rc or want_out not in txt:
                bad.append(f"CLI {args}: rc={p.returncode} (mong {want_rc}), out={txt[:120]!r}")
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            bad.append(f"CLI {args}: treo chờ stdin quá 5 s")
        finally:
            if p.stdin and not p.stdin.closed:
                p.stdin.close()
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if {"-h", "--help"} & set(sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    if sys.argv[1:2] == ["selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["install"]:
        add = sys.argv[sys.argv.index("--extension") + 1] if "--extension" in sys.argv else None
        sys.exit(install("--check" in sys.argv, add))
    if len(sys.argv) > 1:
        print(f"agent_hooks: tham số lạ {' '.join(sys.argv[1:])!r} — dùng: install [--check] [--extension <dir>] | selftest | -h",
              file=sys.stderr)
        sys.exit(2)
    if sys.stdin.isatty():
        print(__doc__)
        sys.exit(0)
    raw_data = {}
    try:
        raw_data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        handle_event(raw_data)
    except Exception as e:  # hook hỏng không chặn việc
        print(f"agent_hooks: {type(e).__name__}: {e}", file=sys.stderr)
        if isinstance(raw_data, dict) and detect_harness(raw_data) == "antigravity":
            print("{}")


if __name__ == "__main__":
    main()
