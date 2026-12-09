"""Commit đúng các hunk đã chọn, không đụng index và working tree của người khác.

  python partial_commit.py list <path>...
      In các hunk (diff -U0 của working tree so với HEAD), đánh số từ 1 theo từng file.
  python partial_commit.py commit -m <message|@file> [--hunks <path>:<n,n-m>]... [--whole <path>]... [--patch <file>]...
                                   [--ids <path>:<id,id,...>]...
      Dựng tree từ HEAD + các hunk/file đã chọn trong một index tạm, tạo commit, dời nhánh hiện tại lên commit đó.
      Index thật: path nào chưa ai stage (index == HEAD cũ) thì theo commit mới; path đã stage riêng thì giữ và cảnh báo.
      --patch: hunk sửa tay khi hai người sửa hai dòng liền nhau — chép hunk từ `git diff -U0 HEAD -- <path>`, chỉ giữ
      dòng của mình, sửa số dòng phía cũ và số đếm trong header; số phía mới tool tự đánh lại.
      --ids: file JSONL dùng chung (mỗi dòng một object có "id"): lấy file của HEAD, thay dòng có id đã kê bằng dòng ở
      working tree, chèn id mới sau id gần nhất phía trên mà HEAD có; dòng khác giữ như HEAD.
  python partial_commit.py changed [--exclude <path>]...
      In mọi path khác HEAD, mỗi dòng một path: sửa, xoá, mới chưa track, con trỏ submodule đã đổi commit. File dời ra
      hai path (tên cũ xoá, tên mới thêm). --exclude bỏ đúng path đó hoặc cả thư mục đó. Ghi ra file, soát, rồi
      đưa vào `commit --whole @<file>`.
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


def parse_picks(spec):
    picks = set()
    for part in spec.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            picks.update(range(int(lo), int(hi) + 1))
        else:
            picks.add(int(part))
    return picks


def cmd_list(root, paths):
    for path in paths:
        _, hunks = split_hunks(root, path)
        print(f"== {path}: {len(hunks)} hunk")
        for i, hunk in enumerate(hunks, 1):
            lines = hunk.splitlines()
            changed = [l.decode("utf-8", "replace")[:110] for l in lines[1:] if l[:1] in (b"+", b"-")][:2]
            print(f"  {i:>3} {lines[0].decode('utf-8', 'replace').split('@@')[1].strip():<18} {' | '.join(changed)}")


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


def index_entry(root, env, path):
    out = git(["ls-files", "-s", "--", path], root, env=env).split(b"\n")[0]
    return out.split(b"\t")[0].split(b" ")[:2] if out else None


def tree_entry(root, rev, path):
    out = git(["ls-tree", rev, "--", path], root).split(b"\n")[0]
    if not out:
        return None
    mode, _, sha = out.split(b"\t")[0].split(b" ")
    return [mode, sha]


def cmd_commit(root, message, hunk_specs, wholes, patches, id_specs=()):
    head = git(["rev-parse", "HEAD"], root).strip().decode()
    branch = git(["symbolic-ref", "-q", "--short", "HEAD"], root, check=False).strip().decode()
    fd, tmp_index = tempfile.mkstemp(prefix="partial_commit_index_")
    os.close(fd)
    env = {**os.environ, "GIT_INDEX_FILE": tmp_index}
    touched = []
    try:
        git(["read-tree", head], root, env=env)
        hunk_paths = [spec.rsplit(":", 1)[0] for spec in hunk_specs]
        repeated = sorted({p for p in hunk_paths if hunk_paths.count(p) > 1})
        if repeated:  # cùng lý do với --patch bên dưới: hunk -U0 áp chồng thì số dòng trôi
            sys.exit(f"{repeated}: lặp ở nhiều --hunks; gom số hunk của một file vào một --hunks")
        for spec in hunk_specs:
            path, numbers = spec.rsplit(":", 1)
            header, hunks = split_hunks(root, path)
            picks = parse_picks(numbers)
            missing = sorted(n for n in picks if not 1 <= n <= len(hunks))
            if missing:
                sys.exit(f"{path}: không có hunk {missing} (có {len(hunks)})")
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
            entry = tree_entry(root, head, path)
            if not entry:
                sys.exit(f"{path}: HEAD chưa có file này; file mới dùng --whole")
            with open(os.path.join(root, path), "rb") as f:
                work_text = f.read()
            ids = [part.strip() for part in listed.split(",") if part.strip()]
            merged = merge_ids(path, git(["cat-file", "blob", entry[1].decode()], root), work_text, ids)
            sha = git(["hash-object", "-w", "--stdin"], root, data=merged).strip().decode()
            git(["update-index", "--cacheinfo", f"{entry[0].decode()},{sha},{path}"], root, env=env)
            touched.append(path)
        for path in wholes:
            if path in touched:
                sys.exit(f"{path}: vừa --whole vừa --hunks hay --patch; chọn một")
            full = os.path.join(root, path)
            if os.path.isdir(os.path.join(full, ".git")) or os.path.isfile(os.path.join(full, ".git")):
                sha = git(["rev-parse", "HEAD"], full).strip().decode()
                git(["update-index", "--add", "--cacheinfo", f"160000,{sha},{path}"], root, env=env)
            elif os.path.exists(full):
                git(["update-index", "--add", "--", path], root, env=env)
            else:
                git(["update-index", "--force-remove", "--", path], root, env=env)
            touched.append(path)
        tree = git(["write-tree"], root, env=env).strip().decode()
        if tree == git(["rev-parse", f"{head}^{{tree}}"], root).strip().decode():
            sys.exit("không có thay đổi nào được chọn")
        msg = open(message[1:], "rb").read() if message.startswith("@") else message.encode("utf-8")
        commit = git(["commit-tree", tree, "-p", head, "-F", "-"], root, data=msg).strip().decode()
    finally:
        os.remove(tmp_index)

    git(["update-ref", "-m", "partial_commit", "HEAD", commit, head], root)
    kept = []
    for path in dict.fromkeys(touched):
        if index_entry(root, None, path) != tree_entry(root, head, path):
            kept.append(path)
            continue
        new = tree_entry(root, commit, path)
        if new:
            # --add: file mới chưa track không có trong index thật, thiếu cờ thì git từ chối sau khi commit đã tạo.
            git(["update-index", "--add", "--cacheinfo", f"{new[0].decode()},{new[1].decode()},{path}"], root)
        else:
            git(["update-index", "--force-remove", "--", path], root)
    print(git(["log", "--stat", "--format=%h %s", "-1", commit], root).decode("utf-8", "replace").rstrip())
    if not branch:
        print("cảnh báo: HEAD đang detached — đưa nhánh lên commit này (git branch -f <nhánh> HEAD)")
    for path in kept:
        print(f"cảnh báo: {path} có phần đã stage riêng, index giữ nguyên — git status sẽ thấy chênh với HEAD mới")


def cmd_selftest():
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
                           specs.get("ids", []))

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
    print(f"selftest: {'OK' if all(results) else str(results.count(False)) + ' lỗi'} ({len(results)} phép kiểm)")
    return 0 if all(results) else 1


def main(argv):
    if len(argv) < 2 or argv[1] not in ("list", "commit", "changed", "selftest"):
        sys.exit(__doc__)
    if argv[1] == "selftest":
        sys.exit(cmd_selftest())
    root = git(["rev-parse", "--show-toplevel"], os.getcwd()).strip().decode()
    if argv[1] == "list":
        cmd_list(root, argv[2:])
        return
    if argv[1] == "changed":
        rest = argv[2:]
        if len(rest) % 2 or any(flag != "--exclude" for flag in rest[::2]):
            sys.exit(__doc__)
        print("\n".join(changed_paths(root, rest[1::2])))
        return
    message, hunk_specs, wholes, patches, id_specs = None, [], [], [], []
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
        else:
            sys.exit(f"tham số lạ: {arg}")
    wholes = expand_wholes(wholes)
    if not message or not (hunk_specs or wholes or patches or id_specs):
        sys.exit(__doc__)
    cmd_commit(root, message, hunk_specs, wholes, patches, id_specs)


if __name__ == "__main__":
    main(sys.argv)
