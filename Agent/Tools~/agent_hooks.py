"""Hook Claude Code canh luật của bộ Agent/ bằng máy, thay vì kỷ luật của agent, và lệnh cài chúng vào dự án.

    python -X utf8 -I agent_hooks.py install [--check] [--extension <Agent/ của phần mở rộng>]
    python -X utf8 -I agent_hooks.py selftest

`install` đưa dự án về khớp Horcrux: file mồi `.claude/skills/<việc>/SKILL.md` cho mỗi `Agent/Skills/<việc>` (tạo,
cập nhật description, xoá file mồi của skill đã bỏ) và hook dưới đây trong `.claude/settings.json` (giữ hook khác).
`--check` chỉ in phần lệch, mã thoát 1 khi lệch. Gốc dự án: `CLAUDE_PROJECT_DIR`, không có thì thư mục gần nhất phía
trên Horcrux có `ProjectSettings/` (Horcrux ở `Assets/Horcrux` hay lồng trong repo khác đều được).
`--extension` ghi một phần mở rộng vào `.claude/horcrux.json`; từ đó mỗi lần `install` cài cả file mồi skill và hook nó
khai trong `extension.json`. Mỗi script hook một dòng lệnh riêng trong `settings.json`, nhận nhau theo đường dẫn script,
nên hook của Horcrux và của phần mở rộng không ghi đè nhau. Hai bản Horcrux trong một dự án thì từ chối cài.

Không tham số thì là hook: đọc JSON trên stdin, rẽ theo `hook_event_name`.

    SessionStart startup         lệch như `install --check` thì báo agent và developer chạy `install`.
    SessionStart compact         nhắc agent đọc lại trọn luật nền: sau compact chỉ còn bản tóm tắt.
    PreToolUse  Bash|PowerShell  chặn `git add -A|-u|.`, `git commit -a`, commit không pathspec (`-- <paths>`) ngoài lúc
                                 merge; commit vào `Agent/` mà lệnh kiểm của chính repo đó (Horcrux: `check_agent.py
                                 --own`, không lẫn lỗi của phần mở rộng) báo lỗi ở chính file được commit;
                                 trên Windows, lệnh Bash có `\\\\` trong thân heredoc hay nháy đơn (tới chương trình chỉ còn `\\`).
                                 Mã Python viết thẳng trong lệnh (heredoc, `-c`) vừa `.replace(` trên chuỗi vừa ghi file:
                                 chặn lần đầu, chỉ sang `text_edit.py`; chạy lại nguyên lệnh thì qua.
    PreToolUse  Edit|Write       chặn sửa mục developer-only của `horcrux.md`.
    Pre/PostToolUse mcp__*unity* chụp file `ProjectSettings/` khác HEAD trước và sau lệnh; lệnh vừa ghi file nào thì báo
                                 agent trả lại (file sạch trước lệnh mà chỉ khác xuống dòng: `git checkout`).
    PostToolUse Edit|Write       ghi file `.cs` agent vừa sửa vào `Library/HorcruxVerify/agent-edits/<session>.txt`.
    PostToolUse Bash|PowerShell|Edit|Write  báo agent khi git ghi nhận ≥ 10 dòng của một file đổi chỉ vì CR cuối dòng
                                 (dự án và submodule; mỗi file một lần cho mỗi lần sửa).
    Stop                         không cho dừng khi có `.cs` agent sửa sau lần `verify.sh` xanh cuối (OK, hoặc chỉ còn fail có sẵn)
                                 (`Library/HorcruxVerify/last-ok`); lần chặn thứ hai trong cùng lượt dừng thì để qua.
                                 Bỏ qua file trong thư mục đuôi `~` và file ngoài gốc dự án (script đo ở thư mục tạm).
                                 Lượt `verify.sh` đang chạy (`Library/HorcruxVerify/running`, pid còn sống) bắt đầu sau
                                 mọi file đó thì để qua: lượt xong sẽ báo agent và ghi mốc.

Mỗi lần chặn hay nhắc ghi một dòng vào `Library/HorcruxVerify/hook-log.jsonl` (luật: git-add-all, git-commit-all,
commit-no-pathspec, agent-check, bash-backslash, hand-replace, editor-setting, dev-only, verify-stale, verify-running, eol-churn, install-drift, compact-reread); `context_audit.py
hooks` đếm.

Hook hỏng (ngoại lệ) thì im lặng để qua: một hook lỗi không được chặn việc của developer.
"""
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import time

