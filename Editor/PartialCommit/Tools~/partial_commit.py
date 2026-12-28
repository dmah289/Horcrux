"""Commit đúng các hunk đã chọn, không đụng index và working tree của người khác.

  python partial_commit.py list <path>...
      In các hunk (diff -U0 của working tree so với HEAD), đánh số từ 1 theo từng file.
  python partial_commit.py save <file> --hunks <path>:<n,n-m>...
      Ghi nội dung các hunk đã chọn ra file, in lại danh sách có dấu * ở hunk đã lưu.
  python partial_commit.py locate <file>
      In tham số --hunks với số hiện tại của các hunk đã lưu, dùng khi phiên khác sửa hay commit cùng file làm số trôi.
      Hunk đã đổi, dính hunk liền cạnh hay đã commit thì từ chối.
  python partial_commit.py commit -m <message|@file> [--hunks <path>:<n,n-m>]... [--whole <path>]... [--patch <file>]...
                                   [--ids <path>:<id,id,...>]... [--block <path>:<đầu tiêu đề>]...
                                   [--drop <path>:<đầu dòng>]... [--untrack <path>]...
      Dựng tree từ HEAD + các hunk/file đã chọn trong một index tạm, tạo commit, dời nhánh hiện tại lên commit đó.
      Index thật: path nào chưa ai stage (index == HEAD cũ) thì theo commit mới; path đã stage riêng thì giữ và cảnh báo.
      --patch: hunk sửa tay khi hai người sửa hai dòng liền nhau — chép hunk từ `git diff -U0 HEAD -- <path>`, chỉ giữ
      dòng của mình, sửa số dòng phía cũ và số đếm trong header; số phía mới tool tự đánh lại.
      --ids: file JSONL dùng chung (mỗi dòng một object có "id"): lấy file của HEAD, thay dòng có id đã kê bằng dòng ở
      working tree, chèn id mới sau id gần nhất phía trên mà HEAD có; dòng khác giữ như HEAD.
      --block: file Markdown nhiều session cùng thêm khối `### ` (memory): như --ids, chọn khối theo đầu tiêu đề, khớp
      đúng một khối ở working tree; lặp được cho nhiều khối của một file.
      --drop: commit riêng việc xoá một dòng (hàng backlog) khi phiên khác cũng sửa file: lấy file của HEAD, bỏ đúng
      một dòng bắt đầu bằng chuỗi đã cho; dòng đó phải đã rời working tree; lặp được cho nhiều dòng của một file.
      --untrack: file ra khỏi git mà vẫn ở trên đĩa (đã vào .gitignore); nhận @<file> như --whole.
  python partial_commit.py changed [--exclude <path>]...
      In mọi path khác HEAD, mỗi dòng một path: sửa, xoá, mới chưa track, con trỏ submodule đã đổi commit. File dời ra
      hai path (tên cũ xoá, tên mới thêm). --exclude bỏ đúng path đó hoặc cả thư mục đó. Ghi ra file, soát, rồi
      đưa vào `commit --whole @<file>`.
  python partial_commit.py lock
      Git báo index.lock tồn tại: khoá còn chủ hay mồ côi, và làm gì tiếp. Mã 1 khi còn khoá.
  python partial_commit.py selftest

Đường dẫn tính từ gốc repo chứa thư mục hiện tại (submodule thì chạy trong submodule). --whole nhận cả file xoá và
con trỏ submodule (gitlink lấy HEAD của submodule); --whole @<file> đọc danh sách path, mỗi dòng một path, bỏ dòng
trống và dòng `#`.
"""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

LOCK_WAIT = 5  # giây chờ một lệnh git khác nhả index trước khi coi là kẹt
COMMAND_MAX = 8000  # ký tự một dòng lệnh còn dán chạy được ở mọi shell của Windows (cmd 8.191)