TOOLS = pathlib.Path(__file__).resolve().parent
AGENT = TOOLS.parent

# -I bỏ thư mục script khỏi sys.path: nạp check_agent theo đường dẫn để dấu developer-only chỉ định nghĩa một nơi.
# Không ghi __pycache__ cạnh tool trong repo.
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("check_agent", TOOLS / "check_agent.py")
check_agent = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_agent)


def project_dir(data):
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return pathlib.Path(env)
    return check_agent.PROJECT or AGENT.parent.parent.parent  # ngoài dự án: coi như <project>/Assets/Horcrux/Agent


def state_dir(data):
    return project_dir(data) / "Library" / "HorcruxVerify"


def log_event(data, rule, detail=""):
    """Một dòng mỗi lần hook chặn hay nhắc, để `context_audit.py hooks` đếm luật nào bị vấp."""
    try:
        log = state_dir(data) / "hook-log.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "session": data.get("session_id", ""),
                                "event": data.get("hook_event_name", ""), "rule": rule,
                                "detail": " ".join(detail.split())[:200]}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def deny(data, rule, detail, reason):
    log_event(data, rule, detail)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))


# ---------- lệnh shell ----------

HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1.*?^[ \t]*\2[ \t]*$", re.S | re.M)
PS_HERE = re.compile(r"@(['\"])\r?\n.*?\r?\n\1@", re.S)
QUOTED = re.compile(r'"(?:\\.|[^"\\])*"|\'[^\']*\'')
SEP = re.compile(r"&&|\|\||[;|&\n]")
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


def git_calls(command, cwd):
    """(thư mục chạy, lệnh con, tham số) cho mỗi lần gọi git; theo `cd`, `Set-Location`, `-C`."""
    here = pathlib.Path(cwd)
    for toks in segments(command):
        if not toks:
            continue
        if toks[0] in ("cd", "Set-Location", "pushd") and len(toks) > 1:
            here = (here / native(toks[-1])).resolve()
            continue
        if pathlib.PurePath(toks[0]).name.lower() not in ("git", "git.exe"):
            continue
        i, where = 1, here
        while i < len(toks) and toks[i].startswith("-"):
            if toks[i] == "-C" and i + 1 < len(toks):
                where = (where / native(toks[i + 1])).resolve()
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


def agent_check_command(top):
    """Lệnh kiểm bộ Agent/ của repo `top`: Horcrux thì `check_agent.py`, repo phần mở rộng thì lệnh `check` nó khai.
    Horcrux chạy `--own`: lỗi của phần mở rộng in theo đường dẫn dưới `Agent/` của nó, trùng đường dẫn tương đối với file
    Horcrux nên lọc theo đường dẫn không tách được."""
    agent = top / "Agent"
    if (agent / "horcrux.md").exists():
        return [str(agent / "Tools~" / "check_agent.py"), "all", "--base", "HEAD", "--own"]
    try:
        script, *args = json.loads((agent / "extension.json").read_text(encoding="utf-8"))["check"].split()
    except (OSError, ValueError, KeyError):
        return None
    return [str(agent / script), *args]


def agent_errors(top, paths, command):
    """Dòng lỗi của lệnh kiểm thuộc chính các file sắp commit dưới Agent/."""
    rels = []
    for p in paths:
        try:
            rels.append(p.resolve().relative_to(top / "Agent").as_posix())
        except ValueError:
            continue
    if not rels:
        return []
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", *command], capture_output=True, cwd=top)
    keys = set(rels)
    keys |= {parts[1] for parts in (rel.split("/") for rel in rels) if len(parts) > 2 and parts[0] in ("Rules", "Skills")}
    out = []
    for line in r.stdout.decode("utf-8").replace("\\", "/").splitlines():
        error = "VƯỢT TRẦN" in line or "ĐÃ BỊ ĐỔI" in line or "THIẾU DẤU" in line or re.match(
            r"(KHÔNG CÓ|THIẾU|TRA CỨU TRỎ HỤT|CÒN BẪY|SAI DÒNG)", line)
        if not error:
            continue
        if "developer-only" in line:
            if "horcrux.md" in keys:
                out.append(line.strip())
        elif any(re.search(rf"(^|[\s/]){re.escape(k)}($|[\s/:])", line) for k in keys):
            out.append(line.strip())
    return out


def literal_double_backslash(command):
    """Thân heredoc và chuỗi nháy đơn chứa `\\\\`: bash giữ nguyên văn chỗ đó, nhưng Bash tool trên Windows (Git Bash) gộp
    `\\\\` thành `\\` lúc khởi tiến trình, sau hook — chương trình nhận khác điều agent viết, thường không báo lỗi.
    Trong nháy kép và ngoài nháy bash tự gộp `\\\\` nên kết quả như nhau: để qua."""
    hits = [m.group(0).split("\n", 1)[0] for m in HEREDOC.finditer(command) if "\\\\" in m.group(0)]
    hits += [q for q in re.findall(r"'[^'\n]*'", HEREDOC.sub(" ", command)) if "\\\\" in q]
    return hits


PYTHON = re.compile(r"(^|[\s;&|(/\\])(python3?|py)(\.exe)?\s", re.I)
STR_REPLACE = re.compile(r"\.replace\(\s*(?![bB]['\"])")
FILE_WRITE = re.compile(r"\.write_text\(|\.write_bytes\(|\.write\(")


def inline_python(command):
    """Mã Python viết thẳng trong lệnh: thân heredoc của dòng gọi python, và chuỗi sau `python -c`."""
    codes = [m.group(0) for m in HEREDOC.finditer(command)
             if PYTHON.search(command[command.rfind("\n", 0, m.start()) + 1:m.start()] + " ")]
    for toks in segments(command):
        if toks and PYTHON.search(" " + toks[0] + " ") and "-c" in toks[:-1]:
            codes.append(toks[toks.index("-c") + 1])
    return codes


def hand_replace(command):
    """Script tay thay chuỗi trên str rồi ghi file — việc `text_edit.py` làm sẵn. Thay trên bytes (sửa xuống dòng) để qua."""
    return [c for c in inline_python(command) if STR_REPLACE.search(c) and FILE_WRITE.search(c)]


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


def pre_shell(data):
    command = data.get("tool_input", {}).get("command", "")
    if os.name == "nt" and data.get("tool_name") == "Bash":
        hits = literal_double_backslash(command)
        if hits:
            return deny(data, "bash-backslash", hits[0],
                        "Lệnh có `\\\\` trong thân heredoc hoặc chuỗi nháy đơn: Bash tool trên Windows gộp `\\\\` thành `\\` "
                        "trước khi bash chạy, chương trình nhận khác điều bạn viết (" + hits[0][:60] + "). Ghi script, "
                        "nội dung bằng Write rồi chạy file; sửa file bằng Edit.")
    # 2026-12, một lượt chạy Plan: 11 heredoc tự viết hàm thay chuỗi (agent chính 5, subagent 6) dù tool đã có.
    if hand_replace(command) and first_time(data, "hand-replace", command):
        tool = rel(AGENT.parent / "Editor" / "TextEdit" / "Tools~" / "text_edit.py", project_dir(data))
        return deny(data, "hand-replace", command[:200],
                    f"Script Python tự thay chuỗi rồi ghi file: dùng `python -X utf8 -I {tool} apply <spec.json>` — "
                    "spec `{\"<file>\": [[\"<cũ>\", \"<mới>\"], …]}` ghi bằng Write; tool soát mọi cặp khớp đúng một lần "
                    "rồi mới ghi, giữ CRLF, BOM, sửa nhiều file một lệnh. Sửa vài chỗ một file thì Edit. Cần regex hay "
                    "logic tool không làm được thì chạy lại nguyên lệnh này: lần hai sẽ qua.")
    if "git" not in command:
        return
    for where, sub, args in git_calls(command, data.get("cwd") or os.getcwd()):
        if sub == "add":
            bad = [a for a in args if a in ("-A", "--all", "-u", "--update", ".", "*", ":/") or
                   short_flags([a], "A") or short_flags([a], "u")]
            if bad:
                return deny(data, "git-add-all", command,
                            f"`git add {' '.join(bad)}` gom cả file developer đang sửa. Add từng file: "
                            "`git add -- <file mới>` (workflow › tra cứu › Git).")
        if sub != "commit":
            continue
        if "--all" in args or short_flags([a for a in args if not a.startswith("--")], "a"):
            return deny(data, "git-commit-all", command,
                        "`git commit -a` lấy mọi file đã sửa. Commit theo pathspec: `git commit -m … -- <paths>`.")
        if "--" in args:
            paths = [where / native(p) for p in args[args.index("--") + 1:]]
        elif any(a.startswith("--pathspec-from-file") for a in args) or in_merge(where):
            continue
        else:
            return deny(data, "commit-no-pathspec", command,
                        "Commit không pathspec lấy cả index, kể cả file developer đã stage. Ghi rõ phần của việc: "
                        "`git commit -m … -- <paths>` (workflow › tra cứu › Git).")
        top = git(where, "rev-parse", "--show-toplevel")
        check = agent_check_command(pathlib.Path(top)) if top else None
        if check:
            errs = agent_errors(pathlib.Path(top), paths, check)
            if errs:
                return deny(data, "agent-check", "; ".join(errs),
                            "Lệnh kiểm bộ Agent/ báo lỗi ở file sắp commit — sửa trước khi commit:\n" + "\n".join(errs))