def git(args, cwd, env=None, data=None, check=True):
    result = subprocess.run(["git", *args], cwd=cwd, env=env, input=data, capture_output=True)
    if check and result.returncode != 0:
        sys.exit(f"git {' '.join(args)}: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout


def split_hunks(root, path):
    diff = git(["diff", "--no-color", "--no-ext-diff", "-U0", "HEAD", "--", path], root)
    header, hunks = [], []
    for line in diff.splitlines(keepends=True):
        if line.startswith(b"@@"):
            hunks.append([line])
        elif hunks:
            hunks[-1].append(line)
        else:
            header.append(line)
    return b"".join(header), [b"".join(h) for h in hunks]


HUNK_HEADER = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def renumber(hunks):
    """Đánh lại số dòng phía mới theo đúng các hunk sẽ áp. git apply --unidiff-zero đặt hunk chỉ-chèn theo số phía mới;
    số của diff đầy đủ đã cộng độ lệch của cả hunk bị bỏ qua, nên giữ nguyên thì dòng chèn vào sai chỗ, không báo lỗi."""
    out, delta = [], 0
    for hunk in hunks:
        first, rest = hunk.split(b"\n", 1)
        m = HUNK_HEADER.match(first)
        if not m:
            sys.exit(f"header hunk lạ: {first[:60]!r}")
        old_start = int(m.group(1))
        old_count = 1 if m.group(2) is None else int(m.group(2))
        new_count = 1 if m.group(4) is None else int(m.group(4))
        new_start = old_start + delta + (1 if old_count == 0 else 0)
        tail = first[m.end():]
        out.append(b"@@ -%d,%d +%d,%d @@%s\n%s" % (old_start, old_count, new_start, new_count, tail, rest))
        delta += new_count - old_count
    return out


def split_patch(patch, name):
    """Tách patch nhiều file thành (header, hunks) từng file."""
    files = []
    for line in patch.splitlines(keepends=True):
        if line.startswith(b"diff --git"):
            files.append([[line], []])
        elif not files:
            sys.exit(f"{name}: thiếu dòng 'diff --git' trước dòng đầu; chép cả header (diff --git, ---, +++) từ git diff")
        elif line.startswith(b"@@"):
            files[-1][1].append(line)
        elif files and files[-1][1]:
            files[-1][1][-1] += line
        else:
            files[-1][0].append(line)
    return [(b"".join(h), hs) for h, hs in files]


def line_id(line):
    """`id` của một dòng JSONL dạng chữ để so với id gõ ở dòng lệnh (số 1 thành "1"); None khi không có id."""
    try:
        row = json.loads(line)
    except ValueError:
        return None
    value = row.get("id") if isinstance(row, dict) else None
    return value if value is None or isinstance(value, str) else json.dumps(value)


def merge_ids(path, head_text, work_text, ids):
    """Nội dung file = HEAD, thay dòng có id đã kê bằng dòng working tree, chèn id mới sau id gần nhất phía trên mà HEAD
    có (không có thì lên đầu). Giữ kiểu xuống dòng và dòng trống cuối của HEAD."""
    newline = b"\r\n" if b"\r\n" in head_text else b"\n"
    head_lines = head_text.splitlines()
    work_lines = [line for line in work_text.splitlines() if line.strip()]
    work_ids = [line_id(line) for line in work_lines]
    head_ids = [line_id(line) for line in head_lines]
    for wanted in ids:
        count = work_ids.count(wanted)
        if count != 1:
            sys.exit(f"{path}: id {wanted} có {count} dòng ở working tree (cần đúng 1); xoá dòng thì dùng --patch")
        if head_ids.count(wanted) > 1:
            sys.exit(f"{path}: id {wanted} có {head_ids.count(wanted)} dòng ở HEAD")
    by_id = {own: line for line, own in zip(work_lines, work_ids) if own in ids}
    after = {}  # id neo của HEAD (None là đầu file) → dòng mới chèn sau nó, theo thứ tự working tree
    for index, own in enumerate(work_ids):
        if own in ids and own not in head_ids:
            anchor = next((work_ids[k] for k in range(index - 1, -1, -1)
                           if work_ids[k] is not None and work_ids[k] in head_ids), None)
            after.setdefault(anchor, []).append(by_id[own])
    out = after.pop(None, [])
    for line, own in zip(head_lines, head_ids):
        out.append(by_id[own] if own in ids else line)
        if own is not None:
            out += after.pop(own, [])  # pop: id neo lặp ở HEAD thì dòng mới chỉ chèn một lần, sau lần đầu
    tail = newline if head_text.endswith(b"\n") or not head_text else b""
    return newline.join(out) + tail


HEADING = re.compile(rb"^#{1,3} ")


def md_segments(lines):
    """Cắt file Markdown tại mọi tiêu đề cấp 1–3 ngoài khối code. Trả [(khoá, dòng)]: khoá là chữ sau `### ` của khối
    memory, None cho phần mở đầu và đoạn dưới tiêu đề cấp 1, 2."""
    segments, fenced = [[None, []]], False
    for line in lines:
        if line.lstrip().startswith(b"```"):
            fenced = not fenced
        if not fenced and HEADING.match(line):
            key = line[4:].strip().decode("utf-8") if line.startswith(b"### ") else None
            segments.append([key, []])
        segments[-1][1].append(line)
    return segments


def merge_blocks(path, head_text, work_text, wanted):
    """Nội dung file = HEAD, thay khối `### ` đã kê bằng bản working tree, chèn khối mới sau khối gần nhất phía trên mà
    HEAD có (không có thì sau phần mở đầu). `wanted`: đầu tiêu đề, mỗi cái phải khớp đúng một khối ở working tree. Khoảng
    trống cuối mỗi khối: khối thay giữ của HEAD, khối chèn cách khối sau một dòng; đuôi file giữ như HEAD."""
    newline = b"\r\n" if b"\r\n" in head_text else b"\n"
    head = md_segments(head_text.splitlines())
    work = md_segments(work_text.splitlines())
    head_keys = [key for key, _ in head if key is not None]
    keys = []
    for prefix in wanted:
        found = [key for key, _ in work if key is not None and key.startswith(prefix)]
        if len(found) != 1:
            sys.exit(f"{path}: tiêu đề '{prefix}' khớp {len(found)} khối ở working tree (cần đúng 1); xoá khối thì dùng --patch")
        if head_keys.count(found[0]) > 1:
            sys.exit(f"{path}: khối '{found[0]}' có {head_keys.count(found[0])} lần ở HEAD")
        keys.append(found[0])

    def split_gap(lines):
        body = list(lines)
        while body and not body[-1].strip():
            body.pop()
        return body, len(lines) - len(body)

    by_key = {key: split_gap(lines)[0] for key, lines in work if key in keys}
    after = {}  # khoá neo của HEAD (None là phần mở đầu) → khối mới chèn sau nó, theo thứ tự working tree
    anchor = None
    for key, _ in work:
        if key in keys and key not in head_keys:
            after.setdefault(anchor, []).append(by_key[key])
        elif key is not None and key in head_keys:
            anchor = key
    # phần mở đầu: mọi đoạn trước khối `### ` đầu tiên của HEAD (tiêu đề `#`, lời dẫn)
    lead_end = next((i for i, (key, _) in enumerate(head) if key is not None), len(head)) - 1
    items = []  # [thân, số dòng trống sau]
    for index, (key, lines) in enumerate(head):
        body, gap = split_gap(lines)
        if body or index:
            items.append([by_key[key] if key in keys else body, gap])
        if index == max(lead_end, 0) or key is not None:
            items += [[block, 1] for block in after.pop(None if index == max(lead_end, 0) else key, [])]
    end_gap = split_gap(head[-1][1])[1] if head[-1][1] else 0
    for item, following in zip(items, items[1:]):
        if following and not item[1]:
            item[1] = 1  # khối liền sau khối cuối cũ của HEAD cần một dòng trống ngăn
    if items:
        items[-1][1] = end_gap
    out = [line for body, gap in items for line in body + [b""] * gap]
    tail = newline if head_text.endswith(b"\n") or not head_text else b""
    return newline.join(out) + tail


def drop_lines(path, head_text, work_text, prefixes):
    """Nội dung file = HEAD bỏ các dòng đã kê; mỗi đầu dòng phải khớp đúng một dòng của HEAD, và dòng đó phải đã rời
    working tree — còn đó thì người commit chưa xoá nó, hoặc gõ nhầm đầu dòng. Giữ kiểu xuống dòng và đuôi file của HEAD."""
    newline = b"\r\n" if b"\r\n" in head_text else b"\n"
    head_lines = head_text.splitlines()
    work_lines = set(work_text.splitlines())
    drop = {}
    for prefix in prefixes:
        found = [i for i, line in enumerate(head_lines) if line.startswith(prefix.encode("utf-8"))]
        if len(found) != 1:
            sys.exit(f"{path}: đầu dòng '{prefix}' khớp {len(found)} dòng ở HEAD (cần đúng 1)")
        if found[0] in drop:
            sys.exit(f"{path}: '{drop[found[0]]}' và '{prefix}' trúng cùng một dòng")
        if head_lines[found[0]] in work_lines:
            sys.exit(f"{path}: dòng '{prefix}' còn ở working tree; xoá nó trước khi commit")
        drop[found[0]] = prefix
    out = [line for i, line in enumerate(head_lines) if i not in drop]
    tail = newline if head_text.endswith(b"\n") and out else b""
    return newline.join(out) + tail


def hunk_body(hunk):
    """Các dòng của hunk, bỏ header: số dòng và tên hàm ở header đổi theo sửa của người khác trong cùng file."""
    return hunk.decode("utf-8", "surrogateescape").split("\n")[1:]


def parse_picks(spec):
    picks = set()
    for part in spec.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            picks.update(range(int(lo), int(hi) + 1))
        else:
            picks.add(int(part))
    return picks


def chosen_hunks(root, specs):
    """[(path, header, mọi hunk, số đã chọn)] của các `--hunks <path>:<n,n-m>`."""
    parts = [spec.rsplit(":", 1) for spec in specs]
    paths = [path for path, _ in parts]
    repeated = sorted({p for p in paths if paths.count(p) > 1})
    if repeated:  # cùng lý do với --patch trong cmd_commit: hunk -U0 áp chồng thì số dòng trôi
        sys.exit(f"{repeated}: lặp ở nhiều --hunks; gom số hunk của một file vào một --hunks")
    out = []
    for path, numbers in parts:
        header, hunks = split_hunks(root, path)
        picks = parse_picks(numbers)
        missing = sorted(n for n in picks if not 1 <= n <= len(hunks))
        if missing:
            sys.exit(f"{path}: không có hunk {missing} (có {len(hunks)})")
        out.append((path, header, hunks, picks))
    return out


def print_hunks(path, hunks, marked=()):
    print(f"== {path}: {len(hunks)} hunk")
    for i, hunk in enumerate(hunks, 1):
        lines = hunk.splitlines()
        changed = [l.decode("utf-8", "replace")[:110] for l in lines[1:] if l[:1] in (b"+", b"-")][:2]
        span = lines[0].decode("utf-8", "replace").split("@@")[1].strip()
        print(f"{'*' if i in marked else ' '} {i:>3} {span:<18} {' | '.join(changed)}")


def cmd_list(root, paths):
    for path in paths:
        print_hunks(path, split_hunks(root, path)[1])


def cmd_save(root, target, hunk_specs):
    chosen = chosen_hunks(root, hunk_specs)
    saved = {path: [hunk_body(h) for n, h in enumerate(hunks, 1) if n in picks] for path, _, hunks, picks in chosen}
    with open(target, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
        json.dump(saved, f, ensure_ascii=False, indent=1)
    for path, _, hunks, picks in chosen:
        print_hunks(path, hunks, picks)


def cmd_locate(root, source):
    with open(source, encoding="utf-8", errors="surrogateescape") as f:
        saved = json.load(f)
    flags, lost = [], []
    for path, wanted in saved.items():
        now = [hunk_body(h) for h in split_hunks(root, path)[1]]
        # So số lần, không chỉ có hay không: phiên khác thêm một hunk giống hệt thì không biết hunk nào là của ai.
        gone = [body for body in wanted if now.count(body) != wanted.count(body)]
        lost += [f"{path}: hunk `{body[0][:80]}` lúc lưu có {wanted.count(body)}, nay có {now.count(body)}" for body in gone]
        found = [str(n) for n, body in enumerate(now, 1) if body in wanted and body not in gone]
        if found:
            flags.append(f'--hunks "{path}:{",".join(found)}"')
    if lost:
        sys.exit("\n".join(dict.fromkeys(lost)) + "\nđã sửa, đã commit, hay dính hunk liền cạnh: `list` file đó, thêm số mới "
                 "của nó vào phần còn tìm thấy rồi `save` lại\ncòn tìm thấy, CHƯA ĐỦ để commit: " + (" ".join(flags) or "không hunk nào"))
    print(" ".join(flags))


def changed_paths(root, excludes=()):
    # --no-renames: dò rename thì file dời chỉ còn tên mới, tên cũ không vào commit và vẫn nằm trong cây.
    # --ignore-submodules=dirty: submodule chỉ vào danh sách khi con trỏ đổi commit, không khi cây của nó bẩn.
    raw = git(["status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
               "--ignore-submodules=dirty"], root)
    paths = sorted({entry[3:].decode("utf-8") for entry in raw.split(b"\0") if entry})
    drop = [x.replace("\\", "/").rstrip("/") for x in excludes]
    return [p for p in paths if not any(p == x or p.startswith(x + "/") for x in drop)]


def expand_wholes(values):
    paths = []
    for value in values:
        if not value.startswith("@"):
            paths.append(value)
            continue
        with open(value[1:], encoding="utf-8") as f:
            paths += [line.strip() for line in f if line.strip() and not line.lstrip().startswith("#")]
    return paths


def index_entries(root):
    """{path: (mode, sha, bậc merge)} của index thật. Đọc trọn một lượt: hỏi git từng path thì mỗi path thêm một phần mười
    giây trên Windows, danh sách nghìn path mất nhiều phút."""
    rows = [row.split(b"\t", 1) for row in git(["ls-files", "-s", "-z"], root).split(b"\0") if row]
    return {path.decode("utf-8", "surrogateescape"): tuple(info.split(b" ")) for info, path in rows}


def tree_entries(root, rev):
    """{path: (mode, sha, b"0")} mọi file, con trỏ submodule của một commit; cùng dạng với index_entries để so thẳng."""
    rows = [row.split(b"\t", 1) for row in git(["ls-tree", "-r", "-z", rev], root).split(b"\0") if row]
    return {path.decode("utf-8", "surrogateescape"): (mode, sha, b"0")
            for (mode, _, sha), path in ((info.split(b" "), path) for info, path in rows)}


def as_git(root, spec):
    """`path` hay `path:chọn` với path viết như git ghi trong index (`a/b`, tính từ gốc repo): git nhận cả `a\\b`, `./a/b`,
    đường dẫn tuyệt đối, còn tra bảng index bằng ba dạng ấy thì trượt, index thật bị bỏ lại."""
    drive = 2 if re.match(r"[A-Za-z]:[/\\]", spec) else 0
    path, colon, chosen = spec[drive:].partition(":")
    return os.path.relpath(os.path.join(root, spec[:drive] + path), root).replace(os.sep, "/") + colon + chosen


def joined(paths):
    """Danh sách path đưa vào stdin của git `-z`."""
    return "".join(path + "\0" for path in paths).encode("utf-8", "surrogateescape")


def git_processes():
    """Tiến trình git đang chạy: [(pid, giờ khởi động epoch, dòng lệnh)]; None khi máy không liệt kê được."""
    if os.name == "nt":
        script = ("Get-CimInstance Win32_Process -Filter \"Name LIKE 'git%'\" | ForEach-Object { "
                  "'{0}|{1}|{2}' -f $_.ProcessId, ([DateTimeOffset]$_.CreationDate).ToUnixTimeMilliseconds(), $_.CommandLine }")
        command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]
    else:
        command = ["ps", "-Ao", "pid=,etime=,args="]
    try:
        result = subprocess.run(command, capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    found, now = [], time.time()
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        if os.name == "nt":
            m = re.match(r"(\d+)\|(\d+)\|(.*)", line)
            if m:
                found.append((int(m.group(1)), int(m.group(2)) / 1000, m.group(3)))
            continue
        m = re.match(r"\s*(\d+)\s+(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)\s+(.*)", line)
        if m and os.path.basename(m.group(6).split(" ")[0]).startswith("git"):
            days, hours, minutes, seconds = (int(g or 0) for g in m.group(2, 3, 4, 5))
            found.append((int(m.group(1)), now - (((days * 24 + hours) * 60 + minutes) * 60 + seconds), m.group(6)))
    return [p for p in found if "fsmonitor--daemon" not in p[2]]  # chạy thường trực, không giữ khoá index


def lock_path(root):
    return os.path.join(root, git(["rev-parse", "--git-path", "index.lock"], root).decode("utf-8").strip())


def wait_lock(lock, seconds=None):
    """Lệnh git nền (app, hook gọi `git status`) giữ khoá dưới một giây: chờ ngắn rồi mới coi là kẹt. True khi khoá đã nhả."""
    deadline = time.time() + (LOCK_WAIT if seconds is None else seconds)
    while os.path.exists(lock):
        if time.time() >= deadline:
            return False
        time.sleep(0.1)
    return True


def lock_report(lock, processes=None):
    """Khoá còn chủ hay mồ côi, và làm gì tiếp; "" khi khoá đã nhả."""
    def written():
        try:
            return os.stat(lock).st_mtime
        except OSError:
            return None
    # Giờ ghi, không dùng giờ tạo: NTFS trả lại giờ tạo cũ cho file cùng tên tạo lại trong 15 giây, khoá đang sống sẽ trông mồ côi.
    stamp = written()
    if stamp is None:
        return ""
    running = (processes or git_processes)()
    if written() != stamp:
        return f"khoá {lock} vừa đổi: có lệnh git đang chạy, chờ rồi chạy lại"
    if running is None:
        return f"khoá {lock}: không liệt kê được tiến trình git, không biết còn chủ không; đừng dời khi chưa chắc"
    # Chủ khoá phải khởi động trước lần ghi khoá; nới 2 giây vì `ps` chỉ có độ mịn một giây.
    owners = [p for p in running if p[1] <= stamp + 2]
    if owners:
        listed = "".join(f"\n  pid {pid} · {command[:120]}" for pid, _, command in owners)
        return f"khoá {lock} có thể còn chủ, chờ các tiến trình này xong rồi chạy lại:{listed}"
    try:
        os.rename(lock, lock)  # đổi sang chính tên nó: không đổi gì, chỉ hỏng khi có chương trình đang mở file
    except OSError:
        return f"khoá {lock} đang bị một chương trình không phải git mở (app Git, IDE): chờ nó xong, hoặc đóng nó"
    return (f"khoá mồ côi: không tiến trình git nào chạy từ trước lần ghi khoá. Dời đi (không xoá), báo developer, rồi chạy lại:"
            f'\n  mv "{lock}" "{lock}.orphan"')


def update_real_index(root, commit, steps):
    """Đưa index thật theo commit mới: `steps` là {path: mục của commit, None khi path rời cây}. Lúc này commit đã thành, nên
    hỏng thì phải nói vậy kèm lệnh làm nốt: báo lỗi trơn của git thì người gọi tưởng chưa commit và commit lại."""
    lock = lock_path(root)
    rows = b"".join(b"%s %s\t%s" % (*(entry[:2] if entry else (b"0", b"0" * len(commit))), joined([path])) for path, entry in steps.items())
    for _ in range(3):  # khoá có thể nhả rồi bị lệnh nền khác lấy ngay giữa lần chờ và lần gọi
        result = subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=root, input=rows, capture_output=True)
        if result.returncode == 0 or not wait_lock(lock):
            break
    if result.returncode != 0:
        left = "-- " + " ".join(f'"{path}"' for path in steps)
        if len(left) > COMMAND_MAX:
            fd, listed = tempfile.mkstemp(prefix="partial_commit_left_")
            with open(fd, "wb") as f:
                f.write(joined(steps))
            left = f'--pathspec-from-file="{listed}" --pathspec-file-nul'
        why = lock_report(lock) or result.stderr.decode("utf-8", "replace").strip()
        sys.exit(f"commit {commit[:10]} ĐÃ THÀNH, đừng commit lại; chỉ index còn cũ (git status hiện MM).\n{why}\n"
                 f"Hết khoá thì chạy: git reset -q {left}")


def cmd_commit(root, message, hunk_specs, wholes, patches, id_specs=(), block_specs=(), drop_specs=(), untracks=()):
    lock = lock_path(root)
    if not wait_lock(lock):  # bước cuối ghi index thật: biết trước là kẹt thì dừng khi chưa tạo gì
        report = lock_report(lock)
        if report:
            sys.exit(f"chưa commit gì.\n{report}")
    head = git(["rev-parse", "HEAD"], root).strip().decode()
    branch = git(["symbolic-ref", "-q", "--short", "HEAD"], root, check=False).strip().decode()
    before = tree_entries(root, head)
    hunk_specs, wholes, id_specs, block_specs, drop_specs, untracks = (
        [as_git(root, spec) for spec in specs] for specs in (hunk_specs, wholes, id_specs, block_specs, drop_specs, untracks))
    fd, tmp_index = tempfile.mkstemp(prefix="partial_commit_index_")
    os.close(fd)
    env = {**os.environ, "GIT_INDEX_FILE": tmp_index}
    touched = []
    try:
        git(["read-tree", head], root, env=env)
        for path, header, hunks, picks in chosen_hunks(root, hunk_specs):
            patch = header + b"".join(renumber([h for i, h in enumerate(hunks, 1) if i in picks]))
            git(["apply", "--cached", "--unidiff-zero", "-"], root, env=env, data=patch)
            touched.append(path)
        for patch_path in patches:
            patch = open(patch_path, "rb").read()
            patched = [line[6:].decode("utf-8") for line in patch.splitlines() if line.startswith(b"+++ b/")]
            # Hunk -U0 không có ngữ cảnh: áp chồng lên hunk khác của cùng file thì số dòng trôi, chèn sai chỗ im lặng.
            mixed = sorted(set(patched) & set(touched))
            if mixed:
                sys.exit(f"{mixed}: đã có trong --hunks hay patch trước; gom mọi hunk của file vào một patch")
            patch = b"".join(header + b"".join(renumber(hunks)) for header, hunks in split_patch(patch, patch_path))
            git(["apply", "--cached", "--unidiff-zero", "-"], root, env=env, data=patch)
            touched += patched
        for spec in id_specs:
            path, listed = spec.rsplit(":", 1)
            if path in touched:
                sys.exit(f"{path}: đã có trong --hunks, --patch hay --ids trước; gom mọi id của file vào một --ids")
            entry = before.get(path)
            if not entry:
                sys.exit(f"{path}: HEAD chưa có file này; file mới dùng --whole")
            with open(os.path.join(root, path), "rb") as f:
                work_text = f.read()
            ids = [part.strip() for part in listed.split(",") if part.strip()]
            merged = merge_ids(path, git(["cat-file", "blob", entry[1].decode()], root), work_text, ids)
            sha = git(["hash-object", "-w", "--stdin"], root, data=merged).strip().decode()
            git(["update-index", "--cacheinfo", f"{entry[0].decode()},{sha},{path}"], root, env=env)
            touched.append(path)
        by_file = {}
        for spec in block_specs:
            path, prefix = spec.split(":", 1)
            by_file.setdefault(path, []).append(prefix)
        for path, prefixes in by_file.items():
            if path in touched:
                sys.exit(f"{path}: đã có trong --hunks, --patch hay --ids trước; mỗi file một cách chọn")
            entry = before.get(path)
            if not entry:
                sys.exit(f"{path}: HEAD chưa có file này; file mới dùng --whole")
            with open(os.path.join(root, path), "rb") as f:
                work_text = f.read()
            merged = merge_blocks(path, git(["cat-file", "blob", entry[1].decode()], root), work_text, prefixes)
            sha = git(["hash-object", "-w", "--stdin"], root, data=merged).strip().decode()
            git(["update-index", "--cacheinfo", f"{entry[0].decode()},{sha},{path}"], root, env=env)
            touched.append(path)
        by_file = {}
        for spec in drop_specs:
            path, prefix = spec.split(":", 1)
            by_file.setdefault(path, []).append(prefix)
        for path, prefixes in by_file.items():
            if path in touched:
                sys.exit(f"{path}: đã có trong --hunks, --patch, --ids hay --block trước; mỗi file một cách chọn")
            entry = before.get(path)
            if not entry:
                sys.exit(f"{path}: HEAD chưa có file này; không có dòng để bỏ")
            full = os.path.join(root, path)
            work_text = open(full, "rb").read() if os.path.exists(full) else b""
            merged = drop_lines(path, git(["cat-file", "blob", entry[1].decode()], root), work_text, prefixes)
            sha = git(["hash-object", "-w", "--stdin"], root, data=merged).strip().decode()
            git(["update-index", "--cacheinfo", f"{entry[0].decode()},{sha},{path}"], root, env=env)
            touched.append(path)
        kept_on_disk, gone, partly = dict.fromkeys(wholes), dict.fromkeys(untracks), set(touched)
        for path in [*kept_on_disk, *gone]:
            if path in partly:
                sys.exit(f"{path}: vừa --whole hay --untrack vừa --hunks hay --patch; chọn một")
        for path in gone:
            if path in kept_on_disk:
                sys.exit(f"{path}: vừa --whole vừa --untrack; chọn một")
            if path not in before:
                sys.exit(f"{path}: --untrack mà HEAD không có file này; thư mục thì kê từng file")
        ignored = set(git(["check-ignore", "--no-index", "-z", "--stdin"], root, data=joined(gone), check=False).split(b"\0"))
        bare = [path for path in gone if path.encode("utf-8", "surrogateescape") not in ignored]
        if bare:
            sys.exit(f"{len(bare)} path --untrack chưa có luật .gitignore nào phủ, commit sau của người khác sẽ thêm lại: "
                     + " · ".join(bare[:5]))
        for path in list(kept_on_disk):
            full = os.path.join(root, path)
            if os.path.isdir(os.path.join(full, ".git")) or os.path.isfile(os.path.join(full, ".git")):
                sha = git(["rev-parse", "HEAD"], full).strip().decode()
                git(["update-index", "--add", "--cacheinfo", f"160000,{sha},{path}"], root, env=env)
                del kept_on_disk[path]
            elif not os.path.lexists(full) or (os.path.isdir(full) and not os.path.islink(full)
                                               and before.get(path, (b"160000",))[0] != b"160000"):
                gone[path] = kept_on_disk.pop(path)  # không còn, hay tên file nay là tên thư mục
        # Bỏ trước, thêm sau: tên cũ là file mà nay là thư mục (hay ngược lại) thì git từ chối thêm khi tên cũ còn đó.
        git(["update-index", "--force-remove", "-z", "--stdin"], root, env=env, data=joined(gone))
        git(["update-index", "--add", "-z", "--stdin"], root, env=env, data=joined(kept_on_disk))
        touched += [*wholes, *untracks]
        tree = git(["write-tree"], root, env=env).strip().decode()
        if tree == git(["rev-parse", f"{head}^{{tree}}"], root).strip().decode():
            sys.exit("không có thay đổi nào được chọn")
        msg = open(message[1:], "rb").read() if message.startswith("@") else message.encode("utf-8")
        commit = git(["commit-tree", tree, "-p", head, "-F", "-"], root, data=msg).strip().decode()
    finally:
        os.remove(tmp_index)

    git(["update-ref", "-m", "partial_commit", "HEAD", commit, head], root)
    staged, after = index_entries(root), tree_entries(root, commit)
    kept = [path for path in dict.fromkeys(touched) if staged.get(path) != before.get(path)]
    steps = {path: after.get(path) for path in touched if path not in kept}
    if steps:
        update_real_index(root, commit, steps)
    print(git(["log", "--stat", "--format=%h %s", "-1", commit], root).decode("utf-8", "replace").rstrip())
    if not branch:
        print("cảnh báo: HEAD đang detached — đưa nhánh lên commit này (git branch -f <nhánh> HEAD)")
    for path in kept:
        print(f"cảnh báo: {path} có phần đã stage riêng, index giữ nguyên — git status sẽ thấy chênh với HEAD mới")


def cmd_selftest():
    # ca khoá thay git bằng bản chen khoá vào giữa lượt commit, và danh sách tiến trình bằng danh sách rỗng: git thật của phiên khác
    # chạy cùng lúc sẽ làm ca đỏ chập chờn
    global LOCK_WAIT, COMMAND_MAX, git, git_processes
    results = []

    def check(condition, label):
        results.append(bool(condition))
        print(("ok   " if condition else "FAIL ") + label)

    def refused(call):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                call()
        except SystemExit as stop:
            return str(stop.code)
        return ""

    with tempfile.TemporaryDirectory() as root:
        def run(*args):
            return git(list(args), root)

        def show(path):
            return git(["show", f"HEAD:{path}"], root).decode("utf-8")

        def commit(**specs):
            with contextlib.redirect_stdout(io.StringIO()):
                cmd_commit(root, "t", specs.get("hunks", []), specs.get("wholes", []), specs.get("patches", []),
                           specs.get("ids", []), specs.get("blocks", []), specs.get("drops", []), specs.get("untracks", []))

        def write(path, text):
            with open(os.path.join(root, path), "w", encoding="utf-8", newline="") as f:
                f.write(text)

        def row(key, value, end="\n"):
            return f'{{"id": "{key}", "v": {value}}}{end}'

        run("init", "-q")
        run("config", "user.name", "t")
        run("config", "user.email", "t@t")
        run("config", "core.autocrlf", "false")
        write("pool.jsonl", row("a", 1) + row("b", 1) + row("c", 1))
        write("crlf.jsonl", row("a", 1, "\r\n"))
        run("add", "pool.jsonl", "crlf.jsonl")
        run("commit", "-q", "-m", "base")

        write("pool.jsonl", row("n0", 1) + row("a", 2) + row("x", 1) + row("b", 9) + row("c", 2) + row("m", 1)
              + row("m2", 1))
        commit(ids=["pool.jsonl:a,x,m,m2,n0,c"])
        check(show("pool.jsonl") == row("n0", 1) + row("a", 2) + row("x", 1) + row("b", 1) + row("c", 2) + row("m", 1)
              + row("m2", 1), "--ids: dòng đã kê lấy từ working tree, id mới chèn sau id neo của HEAD, dòng khác giữ HEAD")
        check(run("show", "--stat", "--format=", "HEAD").count(b"|") == 1, "--ids: commit chỉ chạm file đã kê")
        write("crlf.jsonl", row("a", 3, "\r\n") + row("z", 1, "\r\n"))
        commit(ids=["crlf.jsonl:z"])
        check(run("show", "HEAD:crlf.jsonl") == (row("a", 1, "\r\n") + row("z", 1, "\r\n")).encode(),
              "--ids: giữ kiểu xuống dòng CRLF của HEAD, dòng không kê giữ HEAD")
        check("có 0 dòng" in refused(lambda: commit(ids=["pool.jsonl:gone"])), "--ids: id không có ở working tree bị từ chối")
        write("pool.jsonl", row("a", 5) + row("a", 6))
        check("có 2 dòng" in refused(lambda: commit(ids=["pool.jsonl:a"])), "--ids: id trùng ở working tree bị từ chối")
        check("đã có trong" in refused(lambda: commit(ids=["crlf.jsonl:a", "crlf.jsonl:z"])),
              "--ids: một file ở hai --ids bị từ chối")
        check("HEAD chưa có" in refused(lambda: commit(ids=["new.jsonl:a"])), "--ids: file HEAD chưa có bị từ chối")

        def merged(head, work, ids):
            return merge_ids("p", head.encode(), work.encode(), ids).decode()
        note = '{"note": 1}\n'
        check(merged(row("a", 1) + note + row("b", 1), row("a", 1) + note + row("n", 1) + row("b", 1), ["n"])
              == row("a", 1) + row("n", 1) + note + row("b", 1), "--ids: dòng không id ở giữa không làm mất id neo")
        check(merged(row("a", 1) + row("b", 1) + row("a", 2), row("a", 1) + row("n", 1) + row("b", 1) + row("a", 2), ["n"])
              .count('"n"') == 1, "--ids: id neo lặp ở HEAD thì dòng mới chỉ chèn một lần")
        check(merged('{"id": 1, "v": 1}\n', '{"id": 1, "v": 2}\n', ["1"]) == '{"id": 1, "v": 2}\n',
              "--ids: id dạng số chọn được bằng chữ ở dòng lệnh")
        check(merged('{"id": ["x"]}\n' + row("a", 1), '{"id": ["x"]}\n' + row("a", 2), ["a"]) == '{"id": ["x"]}\n'
              + row("a", 2), "--ids: id dạng danh sách ở dòng khác không làm hỏng lệnh")

        def blocks(head, work, wanted):
            return merge_blocks("m.md", head.encode(), work.encode(), wanted).decode()
        top = "# t\n\nmở\n\n"
        head_md = top + "### A\na1\n\n### B\nb1\n"
        work_md = top + "### A\na2 của phiên khác\n\n### B\nb1\n\n### C mới\nc\n\n### D\nd của phiên khác\n"
        check(blocks(head_md, work_md, ["C"]) == head_md + "\n### C mới\nc\n",
              "--block: khối mới chèn sau khối neo của HEAD, khối khác giữ HEAD, khối mới của người khác không vào")
        check(blocks(head_md, top + "### A\na9\n\n### B\nb1\n", ["A"]) == top + "### A\na9\n\n### B\nb1\n",
              "--block: khối có ở HEAD thay bằng bản working tree")
        check(blocks(top + "### A\na1\n\n\n### B\nb1\n", top + "### A\na9\n### B\nb1\n", ["A"])
              == top + "### A\na9\n\n\n### B\nb1\n", "--block: khối thay giữ khoảng trống sau nó của HEAD")
        check(blocks(head_md, top + "### N\nn\n\n### A\na1\n\n### B\nb1\n", ["N"]) == top + "### N\nn\n\n" + head_md[len(top):],
              "--block: khối mới đứng trước mọi khối của HEAD thì chèn sau phần mở đầu")
        fenced = top + "### A\na1\n```\n# lệnh\n```\n\n### B\nb1\n"
        check(blocks(head_md, fenced, ["A"]) == fenced, "--block: dòng # trong khối code không cắt khối")
        check(blocks(head_md.replace("\n", "\r\n"), work_md, ["C"]) == (head_md + "\n### C mới\nc\n").replace("\n", "\r\n"),
              "--block: giữ kiểu xuống dòng CRLF của HEAD")
        check("2 khối" in refused(lambda: blocks(head_md, work_md + "\n### C mới\nc\n", ["C"])),
              "--block: tiêu đề trùng hai khối ở working tree bị từ chối")
        check("0 khối" in refused(lambda: blocks(head_md, work_md, ["Z"])), "--block: tiêu đề không có bị từ chối")
        write("mem.md", head_md)
        run("add", "mem.md")
        run("commit", "-q", "-m", "mem")
        write("mem.md", work_md)
        commit(blocks=["mem.md:C"])
        check(show("mem.md") == head_md + "\n### C mới\nc\n" and run("show", "--stat", "--format=", "HEAD").count(b"|") == 1,
              "--block: commit chỉ mang khối đã kê của file đã kê")
        check("đã có trong" in refused(lambda: commit(blocks=["mem.md:A"], hunks=["mem.md:1"])),
              "--block: file đã có trong --hunks bị từ chối")

        def dropped(head, work, prefixes):
            return drop_lines("b.md", head.encode(), work.encode(), prefixes).decode()
        rows = "# b\n\n| 1 | a |\n| 2 | b |\n| 3 | c |\n"
        others = "# b\n\n| 1 | a sửa của phiên khác |\n| 3 | c |\n| 4 | phiên khác thêm |\n"
        check(dropped(rows, others, ["| 2 |"]) == "# b\n\n| 1 | a |\n| 3 | c |\n",
              "--drop: bỏ đúng dòng đã kê từ HEAD, sửa và dòng mới của phiên khác không vào")
        check(dropped(rows, "# b\n\n| 3 | c |\n", ["| 1 |", "| 2 |"]) == "# b\n\n| 3 | c |\n",
              "--drop: nhiều đầu dòng trên một file")
        check(dropped(rows.replace("\n", "\r\n"), others, ["| 2 |"]) == "# b\r\n\r\n| 1 | a |\r\n| 3 | c |\r\n",
              "--drop: giữ kiểu xuống dòng CRLF của HEAD")
        check(dropped("a\nb", "a", ["b"]) == "a", "--drop: HEAD không có xuống dòng cuối thì giữ vậy")
        check("0 dòng" in refused(lambda: dropped(rows, others, ["| 9 |"])), "--drop: đầu dòng không có ở HEAD bị từ chối")
        check("2 dòng" in refused(lambda: dropped(rows + "| 2 | b2 |\n", others, ["| 2 |"])),
              "--drop: đầu dòng khớp hai dòng ở HEAD bị từ chối")
        check("còn ở working tree" in refused(lambda: dropped(rows, rows, ["| 2 |"])),
              "--drop: dòng vẫn còn ở working tree bị từ chối")
        check("cùng một dòng" in refused(lambda: dropped(rows, others, ["| 2", "| 2 | b"])),
              "--drop: hai đầu dòng trúng cùng một dòng bị từ chối")
        write("log.md", rows)
        run("add", "log.md")
        run("commit", "-q", "-m", "log")
        write("log.md", others)
        write("mem.md", work_md)
        check("đã có trong" in refused(lambda: commit(drops=["log.md:| 2 |"], hunks=["log.md:1"])),
              "--drop: file đã có trong --hunks bị từ chối")
        check("đã có trong" in refused(lambda: commit(drops=["mem.md:### B"], blocks=["mem.md:A"])),
              "--drop: file đã có trong --block bị từ chối")
        check("HEAD chưa có" in refused(lambda: commit(drops=["new.md:x"])), "--drop: file HEAD chưa có bị từ chối")
        commit(drops=["log.md:| 2 |"])
        check(show("log.md") == "# b\n\n| 1 | a |\n| 3 | c |\n" and run("show", "--stat", "--format=", "HEAD").count(b"|") == 1,
              "--drop: commit chỉ mang việc xoá dòng đã kê của file đã kê")

        write("text.txt", "1\n2\n3\n")
        run("add", "text.txt")
        run("commit", "-q", "-m", "text")
        write("text.txt", "1\nX\n3\nY\n")
        hunk = "@@ -2 +2 @@\n-2\n+X\n"
        write("bare.patch", hunk)
        check("thiếu dòng 'diff --git'" in refused(lambda: commit(patches=[os.path.join(root, "bare.patch")])),
              "--patch thiếu header diff --git: lỗi rõ, không IndexError")
        header = "diff --git a/text.txt b/text.txt\n--- a/text.txt\n+++ b/text.txt\n"
        write("one.patch", header + hunk)
        write("two.patch", header + "@@ -3,0 +4 @@\n+Y\n")
        check("đã có trong" in refused(lambda: commit(patches=[os.path.join(root, "one.patch"),
                                                              os.path.join(root, "two.patch")])),
              "hai --patch trên một file bị từ chối")
        commit(patches=[os.path.join(root, "one.patch")])
        check(show("text.txt") == "1\nX\n3\n", "--patch có header: áp đúng hunk đã chọn")

        def printed(call):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                call()
            return out.getvalue()

        store = os.path.join(root, "mine.json")
        base = [f"d{i}\n" for i in range(1, 13)]

        def shared(edits):
            """File dùng chung = base với dòng thứ n (từ 1) thay bằng edits[n]."""
            write("shared.txt", "".join(edits.get(i, line) for i, line in enumerate(base, 1)))

        write("shared.txt", "".join(base))
        run("add", "shared.txt")
        run("commit", "-q", "-m", "shared")
        mine = {5: "tôi 5\n", 9: "d9\ntôi thêm\n"}
        shared({**mine, 7: "phiên khác 7\n"})
        said = printed(lambda: cmd_save(root, store, ["shared.txt:1,3"]))
        check([line[:5] for line in said.splitlines()[1:]] == ["*   1", "    2", "*   3"], "save: dấu * đúng ở hunk đã lưu")
        shared({**mine, 7: "phiên khác 7\n", 2: "d2\nphiên khác thêm\n"})
        check(printed(lambda: cmd_locate(root, store)) == '--hunks "shared.txt:2,4"\n',
              "locate: phiên khác thêm hunk phía trên thì ra số mới của đúng hunk đã lưu")
        commit(hunks=["shared.txt:1,3"])
        check(printed(lambda: cmd_locate(root, store)) == '--hunks "shared.txt:1,2"\n',
              "locate: phiên khác commit hunk của họ thì hunk đã lưu vẫn tìm ra")
        head_now = show("shared.txt").splitlines(keepends=True)
        commit(hunks=[printed(lambda: cmd_locate(root, store)).split('"')[1]])
        check(show("shared.txt") == "".join(head_now).replace("d5\n", "tôi 5\n").replace("d9\n", "d9\ntôi thêm\n"),
              "locate: số in ra đưa vào commit --hunks thì commit đúng hunk đã lưu")
        check("nay có 0" in refused(lambda: cmd_locate(root, store)), "locate: hunk đã commit bị từ chối")

        write("shared.txt", "".join(base))
        run("add", "shared.txt")
        run("commit", "-q", "-m", "shared again")
        shared(mine)
        printed(lambda: cmd_save(root, store, ["shared.txt:1-2"]))
        shared({**mine, 5: "tôi 5 sửa thêm\n"})
        said = refused(lambda: cmd_locate(root, store))
        check("`-d5` lúc lưu có 1, nay có 0" in said, "locate: hunk đã sửa sau khi lưu bị từ chối")
        check(said.endswith('CHƯA ĐỦ để commit: --hunks "shared.txt:2"'), "locate: lời từ chối kèm số của hunk còn tìm thấy")
        shared({**mine, 6: "phiên khác 6\n"})
        check("nay có 0" in refused(lambda: cmd_locate(root, store)), "locate: hunk dính sửa liền cạnh của phiên khác bị từ chối")
        shared({**mine, 11: "d11\ntôi thêm\n"})
        said = refused(lambda: cmd_locate(root, store))
        check("lúc lưu có 1, nay có 2" in said and said.endswith('--hunks "shared.txt:1"'),
              "locate: phiên khác thêm hunk giống hệt thì từ chối, không chọn cả hai")
        shared({3: "d3\ntôi thêm\n", 9: "d9\ntôi thêm\n"})
        printed(lambda: cmd_save(root, store, ["shared.txt:1,2"]))
        check(printed(lambda: cmd_locate(root, store)) == '--hunks "shared.txt:1,2"\n', "locate: hai hunk giống nhau cùng của tôi thì ra cả hai")
        check("không có hunk [9]" in refused(lambda: cmd_save(root, store, ["shared.txt:9"]))
              and printed(lambda: cmd_locate(root, store)) == '--hunks "shared.txt:1,2"\n',
              "save: số hunk không có bị từ chối, file đã lưu giữ nguyên")
        check("lặp ở nhiều --hunks" in refused(lambda: cmd_save(root, store, ["shared.txt:1", "shared.txt:2"])),
              "save: một file ở hai --hunks bị từ chối")
        with open(os.path.join(root, "shared.txt"), "wb") as f:
            f.write("".join(base).encode().replace(b"d4\n", b"\xff\xfe l\xe1\r\n"))
        printed(lambda: cmd_save(root, store, ["shared.txt:1"]))
        check(printed(lambda: cmd_locate(root, store)) == '--hunks "shared.txt:1"\n', "save, locate: byte không phải UTF-8 và CR giữ nguyên")

    with tempfile.TemporaryDirectory() as root:
        def run2(*args):
            return git(list(args), root)

        def put(path, text):
            os.makedirs(os.path.dirname(os.path.join(root, path)) or root, exist_ok=True)
            with open(os.path.join(root, path), "w", encoding="utf-8", newline="") as f:
                f.write(text)

        run2("init", "-q")
        run2("config", "user.name", "t")
        run2("config", "user.email", "t@t")
        for name in ("keep.txt", "gone.txt", "old.txt", "other.txt", "skip/a.txt"):
            put(name, f"{name} base\n")
        run2("add", ".")
        run2("commit", "-q", "-m", "base")
        put("keep.txt", "keep.txt sửa\n")
        os.remove(os.path.join(root, "gone.txt"))
        run2("mv", "old.txt", "new.txt")  # rename đã stage: thứ dò rename gộp thành một dòng tên mới
        put("dir/n.txt", "mới chưa track\n")
        put("other.txt", "sửa dở của phiên khác\n")
        put("skip/a.txt", "sửa dở trong thư mục loại\n")
        listed = changed_paths(root, ["other.txt", "skip/"])
        check(listed == ["dir/n.txt", "gone.txt", "keep.txt", "new.txt", "old.txt"],
              f"changed: sửa, xoá, mới chưa track, cả hai tên của file dời; --exclude bỏ path và thư mục ({listed})")
        put("list.txt", "# của phiên này\n\n" + "\n".join(listed) + "\n")
        wholes = expand_wholes(["@" + os.path.join(root, "list.txt"), "extra.txt"])
        check(wholes == listed + ["extra.txt"], "--whole @file: đọc từng dòng, bỏ dòng trống và #, giữ --whole thường")
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_commit(root, "t", [], listed, [])
        tree = sorted(run2("ls-tree", "-r", "--name-only", "HEAD").decode("utf-8").split())
        check(tree == ["dir/n.txt", "keep.txt", "new.txt", "other.txt", "skip/a.txt"],
              f"commit --whole theo changed: tên cũ của file dời và file xoá rời cây, file mới vào ({tree})")
        check(run2("show", "HEAD:other.txt").decode("utf-8") == "other.txt base\n",
              "commit --whole theo changed: file đã loại giữ bản HEAD")

        def take(wholes=(), untracks=(), hunks=()):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                cmd_commit(root, "t", list(hunks), list(wholes), [], untracks=list(untracks))
            return out.getvalue()

        def names():
            return run2("ls-tree", "-r", "--name-only", "HEAD").decode("utf-8").split()

        def status(*paths):
            return run2("status", "--short", "--", *paths).decode("utf-8")
        images = ["img/a.png", "img/b.png", "img/c.png"]
        for name in (*images, "swap", "forms/x.txt", "forms/y.txt", "forms/z.txt"):
            put(name, "1\n")
        take([*images, "swap", "forms/x.txt", "forms/y.txt", "forms/z.txt"])
        said = refused(lambda: take(untracks=images[:2]))
        check("2 path --untrack chưa có luật .gitignore" in said and "img/a.png" in names(), f"--untrack: chưa có luật ignore thì từ chối ({said[:80]})")
        put(".gitignore", "img/\n")
        check("HEAD không có" in refused(lambda: take(untracks=["img"])) and "HEAD không có" in refused(lambda: take(untracks=["img/none.png"])),
              "--untrack: thư mục, file HEAD không có bị từ chối")
        check("chọn một" in refused(lambda: take(wholes=images[:1], untracks=images[:1])), "--untrack: path cũng ở --whole bị từ chối")
        check("chọn một" in refused(lambda: take(untracks=["other.txt"], hunks=["other.txt:1"])), "--untrack: path cũng ở --hunks bị từ chối")
        take([".gitignore"], images[:2])
        check([n for n in names() if n.startswith("img/")] == ["img/c.png"] and all(os.path.isfile(os.path.join(root, n)) for n in images)
              and status("img", ".gitignore") == "", "--untrack: file đã kê rời git, còn trên đĩa, git status sạch, file khác cùng thư mục ở lại")

        os.remove(os.path.join(root, "swap"))
        put("swap/in.txt", "2\n")
        take(["swap/in.txt", "swap"])
        check("swap/in.txt" in names() and "swap" not in names() and status("swap") == "", "--whole: tên cũ là file, nay là thư mục")
        for name in ("forms/x.txt", "forms/y.txt", "forms/z.txt"):
            put(name, "2\n")
        take(["./forms/x.txt", os.path.join("forms", "y.txt"), os.path.join(root, "forms", "z.txt")])
        check(run2("show", "HEAD:forms/z.txt") == b"2\n" and status("forms") == "", f"--whole: ./a, a\\b, đường tuyệt đối đều đưa index theo ({status('forms')})")

        put("keep.txt", "bản phiên khác đã stage\n")
        run2("add", "keep.txt")
        put("keep.txt", "bản trên đĩa\n")
        said = take(["keep.txt"])
        check(run2("show", "HEAD:keep.txt").decode("utf-8") == "bản trên đĩa\n" and run2("show", ":keep.txt").decode("utf-8") == "bản phiên khác đã stage\n"
              and "keep.txt có phần đã stage riêng" in said, "path đã stage riêng: commit lấy bản trên đĩa, index giữ nguyên, có cảnh báo")

        run2("update-index", "--add", "--cacheinfo", "160000," + run2("rev-parse", "HEAD").decode().strip() + ",sub")
        os.makedirs(os.path.join(root, "sub"))
        run2("commit", "-q", "-m", "submodule")
        put("forms/x.txt", "3\n")
        take(["sub", "forms/x.txt"])
        check("sub" in names(), "--whole: submodule chưa checkout (thư mục trống) không bị bỏ khỏi cây")

        real_run, calls = subprocess.run, []

        def counted(count):
            many = [f"many/{count}-{i}.txt" for i in range(count)]
            for name in many:
                put(name, "x\n")
            calls.clear()
            subprocess.run = lambda *a, **k: calls.append(a) or real_run(*a, **k)
            try:
                take(many)
            finally:
                subprocess.run = real_run
            return len(calls)
        few, more = counted(2), counted(30)
        check(few == more, f"--whole: số lệnh git không tăng theo số path ({few}, {more})")
    with tempfile.TemporaryDirectory() as root:
        def run3(*args):
            return git(list(args), root).decode("utf-8").strip()

        def save(text):
            with open(os.path.join(root, "a b.txt"), "w", encoding="utf-8", newline="") as f:
                f.write(text)

        def commit_all():
            with contextlib.redirect_stdout(io.StringIO()):
                cmd_commit(root, "t", [], ["a b.txt"], [])

        run3("init", "-q")
        run3("config", "user.name", "t")
        run3("config", "user.email", "t@t")
        run3("config", "core.autocrlf", "false")
        save("1\n")
        run3("add", ".")
        run3("commit", "-q", "-m", "base")
        lock = lock_path(root)

        def hold():
            open(lock, "wb").close()
        now = time.time()
        old, young = (7, now - 60, "git gc"), (8, now + 60, "git status")
        check(lock_report(lock, lambda: [old]) == "", "khoá: không có khoá thì không báo gì")
        hold()
        check("mồ côi" in lock_report(lock, lambda: [young]), "khoá: mọi git sinh sau khoá thì mồ côi")
        said = lock_report(lock, lambda: [old, young])
        check("pid 7" in said and "pid 8" not in said and "mồ côi" not in said, "khoá: git có từ trước khoá là chủ khả dĩ")
        check("không biết còn chủ" in lock_report(lock, lambda: None), "khoá: không liệt kê được tiến trình thì không kết luận")

        def rewritten():
            os.utime(lock, (now + 5, now + 5))
            return []
        check("vừa đổi" in lock_report(lock, rewritten), "khoá: bị ghi lại giữa lúc soát thì còn chủ")
        if os.name == "nt":
            with open(lock, "rb"):
                check("không phải git" in lock_report(lock, lambda: []), "khoá: chương trình khác đang mở thì còn chủ")
        alive = subprocess.Popen(["git", "cat-file", "--batch"], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        started = [p[1] for p in git_processes() or [] if p[0] == alive.pid]
        alive.communicate()
        check(started and abs(started[0] - time.time()) < 30, f"khoá: git đang chạy có trong danh sách, đúng giờ ({started})")

        full_wait, full_max, real_git, real_list = LOCK_WAIT, COMMAND_MAX, git, git_processes
        LOCK_WAIT, git_processes = 0.3, lambda: []
        try:
            save("2\n")
            before = run3("rev-parse", "HEAD")
            said = refused(commit_all)
            check("chưa commit gì" in said and "mồ côi" in said and run3("rev-parse", "HEAD") == before,
                  f"khoá có sẵn: từ chối trước khi tạo commit ({said[:60]})")
            os.remove(lock)

            def lock_after_commit(args, *rest, **named):
                out = real_git(args, *rest, **named)
                if args[0] == "update-ref":
                    hold()
                return out
            git = lock_after_commit
            said = refused(commit_all)
            git = real_git
            after = run3("rev-parse", "HEAD")
            check(after != before and after[:10] in said and "ĐÃ THÀNH" in said, f"khoá ở bước cuối: nói commit đã thành ({said[:60]})")
            os.remove(lock)
            check(run3("status", "--short") != "" and 'git reset -q -- "a b.txt"' in said, "khoá ở bước cuối: index còn cũ, có lệnh làm nốt")
            run3("reset", "-q", "--", "a b.txt")
            check(run3("status", "--short") == "", "khoá ở bước cuối: chạy lệnh làm nốt thì sạch")
            save("2 dài\n")
            git, COMMAND_MAX = lock_after_commit, 5
            said = refused(commit_all)
            git, COMMAND_MAX = real_git, full_max
            os.remove(lock)
            command = re.search(r'git (reset -q) (--pathspec-from-file)="(.+)" (--pathspec-file-nul)', said)
            check(command, f"khoá ở bước cuối, danh sách quá dài cho một dòng lệnh: đưa qua file ({said[-90:]})")
            if command:
                run3(*command[1].split(), f"{command[2]}={command[3]}", command[4])
                os.remove(command[3])
            check(run3("status", "--short") == "", "khoá ở bước cuối, danh sách qua file: chạy lệnh làm nốt thì sạch")

            LOCK_WAIT = 10
            save("3\n")

            def brief_lock(args, *rest, **named):
                out = lock_after_commit(args, *rest, **named)
                if args[0] == "update-ref":
                    threading.Timer(0.5, os.remove, [lock]).start()
                return out
            git = brief_lock
            said = refused(commit_all)
            git = real_git
            check(said == "" and run3("status", "--short") == "", f"khoá thoáng qua: chờ rồi làm nốt ({said[:60]})")
        finally:
            LOCK_WAIT, COMMAND_MAX, git, git_processes = full_wait, full_max, real_git, real_list
    print(f"selftest: {'OK' if all(results) else str(results.count(False)) + ' lỗi'} ({len(results)} phép kiểm)")
    return 0 if all(results) else 1


def main(argv):
    if len(argv) < 2 or argv[1] not in ("list", "save", "locate", "commit", "changed", "lock", "selftest"):
        sys.exit(__doc__)
    if argv[1] == "selftest":
        sys.exit(cmd_selftest())
    root = git(["rev-parse", "--show-toplevel"], os.getcwd()).strip().decode()
    if argv[1] == "list":
        cmd_list(root, argv[2:])
        return
    if argv[1] == "save":
        rest = argv[3:]
        if len(rest) < 2 or len(rest) % 2 or any(flag != "--hunks" for flag in rest[::2]):
            sys.exit(__doc__)
        cmd_save(root, argv[2], rest[1::2])
        return
    if argv[1] == "locate":
        if len(argv) != 3:
            sys.exit(__doc__)
        cmd_locate(root, argv[2])
        return
    if argv[1] == "lock":
        report = lock_report(lock_path(root))
        print(report or "không có khoá")
        sys.exit(1 if report else 0)
    if argv[1] == "changed":
        rest = argv[2:]
        if len(rest) % 2 or any(flag != "--exclude" for flag in rest[::2]):
            sys.exit(__doc__)
        print("\n".join(changed_paths(root, rest[1::2])))
        return
    message, hunk_specs, wholes, patches, id_specs, block_specs, drop_specs, untracks = None, [], [], [], [], [], [], []
    args = iter(argv[2:])
    for arg in args:
        if arg == "-m":
            message = next(args)
        elif arg == "--hunks":
            hunk_specs.append(next(args))
        elif arg == "--whole":
            wholes.append(next(args))
        elif arg == "--patch":
            patches.append(next(args))
        elif arg == "--ids":
            id_specs.append(next(args))
        elif arg == "--block":
            block_specs.append(next(args))
        elif arg == "--drop":
            drop_specs.append(next(args))
        elif arg == "--untrack":
            untracks.append(next(args))
        else:
            sys.exit(f"tham số lạ: {arg}")
    wholes, untracks = expand_wholes(wholes), expand_wholes(untracks)
    if not message or not (hunk_specs or wholes or patches or id_specs or block_specs or drop_specs or untracks):
        sys.exit(__doc__)
    cmd_commit(root, message, hunk_specs, wholes, patches, id_specs, block_specs, drop_specs, untracks)


if __name__ == "__main__":
    main(sys.argv)