# ---------- sửa file ----------

def is_horcrux_md(path):
    p = pathlib.Path(path)
    return p.name == "horcrux.md" and p.parent.name == "Agent" and (p.parent / "Rules").is_dir()


def pre_edit(data):
    ti = data.get("tool_input", {})
    path = ti.get("file_path", "")
    if not is_horcrux_md(path):
        return
    old = pathlib.Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    if data.get("tool_name") == "Write":
        new = ti.get("content", "")
    else:
        edits = ti.get("edits") or [ti]
        new = old
        for e in edits:
            a, b = e.get("old_string", "").replace("\r\n", "\n"), e.get("new_string", "").replace("\r\n", "\n")
            if not a or a not in new:
                return  # Edit sẽ tự báo không khớp
            new = new.replace(a, b) if e.get("replace_all") else new.replace(a, b, 1)
    if check_agent.dev_block(old) != check_agent.dev_block(new.replace("\r\n", "\n")):
        deny(data, "dev-only", path,
             "Mục developer-only của horcrux.md chỉ developer gõ. Thấy lỗi ở đó thì báo trong chat, không sửa.")


def post_edit(data):
    path = data.get("tool_input", {}).get("file_path", "")
    if not path.endswith(".cs"):
        return
    log = state_dir(data) / "agent-edits" / f"{data.get('session_id', 'unknown')}.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    seen = set(log.read_text(encoding="utf-8").splitlines()) if log.exists() else set()
    if path not in seen:
        with log.open("a", encoding="utf-8") as f:
            f.write(path + "\n")


# ---------- kiểu xuống dòng ----------

# Dưới ngưỡng này là vài dòng sửa thật lẫn CR, không phải đổi kiểu cả file.
EOL_CHURN_MIN_LINES = 10


def numstat(repo, paths, *extra):
    """{đường dẫn trong repo: dòng thêm + bớt} của file tracked đang sửa; file nhị phân bỏ qua."""
    # quotepath=false: tên có dấu không bị git đổi thành chuỗi bát phân trong nháy.
    out = git(repo, "-c", "core.quotepath=false", "diff", "--numstat", *extra,
              *(["--", *paths] if paths else [])) or ""
    counts = {}
    for line in out.splitlines():
        added, deleted, path = line.split("\t", 2)
        if added != "-":
            counts[path] = int(added) + int(deleted)
    return counts


def eol_churn(repo, paths=None):
    """{đường dẫn: số dòng git ghi đổi chỉ vì CR cuối dòng}. Đo trên diff, không trên byte: `core.autocrlf=true`
    chuẩn hoá CR nên đổi kiểu xuống dòng không thành diff; `autocrlf=false` hay file `-text` thì thành diff cả file."""
    raw = numstat(repo, paths)
    if not any(n >= EOL_CHURN_MIN_LINES for n in raw.values()):
        return {}
    real = numstat(repo, paths, "--ignore-cr-at-eol")
    return {p: n - real.get(p, 0) for p, n in raw.items() if n - real.get(p, 0) >= EOL_CHURN_MIN_LINES}


def project_repos(project):
    """Repo dự án và các submodule khai trong `.gitmodules`."""
    repos = [project]
    out = git(project, "config", "--file", ".gitmodules", "--get-regexp", r"submodule\..*\.path") or ""
    repos += [project / line.split(" ", 1)[1] for line in out.splitlines() if " " in line]
    return [r for r in repos if (r / ".git").exists()]


def post_eol(data):
    tool = data.get("tool_name")
    if tool in ("Edit", "Write", "MultiEdit"):
        path = pathlib.Path(data.get("tool_input", {}).get("file_path", ""))
        top = git(path.parent, "rev-parse", "--show-toplevel") if path.parent.is_dir() else None
        if not top:
            return
        churn = {pathlib.Path(top) / p: n for p, n in eol_churn(top, [str(path)]).items()}
    else:
        churn = {}
        for repo in project_repos(project_dir(data)):
            churn.update({repo / p: n for p, n in eol_churn(repo).items()})
    if not churn:
        return
    # Mỗi file báo một lần cho mỗi lần sửa (mtime), không lặp lại sau mọi lệnh shell kế tiếp.
    seen_file = state_dir(data) / "eol-reported" / f"{data.get('session_id', 'unknown')}.json"
    seen = json.loads(seen_file.read_text(encoding="utf-8")) if seen_file.exists() else {}
    fresh = {}
    for path, lines in churn.items():
        stamp = str(path.stat().st_mtime) if path.exists() else ""
        if seen.get(str(path)) != stamp:
            fresh[path] = lines
            seen[str(path)] = stamp
    if not fresh:
        return
    seen_file.parent.mkdir(parents=True, exist_ok=True)
    seen_file.write_text(json.dumps(seen, ensure_ascii=False), encoding="utf-8")
    # Diff đếm mỗi dòng hai lần (bớt bản cũ, thêm bản mới).
    listed = ", ".join(f"{p.name} ({n // 2} dòng)" for p, n in list(fresh.items())[:5]) + (" …" if len(fresh) > 5 else "")
    log_event(data, "eol-churn", " ".join(str(p) for p in fresh))
    print(json.dumps({"decision": "block", "reason":
                      f"Git ghi nhận dòng đổi chỉ vì CR cuối dòng: {listed}. Lệnh vừa chạy đã đổi kiểu xuống dòng "
                      "của file. Trả lại kiểu gốc bằng cách đọc ghi bytes (`sed -i -b`, Python `read_bytes`/"
                      "`write_bytes`), rồi kiểm `git diff --numstat` khớp với `git diff --numstat --ignore-cr-at-eol`."},
                     ensure_ascii=False))


# ---------- cài đặt Editor ----------

def is_unity_mcp(tool):
    return (tool or "").startswith("mcp__") and "unity" in tool.lower()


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
    key = data.get("tool_use_id") or f"{data.get('session_id', 'unknown')}-{data.get('tool_name', '')}"
    return state_dir(data) / "settings-snap" / (re.sub(r"[^\w.-]", "_", key) + ".json")


def pre_mcp(data):
    snap = snapshot_file(data)
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(json.dumps(dirty_settings(project_dir(data)), ensure_ascii=False), encoding="utf-8")


def post_mcp(data):
    """Lệnh MCP của Unity vừa ghi file trong `ProjectSettings/`: cài đặt Editor (Run In Background, auto-tick…) lưu trong
    file của project, Unity ghi ngay trong lệnh, đặt lại đúng giá trị cũ vẫn ghi lại bằng LF nên file còn hiện sửa
    (đo 2026-12). So với ảnh chụp trước lệnh nên chỉ báo file chính lệnh này ghi; file sạch trước lệnh mới được khuyên
    `git checkout`, file đã sửa từ trước có thể là việc của developer."""
    snap = snapshot_file(data)
    if not snap.exists():
        return
    before = json.loads(snap.read_text(encoding="utf-8"))
    snap.unlink()
    project = project_dir(data)
    changed = [p for p, t in dirty_settings(project).items() if before.get(p) != t]
    if not changed:
        return
    mine_file = state_dir(data) / "settings-dirtied" / f"{data.get('session_id', 'unknown')}.json"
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
        return
    log_event(data, "editor-setting", f"{data.get('tool_name')}: {' '.join(changed)}")
    print(json.dumps({"decision": "block", "reason":
                      f"`{data.get('tool_name')}` vừa ghi cài đặt Editor vào file của project:\n- " + "\n- ".join(lines)
                      + "\nTrả lại trước khi báo xong; vào Play để kiểm thì runner của Probe tự trả."}, ensure_ascii=False))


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
    if data.get("stop_hook_active"):
        return
    log = state_dir(data) / "agent-edits" / f"{data.get('session_id', 'unknown')}.txt"
    if not log.exists():
        return
    # Mốc là lượt verify chạy tới cuối gần nhất, xanh hay đỏ: agent đã có kết quả để báo. Chỉ tính lượt xanh thì fail
    # ngoài task (dữ liệu asset, test có sẵn đổi nhãn) làm hook ép chạy lại mỗi lượt dừng — đo 2026-11: 35 lần chặn/6 phiên.
    marks = [state_dir(data) / name for name in ("last-ok", "last-run")]
    ok_time = max((m.stat().st_mtime for m in marks if m.exists()), default=0)
    stale = [p for p in log.read_text(encoding="utf-8").splitlines()
             if compiled(data, p) and os.path.exists(p) and os.path.getmtime(p) > ok_time]
    note = ""
    started = running_verify(data) if stale else None
    if started is not None:
        # Lượt đang chạy nền phủ file sửa trước giờ nó bắt đầu; xong thì báo agent và ghi mốc. Chặn lúc này chỉ ép agent
        # trả lời giữa lúc chờ (2026-12: bốn lần). Cùng giây với giờ bắt đầu thì chưa chắc phủ: vẫn chặn.
        uncovered = [p for p in stale if os.path.getmtime(p) >= started]
        if not uncovered:
            log_event(data, "verify-running", " ".join(stale))
            return
        stale = uncovered
        note = " verify.sh đang chạy nền nhưng bắt đầu trước lần sửa này, nên không phủ: chờ lượt đó xong rồi chạy lại."
    if stale:
        log_event(data, "verify-stale", " ".join(stale))
        names = ", ".join(pathlib.Path(p).name for p in stale[:5]) + (" …" if len(stale) > 5 else "")
        print(json.dumps({"decision": "block", "reason":
                          f"Có {len(stale)} file .cs sửa sau lần verify.sh cuối ({names}). Chạy compile-check "
                          "(`verify.sh` theo lệnh của dự án) và dán dòng kết quả vào báo cáo; không chạy được "
                          "(Editor đóng, thiếu builder) thì nói rõ là chưa kiểm." + note}, ensure_ascii=False))


# ---------- cài vào dự án ----------

HOOKS = [  # (sự kiện, matcher, timeout giây); mọi sự kiện gọi cùng một lệnh
    ("SessionStart", "startup|compact", 10),
    ("PreToolUse", "Bash|PowerShell|Edit|Write|mcp__.*[Uu]nity.*", 30),
    ("PostToolUse", "Bash|PowerShell|Edit|Write|mcp__.*[Uu]nity.*", 10),
    ("Stop", None, 10),
]
STUB_TAIL = "; file này chỉ để Claude Code tìm thấy"
STUB_MARK = "Bản gốc nằm trong Horcrux" + STUB_TAIL
# Mỗi lần gọi model gửi lại cả context: phiên dài trung vị 200–540k token × 350–420 lần gọi là ~2/3 hạn mức (đo 2026-11,
# 12 phiên). Compact ở cửa sổ 300k giữ context dưới đó; dự án đã tự đặt giá trị khác thì giữ.
ENV_DEFAULTS = {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "300000"}


def agent_rel(project):
    return pathlib.Path(os.path.relpath(AGENT, project)).as_posix()


def rel(path, project):
    return pathlib.Path(os.path.relpath(path, project)).as_posix()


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


def registered(project, add=None):
    """(phần mở rộng đã đăng ký kèm `add`, nội dung sổ đăng ký cần ghi hoặc None khi sổ đã đúng)."""
    registry = project / check_agent.REGISTRY
    old = json.loads(registry.read_text(encoding="utf-8")) if registry.exists() else {}
    paths = list(old.get("extensions", []))
    if add and rel(pathlib.Path(add).resolve(), project) not in paths:
        paths.append(rel(pathlib.Path(add).resolve(), project))
    text = None if paths == old.get("extensions", []) else json.dumps({**old, "extensions": paths}, indent=2) + "\n"
    exts = [(project / path, json.loads((project / path / "extension.json").read_text(encoding="utf-8")))
            for path in paths]
    return exts, text


def horcrux_copies(project, exts):
    """Các bản Horcrux Unity sẽ compile trong dự án: bản này, `Assets/Horcrux`, bản lồng cạnh `Agent/` phần mở rộng.
    Hai bản là hai assembly `com.horcrux.editor`, Unity từ chối cả hai."""
    spots = {AGENT.parent.resolve(), (project / "Assets" / "Horcrux").resolve()}
    spots |= {(root.parent / "Horcrux").resolve() for root, _ in exts}
    return sorted(s for s in spots if (s / "Editor" / "com.horcrux.editor.asmdef").exists())


def plan(project, add=None):
    """[(việc, đường dẫn, nội dung hoặc None khi xoá)] để dự án khớp Horcrux và các phần mở rộng đã đăng ký."""
    acts = []
    exts, registry_text = registered(project, add)
    if registry_text:
        acts.append(("đăng ký", project / check_agent.REGISTRY, registry_text))
    want = wanted_stubs(project, exts)
    for name, text in want.items():
        stub = project / ".claude" / "skills" / name / "SKILL.md"
        if not stub.exists():
            acts.append(("tạo", stub, text))
        elif stub.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            acts.append(("cập nhật", stub, text))
    for stub in sorted((project / ".claude" / "skills").glob("*/SKILL.md")):
        if stub.parent.name not in want and STUB_TAIL in stub.read_text(encoding="utf-8"):
            acts.append(("xoá", stub, None))

    path = project / ".claude" / "settings.json"
    raw = path.read_bytes().decode("utf-8") if path.exists() else ""  # read_text nuốt \r\n, mất kiểu xuống dòng gốc
    old = json.loads(raw) if raw.strip() else {}
    new = merge_hooks(json.loads(json.dumps(old)), wanted_hooks(project, exts), project)
    env = new.setdefault("env", {})
    for key, value in ENV_DEFAULTS.items():
        env.setdefault(key, value)
    if new != old:
        text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
        acts.append(("ghi hook, env", path, text.replace("\n", "\r\n") if "\r\n" in raw else text))
    return acts


def install(check, add=None):
    project = project_dir({})
    acts = plan(project, add)
    copies = horcrux_copies(project, registered(project, add)[0])
    if len(copies) > 1:
        print("HAI BẢN HORCRUX trong một dự án:", ", ".join(rel(c, project) for c in copies),
              "— giữ một bản (bản lồng thì không checkout submodule đó) rồi cài lại.")
        return 1
    for verb, path, _ in acts:
        print(f"{verb:9} {path.relative_to(project).as_posix()}")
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


def session_start(data):
    project = project_dir(data)
    if data.get("source") == "compact":
        # Luật đọc bằng Read chỉ còn bản tóm tắt sau compact; CLAUDE.md thì được nạp lại nguyên văn.
        log_event(data, "compact-reread")
        msg = ("Phiên vừa compact: nội dung luật đọc đầu phiên chỉ còn bản tóm tắt. Trước bước tiếp, đọc lại trọn "
               + ", ".join(f"`{f}`" for f in reread_list(project))
               + ", và rule, skill, memory hàng bảng chỉ dẫn của việc đang làm.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}},
                         ensure_ascii=False))
        return
    acts = plan(project)
    if acts:
        log_event(data, "install-drift", ", ".join(f"{v} {p.name}" for v, p, _ in acts))
        what = ", ".join(f"{verb} {path.relative_to(project).as_posix()}" for verb, path, _ in acts[:4])
        msg = (f"Bộ Agent của dự án lệch Horcrux ({len(acts)} mục: {what}{' …' if len(acts) > 4 else ''}). Chạy "
               f"`python -X utf8 -I {agent_rel(project)}/Tools~/agent_hooks.py install` rồi commit phần đổi.")
        print(json.dumps({"systemMessage": msg, "hookSpecificOutput": {
            "hookEventName": "SessionStart", "additionalContext": msg}}, ensure_ascii=False))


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
        big = "# workflow — kinh nghiệm\n\n`workflow` › Mục không có\n" + "x" * 9500 + "\n"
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
        bad += selftest_hand_replace() + selftest_editor_setting(project) + selftest_stop(project)
        bad += selftest_git_dir(top)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for b in bad:
        print("SAI", b)
    print("selftest:", "OK" if not bad else f"{len(bad)} ca sai")
    return 1 if bad else 0


def selftest_hand_replace():
    edit = "p.write_text(p.read_text().re" + "place('a', 'b'))"  # nối chuỗi: tự file này không thành mẫu bị bắt
    cases = [  # (lệnh, phải bắt)
        (f"cd x && python -X utf8 - <<'EOF'\nimport pathlib\np = pathlib.Path('f')\n{edit}\nEOF", True),
        (f'python3 -c "import pathlib; p = pathlib.Path(1); {edit}"', True),
        (f"python - <<'EOF'\np.write_bytes(p.read_bytes().re" + "place(b'\\r\\n', b'\\n'))\nEOF", False),  # sửa xuống dòng
        (f"python - <<'EOF'\nprint('x'.re" + "place('a', 'b'))\nEOF", False),  # không ghi file
        (f"cat > f.txt <<'EOF'\n{edit}\nEOF", False),  # heredoc không đưa vào python
        ("python -X utf8 -I text_edit.py apply spec.json", False),
    ]
    return [f"hand-replace {'sót' if want else 'bắt nhầm'}: {cmd[:50]!r}"
            for cmd, want in cases if bool(hand_replace(cmd)) != want]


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
                    f"cd {form}/Agent && cd .. && git commit -m x"):
            got = [where for where, _, _ in git_calls(cmd, str(top.parent))]
            if got != [top.resolve()]:
                bad.append(f"thư mục git, {cmd[:60]!r}: {got}")
    return bad


def selftest_stop(project):
    """Chưa có mốc verify: file Unity compile thì chặn dừng lượt, file không vào assembly nào thì im lặng."""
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
            time.sleep(0.05)  # mtime phải khác lần ghi trước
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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["install"]:
        add = sys.argv[sys.argv.index("--extension") + 1] if "--extension" in sys.argv else None
        sys.exit(install("--check" in sys.argv, add))
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        event, tool = data.get("hook_event_name"), data.get("tool_name")
        if event == "PreToolUse" and tool in ("Bash", "PowerShell"):
            pre_shell(data)
        elif event == "PreToolUse" and tool in ("Edit", "Write", "MultiEdit"):
            pre_edit(data)
        elif event == "PostToolUse" and tool in ("Edit", "Write", "MultiEdit"):
            post_edit(data)
            post_eol(data)
        elif event == "PostToolUse" and tool in ("Bash", "PowerShell"):
            post_eol(data)
        elif event == "PreToolUse" and is_unity_mcp(tool):
            pre_mcp(data)
        elif event == "PostToolUse" and is_unity_mcp(tool):
            post_mcp(data)
        elif event == "Stop":
            stop(data)
        elif event == "SessionStart":
            session_start(data)
    except Exception as e:  # hook hỏng không chặn việc
        print(f"agent_hooks: {type(e).__name__}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
