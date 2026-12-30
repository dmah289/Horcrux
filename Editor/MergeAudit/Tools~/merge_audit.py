"""Kiểm một lần merge nhánh Unity: trước merge tìm chỗ git sẽ ghép sai, sau merge chứng minh không mất dòng, không gãy asset.
Xem docs/Editor/MergeAudit.md.

  merge_audit.py plan   <ours> <theirs> [--repo .] [--min-renames 20] [--top 30]
  merge_audit.py take   <file> [ours | theirs | ours+theirs | theirs+ours | none | keep | @<file chữ>]...
  merge_audit.py check  [<merge>] [--repo .] [--ext .cs,.md,...] [--samples 3] [--near 3] [--all] [--groups <dir>] [--top 60]
  merge_audit.py lines  [<merge>] [--repo .] [--ext .cs,.md,...] [--top 60] [--samples 3] [--near 3]
  merge_audit.py assets [<merge>] [--repo .] [--all] [--groups <dir>] [--top 60]
  merge_audit.py refs   [<a>..<b> | <commit>] [--repo .] [--top 60]
  merge_audit.py replay <merge>... | --range <a>..<b> [--repo .] [--find-renames <n>]
  merge_audit.py move   <source> <target> [--range <a>..<b>] [--keep-source] [--dry-run] [--repo .]
  merge_audit.py squash [--repo .] [-m <repo>=<file>]... [--dry-run]
  merge_audit.py regroup [--plan <file>] [--base <rev>] [--trailer <dòng>] [--allow-lost] [--dry-run] [--repo .]

<merge> mặc định HEAD, phải là commit hai cha (`--repo` đặt trước hay sau lệnh con đều được). Mã thoát: 0 sạch · 1 có phát hiện · 2 dùng sai hoặc git lỗi.
"""
import argparse
import collections
import itertools
import json
import os
import posixpath
import re
import subprocess
import sys

TEXT_EXTS = ".cs,.md,.prefab,.unity,.asset,.asmdef,.asmref,.json,.mat,.controller,.anim,.shader,.uss,.uxml,.txt"
YAML_GLOBS = ["*.prefab", "*.unity", "*.asset", "*.mat", "*.controller", "*.overrideController", "*.anim",
              "*.playable", "*.spriteatlas", "*.spriteatlasv2", "*.mask", "*.physicsMaterial2D", "*.preset",
              "*.lighting", "*.signal", "*.terrainlayer"]
GROUPS_DIR = "Assets/AddressableAssetsData/AssetGroups"
# Thư mục Unity coi là một asset: file bên trong không có .meta riêng.
BUNDLE_DIR_SUFFIXES = (".androidlib", ".framework", ".xcframework", ".bundle", ".plugin")
TRIVIAL = re.compile(r"^[{}()\[\];,]*$")
GUID_LINE = re.compile(r"^guid: ([0-9a-f]{32})", re.M)
AA_ENTRY = re.compile(r"m_GUID: ([0-9a-f]{32})\s*\n\s*m_Address: (.*)")
DOC_SPLIT = re.compile(r"^--- !u!", re.M)
SCRIPT_REF = re.compile(r"^\s*m_Script: \{fileID: -?\d+, guid: ([0-9a-f]{32})", re.M)
YAML_KEY = re.compile(r"^[ \t]*(?:- )?([A-Za-z_]\w*):", re.M)
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+")
CONFLICT = re.compile(r"^<{7} [^\n]*\n(?P<ours>.*?)(?:^\|{7}[^\n]*\n.*?)?^={7}\r?\n(?P<theirs>.*?)^>{7} [^\n]*(?:\n|\Z)", re.S | re.M)
# Asset YAML không soát chỗ sửa sát nhau: hai bên sửa hai field cạnh nhau của một component là chuyện thường, phần dữ
# liệu đã có `assets` soát.
NEAR_SKIP = (".prefab", ".unity", ".asset", ".mat", ".controller", ".anim")
YAML_EXTS = tuple(g[1:] for g in YAML_GLOBS)
UNITY_CONFLICT_EXTS = (".meta", ".cs", ".asmdef", ".asmref", ".shader", ".cginc", ".hlsl", ".compute", ".uss", ".uxml") + YAML_EXTS
COMPILE_EXTS = (".cs", ".asmdef", ".asmref", ".rsp")


def _ignored_by_unity(path):
    parts = path.split("/")
    return any(p.startswith(".") or p.endswith("~") for p in parts)


def is_unity_import_hazard(path):
    """Dấu conflict trong file này khi Editor đang mở có thể sinh GUID mới, hỏng YAML hoặc gãy biên dịch assembly."""
    if _ignored_by_unity(path):
        return False
    return path.endswith(UNITY_CONFLICT_EXTS) or path.startswith(("ProjectSettings/", "Packages/"))


def is_compile_touched(path):
    if _ignored_by_unity(path):
        return False
    return path.endswith(COMPILE_EXTS) or path in ("Packages/manifest.json", "Packages/packages-lock.json") or path.startswith("ProjectSettings/")


def is_asset_audit_touched(path):
    if _ignored_by_unity(path):
        return False
    return path.endswith((".meta", ".cs") + YAML_EXTS) or path.startswith("Assets/AddressableAssetsData/")


class Usage(Exception):
    """Lỗi dùng sai hoặc git lỗi: in ra stderr, thoát 2."""


# ---------------------------------------------------------------- git

def git_rc(repo, *args):
    try:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True, check=False)
    except FileNotFoundError:
        raise Usage("không tìm thấy git trên PATH")
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def git(repo, *args, ok=(0,)):
    rc, out, err = git_rc(repo, *args)
    if rc not in ok:
        raise Usage(f"git {' '.join(args)}: " + " ".join(err.strip().splitlines()[:3]))
    return out


def resolve(repo, rev):
    return git(repo, "rev-parse", "--verify", f"{rev}^{{commit}}").strip()


def short(repo, rev):
    return git(repo, "log", "-1", "--format=%h %s", rev).strip()


def parents_of(repo, rev):
    ids = git(repo, "rev-list", "--parents", "-n1", rev).split()
    return ids[1:]


def merge_parents(repo, rev):
    merge = resolve(repo, rev)
    ps = parents_of(repo, merge)
    if len(ps) != 2:
        raise Usage(f"{rev} có {len(ps)} cha; cần merge commit hai cha")
    return merge, ps[0], ps[1], git(repo, "merge-base", ps[0], ps[1]).strip()


class Blobs:
    """Đọc nhiều blob qua một tiến trình `git cat-file --batch`."""

    def __init__(self, repo):
        self._p = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE)

    def raw(self, rev, path):
        self._p.stdin.write(f"{rev}:{path}\n".encode("utf-8"))
        self._p.stdin.flush()
        # Đường dẫn có dấu cách: "<rev>:<path> missing" cũng tách ra ba mảnh, nên nhận dạng theo đuôi.
        header = self._p.stdout.readline().rstrip(b"\n")
        if header.endswith((b" missing", b" ambiguous")):
            return None
        parts = header.split()
        if len(parts) != 3:
            raise Usage(f"git cat-file trả về dòng lạ: {header[:200]!r}")
        data = self._p.stdout.read(int(parts[2]))
        self._p.stdout.read(1)
        return data if parts[1] == b"blob" else None

    def text(self, rev, path):
        data = self.raw(rev, path)
        if data is None or b"\0" in data[:8000]:
            return None
        return data.decode("utf-8", "replace")

    def guid(self, rev, meta_path):
        text = self.text(rev, meta_path)
        m = GUID_LINE.search(text) if text else None
        return m.group(1) if m else None

    def close(self):
        self._p.stdin.close()
        self._p.wait()


def tree_entries(repo, rev):
    """(file, dir) của rev; submodule tính là thư mục."""
    files, dirs = set(), set()
    for line in git(repo, "ls-tree", "-r", "-t", rev).splitlines():
        meta, _, path = line.partition("\t")
        kind = meta.split()[1]
        (files if kind == "blob" else dirs).add(path)
    return files, dirs


def gitlinks(repo, rev):
    """Đường dẫn submodule → commit rev trỏ tới."""
    res = {}
    for line in git(repo, "ls-tree", "-r", rev).splitlines():
        meta, _, path = line.partition("\t")
        mode, kind, sha = meta.split()
        if kind == "commit":
            res[path] = sha
    return res


def submodule_rollbacks(repo, merge, parents):
    """Submodule mà merge trỏ về tổ tiên của commit một cha đang trỏ. Git nhận im lặng: cha kia đổi con trỏ so với base,
    cha này không đổi, nên merge lấy bản của cha kia dù đó là bản cũ hơn — máy người đẩy chưa cập nhật submodule."""
    rows = []
    links = {k: gitlinks(repo, r) for k, r in parents.items()}
    for path, sha in gitlinks(repo, merge).items():
        sub = os.path.join(repo, path)
        for k, links_k in links.items():
            ahead = links_k.get(path)
            if not ahead or ahead == sha:
                continue
            rc, _, _ = git_rc(sub, "merge-base", "--is-ancestor", sha, ahead)
            if rc == 0:
                lost = git(sub, "rev-list", "--count", f"{sha}..{ahead}").strip()
                rows.append(f"{path}: merge trỏ {sha[:8]}, lùi {lost} commit so với {k} ({ahead[:8]})")
            elif rc != 1:
                print(f"[merge_audit]: submodule {path} thiếu commit {sha[:8]} hoặc {ahead[:8]}; không xét được lùi", file=sys.stderr)
    return rows


def guid_paths(repo, rev):
    """GUID → các đường dẫn asset (bỏ đuôi .meta) ở rev, kể cả submodule ở đúng commit rev trỏ tới."""
    out = git(repo, "grep", "-I", "-e", "^guid: ", rev, "--", "*.meta", ok=(0, 1))
    res, prefix = collections.defaultdict(list), rev + ":"
    for line in out.splitlines():
        if line.startswith(prefix):
            path, _, g = line[len(prefix):].rpartition(":guid: ")
            res[g.strip()].append(path[:-5])
    # Asset dự án trỏ script của submodule (framework) suốt; bỏ submodule thì mọi tham chiếu đó thành "gãy" giả.
    for path, sha in gitlinks(repo, rev).items():
        sub = os.path.join(repo, path)
        if git_rc(sub, "cat-file", "-e", f"{sha}^{{commit}}")[0] != 0:
            print(f"[merge_audit]: submodule {path} không có commit {sha[:8]}; tham chiếu sang nó bị báo gãy", file=sys.stderr)
            continue
        for g, paths in guid_paths(sub, sha).items():
            res[g].extend(f"{path}/{p}" for p in paths)
    return res


def name_status(repo, a, b, *opts):
    rows = []
    for line in git(repo, "diff", "--name-status", *opts, a, b).splitlines():
        cols = line.split("\t")
        rows.append((cols[0], cols[1:]))
    return rows


def norm_lines(text):
    return [l.strip() for l in (text or "").splitlines()]


def json_leaves(node, key=""):
    if isinstance(node, dict):
        return [l for k, v in node.items() for l in json_leaves(v, k)]
    if isinstance(node, list):
        return [l for v in node for l in json_leaves(v, key)]
    return [f"{json.dumps(key, ensure_ascii=False)}: {json.dumps(node, ensure_ascii=False)}"]


def comparable(path, *texts):
    """Các bản của một file thành dòng để so. JSON so theo từng giá trị kèm khoá: một bên chỉ xuống dòng khác đi thì không
    phải mất gì. Có bản nào không đọc được bằng JSON thì mọi bản so theo dòng, vì hai cách đọc không so được với nhau."""
    if path.endswith((".json", ".asmdef", ".asmref")):
        try:
            return [json_leaves(json.loads(t.lstrip("\ufeff"))) if t else [] for t in texts]
        except ValueError:
            pass
    return [norm_lines(t) for t in texts]


def print_capped(rows, top, indent="  "):
    for r in rows[:top]:
        print(indent + r)
    if len(rows) > top:
        print(f"{indent}… còn {len(rows) - top} mục (--top)")


# ---------------------------------------------------------------- plan

def restructure_commits(repo, base, side, min_renames):
    """Commit (không phải merge) trên base..side có ít nhất min_renames rename nguyên vẹn, cũ trước mới sau."""
    out = git(repo, "log", "--reverse", "--no-merges", "--format=%x00%H %s", "-M100%", "--name-status",
              "--diff-filter=R", f"{base}..{side}")
    found = []
    for chunk in out.split("\0")[1:]:
        lines = chunk.strip().splitlines()
        renames = sum(1 for l in lines[1:] if l.startswith("R"))
        if renames >= min_renames:
            found.append((lines[0], renames))
    return found


def moved_dirs(repo, base, side, side_dirs):
    """Thư mục cũ → thư mục mới theo đa số rename nguyên vẹn, chỉ thư mục đã biến mất ở side."""
    votes = collections.defaultdict(collections.Counter)
    for st, paths in name_status(repo, base, side, "-M100%"):
        if st.startswith("R"):
            od, nd = posixpath.dirname(paths[0]), posixpath.dirname(paths[1])
            if od != nd:
                votes[od][nd] += 1
    return {od: c.most_common(1)[0][0] for od, c in votes.items() if od not in side_dirs}


def cmd_plan(a):
    ours, theirs = resolve(a.repo, a.ours), resolve(a.repo, a.theirs)
    base = git(a.repo, "merge-base", ours, theirs).strip()
    blobs = Blobs(a.repo)
    findings = 0
    print(f"base   {short(a.repo, base)}\nours   {short(a.repo, ours)}\ntheirs {short(a.repo, theirs)}")
    sides = {"ours": ours, "theirs": theirs}
    for label, side in sides.items():
        other_label = "theirs" if label == "ours" else "ours"
        other = sides[other_label]
        print(f"\n=== {label}: commit dời thư mục (≥ {a.min_renames} rename nguyên vẹn)")
        commits = restructure_commits(a.repo, base, side, a.min_renames)
        for head, n in commits:
            print(f"  {head[:9]} {n:5} rename  {head[41:]}")
        if commits:
            stages = []
            for head, _ in commits:
                stages += [head[:9] + "^", head[:9]]
            print(f"  bậc merge {label} vào {other_label}: " + " → ".join(stages + [label]))
        else:
            print("  không có")

        other_modified = {p[0] for st, p in name_status(a.repo, base, other, "--no-renames") if st == "M"}
        pairs = [(st, p) for st, p in name_status(a.repo, base, side, "-M") if st.startswith("R")]
        asset_pair = {old: new for st, (old, new) in pairs if not old.endswith(".meta")}
        risky = []
        for st, (old, new) in pairs:
            score = int(st[1:] or 100)
            is_meta = old.endswith(".meta")
            g_old = blobs.guid(base, old if is_meta else old + ".meta")
            g_new = blobs.guid(side, new if is_meta else new + ".meta")
            if g_old and g_new and g_old != g_new:
                if old in other_modified:
                    risky.append((0, f"[GHÉP SAI GUID] {old} -> {new}"))
            elif is_meta and g_old and old[:-5] in other_modified and asset_pair.get(old[:-5]) != new[:-5]:
                where = asset_pair.get(old[:-5], "git coi là xoá + thêm mới (dưới ngưỡng giống)")
                risky.append((0, f"[ASSET KHÔNG THEO META] {old[:-5]} -> {new[:-5]}; git ghép: {where}"))
            elif not g_old and score < 100 and old in other_modified:
                # File ngoài Unity (không .meta): không có GUID để xác nhận cặp ghép theo độ giống.
                risky.append((1, f"[giống {score}%, không GUID] {old} -> {new}"))
        risky.sort()
        print(f"\n=== {label}: rename git ghép (ngưỡng mặc định) sai hoặc chưa xác nhận được, mà {other_label} có "
              f"sửa file cũ — merge thường đổ thay đổi của {other_label} vào sai file")
        print_capped([r for _, r in risky], a.top)
        if not risky:
            print("  không có")
        findings += sum(1 for k, _ in risky if k == 0)

        side_files, side_dirs = tree_entries(a.repo, side)
        moves = moved_dirs(a.repo, base, side, side_dirs)
        stray = []
        for st, paths in name_status(a.repo, base, other, "--no-renames"):
            if st != "A":
                continue
            d = posixpath.dirname(paths[0])
            while d and d not in moves:
                d = posixpath.dirname(d)
            if d:
                stray.append(f"{paths[0]} -> {moves[d]}{paths[0][len(d):]}")
        print(f"\n=== {other_label}: file mới nằm trong thư mục {label} đã dời — merge với rename nguyên vẹn để "
              f"chúng ở thư mục cũ, cần git mv")
        print_capped(stray, a.top)
        if not stray:
            print("  không có")
        findings += len(stray)
    blobs.close()

    print("\n=== conflict dự kiến (git merge-tree, không ghi gì vào repo)")
    strict_conflicts = []
    for label, opts in (("rename mặc định", []), ("find-renames=100%", ["-Xfind-renames=100%"])):
        rc, out, err = git_rc(a.repo, "merge-tree", "--write-tree", "--name-only", *opts, ours, theirs)
        if rc not in (0, 1):
            raise Usage("git merge-tree: " + err.strip())
        conflicted = out.split("\n\n", 1)[0].splitlines()[1:]
        print(f"  {label}: {len(conflicted)} file conflict")
        if opts:
            strict_conflicts = conflicted
            print_capped(conflicted, a.top, "    ")
    hazards = [p for p in strict_conflicts if is_unity_import_hazard(p)]
    changed_all = {p[-1] for side in (ours, theirs) for _, p in name_status(a.repo, base, side, "--no-renames") if p}
    need_compile = any(is_compile_touched(p) for p in changed_all)
    if not findings and not hazards:
        print("  gợi ý quy trình: 0 commit dời, 0 conflict chạm file Unity import/compile → cây sạch thì merge 1 bậc tại chỗ được, không bắt buộc dựng worktree")
    else:
        print(f"  gợi ý quy trình: {len(hazards)} conflict chạm file Unity import/compile (Editor đang mở thì merge trong worktree riêng)")
    print(f"  compile-check cuối merge: {'CẦN (có đổi C#/asmdef/package/ProjectSettings)' if need_compile else 'KHÔNG CẦN (không chạm C#/asmdef/package)'}")
    return 1 if findings else 0


# ---------------------------------------------------------------- lines

def hunks(repo, a, b, path):
    """Các đoạn `b` đổi so với `a` trên một file: (đầu, cuối, dòng thêm), đầu–cuối theo số dòng của `a`, cuối không tính;
    đoạn chỉ chèn thì đầu = cuối = dòng ngay sau chỗ chèn."""
    out = []
    for line in git(repo, "diff", "-U0", "--no-renames", "--no-ext-diff", "--no-color", a, b, "--", path).splitlines():
        m = HUNK.match(line)
        if m:
            n = int(m.group(2)) if m.group(2) is not None else 1
            first = int(m.group(1)) if n else int(m.group(1)) + 1
            out.append((first, first + n, []))
        elif out and line.startswith("+"):
            out[-1][2].append(line[1:])
    return out


def near_pairs(h1, h2, limit):
    """Cặp đoạn của hai cha cách nhau từ 1 tới `limit` dòng base không ai sửa. Cách 0 là chồng hay liền nhau: git đã báo
    conflict (hoặc hai bên sửa giống hệt), người merge đã đọc."""
    out = []
    for one in h1:
        for two in h2:
            gap = max(two[0] - one[1], one[0] - two[1])
            if 1 <= gap <= limit:
                out.append((gap, one, two))
    return out


def span(h):
    first, end, _ = h
    return f"sau {first - 1}" if end == first else str(first) if end - first == 1 else f"{first}–{end - 1}"


def near_rows(a, blobs, merge, p1, p2, base, exts, merge_files):
    """File hai cha cùng sửa, git ghép không conflict, mà hai chỗ sửa sát nhau và merge còn nguyên dòng cả hai bên thêm:
    chưa ai đọc xem câu bên này còn đúng với bản bên kia không. Chỗ người merge đã viết lại thì nằm ở phần dòng mất."""
    def modified(side):
        return {paths[0] for st, paths in name_status(a.repo, base, side, "--no-renames") if st == "M"}
    rows = []
    for path in sorted(modified(p1) & modified(p2)):
        if not path.endswith(exts) or path.endswith(NEAR_SKIP) or path not in merge_files:
            continue
        text = blobs.text(merge, path)
        if text is None:
            continue
        kept = collections.Counter(norm_lines(text))
        pairs = [p for p in near_pairs(hunks(a.repo, base, p1, path), hunks(a.repo, base, p2, path), a.near)
                 if all(kept[l.strip()] for h in p[1:] for l in h[2] if l.strip())]
        if not pairs:
            continue
        body = []
        for gap, one, two in pairs[:a.samples]:
            body.append(f"      dòng base {span(one)} (cha 1) · {span(two)} (cha 2) · cách {gap}")
            for label, h in (("cha 1", one), ("cha 2", two)):
                first = next((l.strip() for l in h[2] if l.strip()), "(chỉ xoá)")
                body.append(f"        {label} | {first[:150]}")
        rows.append((len(pairs), f"{len(pairs):4} chỗ   {path}\n" + "\n".join(body)))
    rows.sort(key=lambda r: -r[0])
    return [r for _, r in rows]


def cmd_lines(a):
    merge, p1, p2, base = merge_parents(a.repo, a.merge)
    exts = tuple(e.strip() for e in a.ext.split(",") if e.strip())
    merge_files, _ = tree_entries(a.repo, merge)
    gm = {g: ps[0] for g, ps in guid_paths(a.repo, merge).items()}
    gb = {g: ps[0] for g, ps in guid_paths(a.repo, base).items()}
    blobs = Blobs(a.repo)
    findings = 0
    print(f"merge {short(a.repo, merge)}\nbase  {short(a.repo, base)}")
    for label, side in (("cha 1", p1), ("cha 2", p2)):
        rows = []
        for st, paths in name_status(a.repo, base, side, "--no-renames"):
            path = paths[0]
            if st not in ("A", "M") or not path.endswith(exts):
                continue
            g = blobs.guid(side, path + ".meta")
            target = gm.get(g) if g in gm else (path if path in merge_files else None)
            if target is None:
                rows.append((10 ** 9, f"KHÔNG CÒN trong merge   {path}"))
                continue
            side_lines, kept, base_lines = comparable(path, blobs.text(side, path), blobs.text(merge, target),
                                                      blobs.text(base, gb.get(g, path) if g else path))
            kept, base_lines = collections.Counter(kept), collections.Counter(base_lines)
            lost = [l for l in dict.fromkeys(side_lines)
                    if l and not TRIVIAL.match(l) and kept[l] == 0 and base_lines[l] == 0]
            if lost:
                moved = "" if target == path else f" -> {target}"
                body = "\n".join(f"      | {l[:150]}" for l in lost[:a.samples])
                rows.append((len(lost), f"{len(lost):4} dòng mất   {path}{moved}\n{body}"))
        rows.sort(key=lambda r: -r[0])
        print(f"\n=== {label} {short(a.repo, side)}: {len(rows)} file có dòng {label} thêm mà merge không còn")
        print_capped([r for _, r in rows], a.top)
        findings += len(rows)
    if a.near > 0:
        rows = near_rows(a, blobs, merge, p1, p2, base, exts, merge_files)
        print(f"\n=== ghép sạch mà sát nhau: {len(rows)} file hai cha cùng sửa cách nhau ≤ {a.near} dòng, git không báo conflict")
        print_capped(rows, a.top)
        findings += len(rows)
    blobs.close()
    return 1 if findings else 0


# ---------------------------------------------------------------- take

def cmd_take(a):
    """Giải từng khối conflict theo thứ tự, phần ngoài khối giữ nguyên từng byte. Không lựa chọn nào thì liệt kê khối."""
    try:
        with open(a.file, encoding="utf-8", newline="") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise Usage(f"{a.file}: {e}")
    blocks = list(CONFLICT.finditer(text))
    if len(re.findall(r"^<{7} ", text, re.M)) != len(blocks):
        raise Usage(f"{a.file}: có dấu <<<<<<< không thành khối đủ; sửa tay trước")
    if not a.choices:
        for n, m in enumerate(blocks, 1):
            print(f"khối {n} · dòng {text.count(chr(10), 0, m.start()) + 1}")
            for side in ("ours", "theirs"):
                body = m.group(side).splitlines()
                print(f"  {side:6} {len(body):3} dòng" + (f" | {body[0].strip()[:110]}" if body else ""))
        print(f"{a.file}: {len(blocks)} khối")
        return 1 if blocks else 0
    if len(a.choices) != len(blocks):
        raise Usage(f"{a.file}: {len(blocks)} khối, {len(a.choices)} lựa chọn")
    nl, out, pos, left = "\r\n" if "\r\n" in text else "\n", [], 0, 0
    for m, choice in zip(blocks, a.choices):
        ours, theirs = m.group("ours"), m.group("theirs")
        fixed = {"ours": ours, "theirs": theirs, "ours+theirs": ours + theirs, "theirs+ours": theirs + ours,
                 "none": "", "keep": m.group(0)}
        if choice.startswith("@"):
            try:
                with open(choice[1:], encoding="utf-8-sig") as f:
                    new = "".join(line + nl for line in f.read().splitlines())
            except OSError as e:
                raise Usage(str(e))
        elif choice in fixed:
            new = fixed[choice]
        else:
            raise Usage(f"lựa chọn lạ: {choice}")
        left += choice == "keep"
        out += [text[pos:m.start()], new]
        pos = m.end()
    with open(a.file, "w", encoding="utf-8", newline="") as f:
        f.write("".join(out) + text[pos:])
    print(f"{a.file}: giải {len(blocks) - left} khối, còn {left}")
    return 1 if left else 0


# ---------------------------------------------------------------- assets

def package_guids(repo):
    """GUID của package trong Library/PackageCache: tham chiếu sang package không phải tham chiếu gãy."""
    found = set()
    cache = os.path.join(repo, "Library", "PackageCache")
    for root, _, files in os.walk(cache):
        for f in files:
            if f.endswith(".meta"):
                try:
                    with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                        m = GUID_LINE.search(fh.read(400))
                except OSError:
                    continue
                if m:
                    found.add(m.group(1))
    return found


def meta_issues(files, dirs):
    """Asset dưới Assets/ thiếu .meta và .meta không có asset."""
    issues = set()

    def unity_sees(path):
        parts = path.split("/")
        for part in parts[:-1]:
            if part.endswith("~") or part.startswith(".") or part.endswith(BUNDLE_DIR_SUFFIXES):
                return False
        return not parts[-1].startswith(".") and not parts[-1].endswith("~")

    for f in files:
        if not f.startswith("Assets/") or not unity_sees(f):
            continue
        if f.endswith(".meta"):
            if f[:-5] not in files and f[:-5] not in dirs:
                issues.add(f"meta mồ côi      {f}")
        elif f + ".meta" not in files:
            issues.add(f"thiếu meta       {f}")
    for d in dirs:
        if d.startswith("Assets/") and unity_sees(d + "/x") and d + ".meta" not in files:
            issues.add(f"thư mục thiếu meta {d}")
    return issues


def dangling_refs(repo, rev, guids, extra):
    out = git(repo, "grep", "-I", "-o", "-E", "guid: [0-9a-f]{32}", rev, "--", *YAML_GLOBS, ok=(0, 1))
    res, prefix = set(), rev + ":"
    for line in out.splitlines():
        path, _, g = line[len(prefix):].rpartition(":guid: ")
        if g not in guids and g not in extra and not g.startswith("0000000000000000"):
            res.add((path, g))
    return res


def aa_entries(repo, rev, blobs, groups_dir):
    out = git(repo, "ls-tree", "-r", "--name-only", rev, "--", groups_dir)
    res = {}
    for path in out.splitlines():
        if path.endswith(".asset"):
            for g, addr in AA_ENTRY.findall(blobs.text(rev, path) or ""):
                res[g] = f"{posixpath.basename(path)[:-6]}: {addr.strip()}"
    return res


def script_keys(text):
    """Script GUID → các khoá YAML trong document MonoBehaviour trỏ script đó (mọi mức thụt, kể cả phần tử list)."""
    res = collections.defaultdict(set)
    for doc in DOC_SPLIT.split(text or ""):
        m = SCRIPT_REF.search(doc)
        if m:
            res[m.group(1)].update(YAML_KEY.findall(doc))
    return res


def keys_by_script(repo, rev, blobs, scripts):
    """Khoá YAML của mỗi script trên mọi file ở rev. Script không file nào dùng thì không có trong kết quả."""
    res, scripts = collections.defaultdict(set), sorted(scripts)
    for i in range(0, len(scripts), 200):
        pats = [x for s in scripts[i:i + 200] for x in ("-e", f"guid: {s}")]
        out = git(repo, "grep", "-l", "-F", *pats, rev, "--", *YAML_GLOBS, ok=(0, 1))
        for line in out.splitlines():
            for s, keys in script_keys(blobs.text(rev, line[len(rev) + 1:])).items():
                if s in scripts:
                    res[s] |= keys
    return res


def dropped_fields(repo, revs, guids):
    """Field mà một cha đã bỏ khỏi mọi file của script (base còn có) nhưng merge vẫn ghi. Unity bỏ qua khoá lạ không báo,
    field thay nó nhận giá trị mặc định: file của nhánh viết trên dữ liệu cũ merge sạch mà mất giá trị."""
    blobs, rows = Blobs(repo), []
    for k in ("cha 1", "cha 2"):
        # File merge có khoá cha k đã bỏ thì phải khác bản cha k: chỉ đọc file đổi giữa cha k và merge.
        found = collections.defaultdict(lambda: collections.defaultdict(list))
        for line in git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=AM", revs[k], revs["merge"],
                        "--", *YAML_GLOBS).splitlines():
            for s, keys in script_keys(blobs.text(revs["merge"], line)).items():
                for key in keys:
                    found[s][key].append(line)
        if not found:
            continue
        kept = keys_by_script(repo, revs[k], blobs, found.keys())
        had = keys_by_script(repo, revs["base"], blobs, found.keys())
        for s, by_key in found.items():
            if s not in kept:
                continue  # cha k không còn file nào dùng script: không biết field bị bỏ hay script bị bỏ
            name = next((posixpath.splitext(posixpath.basename(guids[r][s][0]))[0]
                         for r in ("merge", k, "base") if s in guids[r]), s[:8])
            for key, paths in by_key.items():
                if key not in kept[s] and key in had[s]:
                    more = f" … +{len(paths) - 3}" if len(paths) > 3 else ""
                    rows.append(f"{name}.{key} — {k} bỏ; merge còn ghi ở {len(paths)} file: "
                                + ", ".join(sorted(paths)[:3]) + more)
    blobs.close()
    return rows


def cmd_assets(a):
    merge, p1, p2, base = merge_parents(a.repo, a.merge)
    revs = {"merge": merge, "cha 1": p1, "cha 2": p2, "base": base}
    print(f"merge {short(a.repo, merge)}\ncha 1 {short(a.repo, p1)}\ncha 2 {short(a.repo, p2)}")
    if not getattr(a, "all", False):
        touched = {p[-1] for r in (p1, p2, merge) for _, p in name_status(a.repo, base, r, "--no-renames") if p}
        sub_roll = submodule_rollbacks(a.repo, merge, {"cha 1": p1, "cha 2": p2})
        if not sub_roll and not any(is_asset_audit_touched(p) for p in touched):
            print("\n=== assets: không chạm .meta, YAML, C# hay con trỏ submodule → 0 lỗi mới do merge")
            return 0
    G = {k: guid_paths(a.repo, r) for k, r in revs.items()}
    T = {k: tree_entries(a.repo, r) for k, r in revs.items()}
    extra = package_guids(a.repo)
    findings = 0

    def owner(in1, in2):
        """Nhãn cha mang sẵn lỗi: lỗi chỉ ở cha 2 là mới với nhánh đích dù không mới do merge."""
        return "[cả hai]" if in1 and in2 else "[cha 1]" if in1 else "[cha 2]"

    def section(title, new, old):
        nonlocal findings
        print(f"\n=== {title}: {len(new)} mới do merge · {len(old)} có sẵn ở một cha")
        print_capped(sorted(new), a.top)
        if a.all and old:
            print("  -- có sẵn:")
            print_capped(sorted(old), a.top)
        findings += len(new)

    dup = {k: {g for g, ps in G[k].items() if len(ps) > 1} for k in ("merge", "cha 1", "cha 2")}
    rows_new = [f"{g} {G['merge'][g]}" for g in dup["merge"] - dup["cha 1"] - dup["cha 2"]]
    rows_old = [f"{owner(g in dup['cha 1'], g in dup['cha 2'])} {g} {G['merge'][g]}"
                for g in dup["merge"] & (dup["cha 1"] | dup["cha 2"])]
    section("GUID trùng", rows_new, rows_old)

    mi = {k: meta_issues(*T[k]) for k in ("merge", "cha 1", "cha 2")}
    section(".meta mồ côi, asset thiếu .meta", mi["merge"] - mi["cha 1"] - mi["cha 2"],
            {f"{owner(x in mi['cha 1'], x in mi['cha 2'])} {x}" for x in mi["merge"] & (mi["cha 1"] | mi["cha 2"])})

    dang = {k: dangling_refs(a.repo, revs[k], G[k], extra) for k in ("merge", "cha 1", "cha 2")}
    parent_pairs = dang["cha 1"] | dang["cha 2"]
    parent_guids = {g for _, g in parent_pairs}
    new, old = [], []
    for path, g in dang["merge"]:
        was = next((f" (từng là {G[k][g][0]} ở {k})" for k in ("cha 1", "cha 2", "base") if g in G[k]), "")
        row = f"{path} -> {g}{was}"
        if (path, g) in parent_pairs or g in parent_guids:
            in1 = (path, g) in dang["cha 1"] or g in {x for _, x in dang["cha 1"]}
            in2 = (path, g) in dang["cha 2"] or g in {x for _, x in dang["cha 2"]}
            old.append(f"{owner(in1, in2)} {row}")
        else:
            new.append(row)
    section("tham chiếu GUID gãy trong YAML", new, old)

    _, merge_dirs = T["merge"]
    _, base_dirs = T["base"]
    rows = []
    for k in ("cha 1", "cha 2"):
        gone = (base_dirs - T[k][1]) & merge_dirs
        for d in sorted(gone):
            if posixpath.dirname(d) not in gone:
                n = sum(1 for f in T["merge"][0] if f.startswith(d + "/"))
                rows.append(f"{d} ({n} file) — {k} đã dời hoặc xoá")
    section("thư mục một cha đã bỏ mà sống lại trong merge", rows, [])

    section("con trỏ submodule lùi", submodule_rollbacks(a.repo, merge, {"cha 1": p1, "cha 2": p2}), [])

    section("field một cha đã bỏ khỏi mọi file của script mà merge còn ghi", dropped_fields(a.repo, revs, G), [])

    blobs = Blobs(a.repo)
    E = {k: aa_entries(a.repo, r, blobs, a.groups) for k, r in revs.items()}
    blobs.close()
    dang_new = [f"{E['merge'][g]} -> {g}" for g in E["merge"] if g not in G["merge"]
                and not (g in E["cha 1"] and g not in G["cha 1"]) and not (g in E["cha 2"] and g not in G["cha 2"])]
    lost, removed = [], []
    for g in (E["cha 1"].keys() | E["cha 2"].keys()) - E["merge"].keys():
        if g not in G["merge"]:
            continue
        entry = E["cha 1"].get(g) or E["cha 2"].get(g)
        if g in E["base"] and (g not in E["cha 1"] or g not in E["cha 2"]):
            who = "cha 1" if g not in E["cha 1"] else "cha 2"
            removed.append(f"{entry} — {who} gỡ")
        else:
            lost.append(f"{entry} -> {G['merge'][g][0]}")
    section("entry Addressables trỏ GUID không còn", dang_new, [])
    section("entry Addressables một cha thêm mà merge không còn (asset vẫn còn)", lost, [])
    if removed:
        print("  -- gỡ chủ ý theo merge ba chiều (một cha gỡ, cha kia giữ như base), soát lại ý định:")
        print_capped(sorted(removed), a.top, "     ")
    return 1 if findings else 0


# ---------------------------------------------------------------- refs

def untracked_guids(repo):
    """GUID → file của mọi .meta chưa track trong working tree (bỏ file .gitignore loại)."""
    out = git(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", "*.meta")
    res = {}
    for path in filter(None, out.split("\0")):
        try:
            with open(os.path.join(repo, path), encoding="utf-8", errors="replace") as fh:
                m = GUID_LINE.search(fh.read(400))
        except OSError:
            continue
        if m:
            res[m.group(1)] = path[:-5]
    return res


def cmd_refs(a):
    base_rev, sep, head_rev = a.range.partition("..")
    if not sep:
        base_rev, head_rev = f"{a.range}^", a.range
    base, head = resolve(a.repo, base_rev or "HEAD"), resolve(a.repo, head_rev or "HEAD")
    print(f"từ  {short(a.repo, base)}\ntới {short(a.repo, head)}")
    extra = package_guids(a.repo)
    dang_head = dangling_refs(a.repo, head, guid_paths(a.repo, head), extra)
    # Gãy sẵn ở base thì không do khoảng này, kể cả khi file khác trong khoảng trỏ thêm vào GUID đó.
    old = {g for _, g in dangling_refs(a.repo, base, guid_paths(a.repo, base), extra)}
    loose = untracked_guids(a.repo)
    rows = sorted(f"{path} -> {g} · " + (f"chưa track: {loose[g]}" if g in loose else "không có .meta chưa track mang GUID này")
                  for path, g in dang_head if g not in old)
    print(f"\n=== tham chiếu GUID gãy khoảng này thêm: {len(rows)} · {len({g for _, g in dang_head} & old)} GUID gãy sẵn ở base")
    print_capped(rows, a.top)
    return 1 if rows else 0


# ---------------------------------------------------------------- replay

def cmd_replay(a):
    revs = list(a.merges)
    if a.range:
        revs += git(a.repo, "rev-list", "--merges", "--reverse", a.range).split()
    if not revs:
        raise Usage("cần ít nhất một merge commit hoặc --range")
    opts = [f"-Xfind-renames={a.find_renames}%"] if a.find_renames else []
    findings = 0
    for rev in revs:
        merge = resolve(a.repo, rev)
        ps = parents_of(a.repo, merge)
        print(f"\n=== {short(a.repo, merge)}")
        if len(ps) != 2:
            print(f"  bỏ qua: {len(ps)} cha")
            continue
        rc, out, err = git_rc(a.repo, "merge-tree", "--write-tree", "--name-only", *opts, ps[0], ps[1])
        if rc not in (0, 1):
            raise Usage("git merge-tree: " + err.strip())
        head, _, _ = out.partition("\n\n")
        lines = head.splitlines()
        tree, conflicted = lines[0], set(lines[1:])
        diff = git(a.repo, "diff", "--numstat", "--no-renames", tree, merge).splitlines()
        hand = [d for d in diff if d.split("\t")[-1] not in conflicted]
        resolved = [d for d in diff if d.split("\t")[-1] in conflicted]
        print(f"  merge tự động: {len(conflicted)} file conflict · merge thật khác ở {len(diff)} file")
        if resolved:
            print("  giải conflict (thêm, bớt, file):")
            print_capped(resolved, a.top, "    ")
        if hand:
            print("  SỬA NGOÀI CONFLICT (thêm, bớt, file):")
            print_capped(hand, a.top, "    ")
        findings += len(hand)
    return 1 if findings else 0


# ---------------------------------------------------------------- move

def git_io(repo, *args, data=None, env=None, ok=(0,)):
    """Như git() nhưng có stdin và biến môi trường; trả (mã, stdout)."""
    try:
        p = subprocess.run(["git", "-C", repo, *args], input=None if data is None else data.encode("utf-8"),
                           capture_output=True, check=False, env={**os.environ, **(env or {})})
    except FileNotFoundError:
        raise Usage("không tìm thấy git trên PATH")
    if p.returncode not in ok:
        err = p.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Usage(f"git {' '.join(args)}: " + " ".join(err[:3]))
    return p.returncode, p.stdout.decode("utf-8", "replace")


def worktree_of(repo, branch):
    """Thư mục đang checkout branch; None khi không worktree nào checkout nó."""
    path = None
    for line in git(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line == f"branch refs/heads/{branch}":
            return path
    return None


def dirty_paths(wt):
    """File đã sửa hay đã stage ở worktree (không tính file chưa track); rename tính cả hai đầu."""
    items = git(wt, "status", "--porcelain=v1", "-z", "--untracked-files=no").split("\0")
    paths, i = set(), 0
    while i < len(items):
        if len(items[i]) > 3:
            paths.add(items[i][3:])
            if items[i][0] in "RC":
                i += 1
                paths.add(items[i])
        i += 1
    return paths


def entry(repo, rev, path):
    """(mode, sha) của path ở rev; None khi không có."""
    out = git(repo, "ls-tree", rev, "--", path).strip()
    if not out:
        return None
    meta = out.partition("\t")[0].split()
    return meta[0], meta[2]


def link_order(repo, path, a, b):
    """So hai commit của submodule path: 'a' khi a là con cháu (hoặc bằng) b, 'b' khi ngược lại, None khi rẽ nhánh."""
    sub = os.path.join(repo, path)
    for x, y, res in ((b, a, "a"), (a, b, "b")):
        rc, _, _ = git_rc(sub, "merge-base", "--is-ancestor", x, y)
        if rc == 0:
            return res
        if rc != 1:
            raise Usage(f"submodule {path} thiếu commit {x[:8]} hoặc {y[:8]}; cập nhật submodule rồi chạy lại")
    return None


def change_lines(repo, a, b, path):
    """Dòng bỏ và dòng thêm của path giữa a và b, không tính ngữ cảnh: so được hai bản vá áp lên hai cây khác nhau."""
    removed, added = [], []
    for line in git(repo, "diff-tree", "-p", "--no-renames", "--no-color", a, b, "--", path).splitlines():
        if line.startswith(("---", "+++")):
            continue
        if line.startswith("-"):
            removed.append(line[1:])
        elif line.startswith("+"):
            added.append(line[1:])
    return sorted(removed), sorted(added)


def pick(repo, onto, c):
    """Cherry-pick c lên onto không cần worktree. Trả (commit mới hoặc None nếu rỗng, ghi chú, conflict còn lại)."""
    parent = parents_of(repo, c)[0]
    rc, out = git_io(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages", "-z",
                     f"--merge-base={parent}", onto, c, ok=(0, 1))
    parts = [p for p in out.split("\0") if p]
    # Con trỏ submodule một bên là con cháu bên kia thì git tự lấy bản con cháu; còn conflict là rẽ nhánh hay thiếu commit.
    tree, conflicted = parts[0], sorted(set(parts[1:]))
    if conflicted:
        links = set(gitlinks(repo, onto)) | set(gitlinks(repo, c))
        return None, [], [p + (" (submodule rẽ nhánh hoặc thiếu commit cục bộ)" if p in links else "") for p in conflicted]
    notes = []
    if tree == git(repo, "rev-parse", f"{onto}^{{tree}}").strip():
        return None, ["rỗng trên đích (thay đổi đã có sẵn), bỏ qua"], []
    raw = git(repo, "cat-file", "commit", c)
    head, _, message = raw.partition("\n\n")
    author = next(l for l in head.splitlines() if l.startswith("author "))[len("author "):]
    name, _, rest = author.partition(" <")
    email, _, date = rest.partition("> ")
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": date}
    new = git_io(repo, "commit-tree", tree, "-p", onto, data=message, env=env)[1].strip()
    # Bằng chứng: mỗi file c đổi, bản chép ra cùng nội dung với c, hoặc cùng dòng bỏ, dòng thêm khi đích có sửa khác
    # trong file đó; con trỏ submodule ra bản của c, hoặc bản đích đã mới hơn.
    for path in git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames", parent, c).splitlines():
        want, got = entry(repo, c, path), entry(repo, new, path)
        if want == got:
            continue
        if want and got and want[0] == got[0] == "160000" and link_order(repo, path, got[1], want[1]) == "a":
            notes.append(f"{path}: đích đã ở {got[1][:8]}, mới hơn {want[1][:8]} của commit; giữ bản đích")
        elif change_lines(repo, parent, c, path) != change_lines(repo, onto, new, path):
            raise Usage(f"bản chép {new[:8]} của {c[:8]} lệch ở {path}; không đổi nhánh nào")
    for path, (mode, sha) in ((p, entry(repo, c, p)) for p in gitlinks(repo, c)):
        mine = entry(repo, onto, path)
        if mine and mine[1] != sha and mine != entry(repo, parent, path) and entry(repo, new, path)[1] == sha:
            notes.append(f"{path}: đích đổi con trỏ sang {mine[1][:8]}, commit trỏ {sha[:8]} là con cháu; lấy {sha[:8]}")
    return new, notes, []


def cmd_move(a):
    repo, src, dst = a.repo, a.source, a.target
    if src == dst:
        raise Usage("nhánh nguồn và đích trùng nhau")
    for b in (src, dst):
        if git_rc(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{b}")[0]:
            raise Usage(f"không có nhánh cục bộ {b}")
    rng = a.range or f"{src}@{{upstream}}..{src}"
    commits = git(repo, "rev-list", "--reverse", "--topo-order", rng).split()
    if not commits:
        raise Usage(f"{rng} không có commit nào")
    if git(repo, "rev-list", "--merges", rng).strip():
        raise Usage(f"{rng} có merge commit; chỉ dời được chuỗi commit một cha")
    base = parents_of(repo, commits[0])[0]
    for prev, c in zip([base] + commits, commits):
        if parents_of(repo, c) != [prev]:
            raise Usage(f"{rng} không phải một chuỗi thẳng (ở {c[:8]})")
    for c in commits:
        if git_rc(repo, "merge-base", "--is-ancestor", c, dst)[0] == 0:
            raise Usage(f"{c[:8]} đã có trên {dst}")
    src_tip, dst_tip = resolve(repo, src), resolve(repo, dst)
    src_wt, dst_wt = worktree_of(repo, src), worktree_of(repo, dst)
    if not a.keep_source:
        if commits[-1] != src_tip:
            raise Usage(f"commit cuối của {rng} không phải đỉnh {src}; lùi nguồn sẽ bỏ cả commit sau nó (dùng --keep-source)")
        local = set(git(repo, "rev-list", src_tip, "--not", "--remotes").split())
        pushed = [c[:8] for c in commits if c not in local]
        if pushed:
            raise Usage(f"đã lên remote: {', '.join(pushed)}; lùi nhánh nguồn là viết lại lịch sử người khác đã kéo "
                        f"(dùng --keep-source để chỉ chép)")
        if src_wt:
            # Con trỏ submodule không tính: reset chỉ đổi index, không chạm thư mục submodule.
            touched = set(git(repo, "diff", "--name-only", "--no-renames", base, src_tip).splitlines())
            touched -= set(gitlinks(repo, base)) | set(gitlinks(repo, src_tip))
            clash = sorted(touched & dirty_paths(src_wt))
            if clash:
                raise Usage(f"{src_wt} đang sửa file các commit này chạm, lùi {src} sẽ đụng: {', '.join(clash)}")

    print(f"dời {len(commits)} commit {src} → {dst}" + (" (thử, không đổi nhánh)" if a.dry_run else ""))
    onto = dst_tip
    for c in commits:
        new, notes, left = pick(repo, onto, c)
        print(f"  {short(repo, c)}")
        if left:
            print("    CONFLICT, dừng, chưa đổi nhánh nào:")
            print_capped(left, a.top, "      ")
            return 1
        for n in notes:
            print(f"    {n}")
        if new:
            print(f"    → {new[:8]}")
            onto = new
    if a.dry_run:
        return 0
    if onto == dst_tip:
        print(f"{dst}: đã có sẵn mọi thay đổi, không đổi")
    elif dst_wt:
        git(dst_wt, "merge", "--ff-only", onto)
    else:
        git(repo, "update-ref", "-m", f"merge_audit move: {len(commits)} commit từ {src}", f"refs/heads/{dst}", onto, dst_tip)
    if onto != dst_tip:
        print(f"{dst}: {dst_tip[:8]} → {onto[:8]}" + (f" (ff ở {dst_wt})" if dst_wt else ""))
    if a.keep_source:
        return 0
    try:
        if src_wt:
            git(src_wt, "reset", "--keep", base)
        else:
            git(repo, "update-ref", "-m", f"merge_audit move: dời sang {dst}", f"refs/heads/{src}", base, src_tip)
    except Usage as e:
        raise Usage(f"{dst} đã nhận commit nhưng chưa lùi được {src}: {e}; lùi tay về {base[:8]}")
    print(f"{src}: {src_tip[:8]} → {base[:8]} (bản cũ còn ở reflog)")
    if src_wt:
        stale = [p for p, sha in gitlinks(repo, base).items() if gitlinks(repo, src_tip).get(p) != sha]
        for p in stale:
            print(f"  {p}: worktree submodule vẫn ở bản mới, git status báo M tới khi {src} nhận lại {dst}")
    return 0


# ---------------------------------------------------------------- squash

class Node:
    """Một repo trong cây dự án + submodule: commit chưa push của nhánh đang checkout, phần phải giữ, phần gộp."""

    def __init__(self, path, label):
        self.path, self.label = path, label
        self.children, self.remap = [], {}
        self.new_head = None


def other_tips(repo, branch):
    """(sha, tên) của mọi ref và HEAD worktree khác nhánh đang gộp; commit chúng giữ không được biến mất."""
    tips = []
    for line in git(repo, "for-each-ref", "--format=%(objectname) %(refname)").splitlines():
        sha, _, name = line.partition(" ")
        if name != f"refs/heads/{branch}":
            tips.append((sha, name.replace("refs/heads/", "").replace("refs/remotes/", "")))
    # Worktree có nhánh đã nằm trong ref; chỉ worktree tách rời cần thêm. Không so đường dẫn: submodule báo worktree
    # chính bằng thư mục .git/modules của nó.
    for block in git(repo, "worktree", "list", "--porcelain").split("\n\n"):
        lines = block.splitlines()
        if "detached" in lines:
            wt = next((x[9:] for x in lines if x.startswith("worktree ")), "?")
            tips += [(x[5:], f"worktree tách rời {wt}") for x in lines if x.startswith("HEAD ")]
    return tips


def link_history(repo, path, skip):
    """Mọi commit submodule mà một commit của repo (ngoài skip) từng trỏ tới ở path: {sha con: mô tả commit cha}."""
    out, cur = {}, None
    for line in git(repo, "log", "--all", "--format=C %H", "--raw", "--no-abbrev", "--", path).splitlines():
        if line.startswith("C "):
            cur = line[2:]
        elif line.startswith(":") and cur not in skip:
            sha = line.split("\t")[0].split()[3]
            if not set(sha) <= {"0"}:
                out.setdefault(sha, cur)
    return out


def plan_squash(path, label, pins):
    """Dựng Node từ trên xuống. pins: {sha của repo này: lý do} — commit repo cha còn trỏ tới sau khi gộp."""
    n = Node(path, label)
    n.branch = git(path, "symbolic-ref", "-q", "--short", "HEAD", ok=(0, 1)).strip()
    if not n.branch:
        raise Usage(f"{label}: HEAD tách rời (detached); checkout nhánh trước khi gộp")
    rc, up, _ = git_rc(path, "rev-parse", "--verify", "-q", "@{upstream}")
    if rc:
        raise Usage(f"{label}: nhánh {n.branch} không có upstream; chưa biết commit nào đã push")
    n.upstream, n.head = up.strip(), resolve(path, "HEAD")
    n.upstream_name = git(path, "rev-parse", "--abbrev-ref", "@{upstream}").strip()
    n.commits = git(path, "rev-list", "--reverse", "--topo-order", f"{n.upstream}..HEAD").split()
    if git(path, "rev-list", "--merges", f"{n.upstream}..HEAD").strip():
        raise Usage(f"{label}: có merge commit trong commit chưa push; chỉ gộp được chuỗi thẳng")
    index = {c: i for i, c in enumerate(n.commits)}
    floor, n.why = -1, ""
    marks = [(sha, f"ref {name}") for sha, name in other_tips(path, n.branch)] + [(s, r) for s, r in pins.items()]
    for sha, why in marks:
        rc, mb, _ = git_rc(path, "merge-base", sha, "HEAD")
        i = index.get(mb.strip(), -1) if rc == 0 else -1
        if i > floor:
            floor, n.why = i, why
    n.keep, n.squash = n.commits[:floor + 1], n.commits[floor + 1:]
    n.base = n.keep[-1] if n.keep else n.upstream
    head_links = gitlinks(path, "HEAD")
    for sub, sha in sorted(head_links.items()):
        sub_path = os.path.join(path, sub)
        if not os.path.exists(os.path.join(sub_path, ".git")):
            continue
        sub_pins = {s: f"{label} {c[:8]} trỏ tới" for s, c in link_history(path, sub, set(n.squash)).items()}
        if resolve(sub_path, "HEAD") != sha:
            sub_pins[sha] = f"{label} HEAD trỏ tới (submodule đang ở commit khác)"
        rc = git_rc(path, "diff", "--cached", "--quiet", "--", sub)[0]
        if rc:
            raise Usage(f"{label}: con trỏ {sub} có thay đổi đã stage; commit hay bỏ stage trước khi gộp")
        n.children.append((sub, plan_squash(sub_path, posixpath.join(label, sub) if label != "." else sub, sub_pins)))
    return n


def walk(n):
    yield n
    for _, c in n.children:
        yield from walk(c)


def print_plan(n):
    print(f"{n.label}: nhánh {n.branch}, {len(n.commits)} commit chưa có trên {n.upstream_name}")
    if n.keep:
        print(f"  giữ {len(n.keep)} tới {n.keep[-1][:8]} — {n.why}")
    print(f"  gộp {len(n.squash)}" + (" → 1" if len(n.squash) > 1 else " (không cần gộp)"))
    for c in n.squash:
        print(f"    {short(n.path, c)}")


def apply_squash(n, messages, dry):
    """Gộp từ dưới lên: submodule trước, rồi repo này với con trỏ trỏ tới commit gộp của submodule."""
    for sub, child in n.children:
        apply_squash(child, messages, dry)
        old_link = gitlinks(n.path, "HEAD").get(sub)
        if child.new_head and old_link == child.head:
            n.remap[sub] = child.new_head
    if len(n.squash) < 2 and not n.remap:
        return
    if not n.squash:
        raise Usage(f"{n.label}: con trỏ {', '.join(n.remap)} phải đổi mà mọi commit chưa push phải giữ")
    msg = messages.get(n.label)
    if msg is None and len(n.squash) == 1:
        msg = git(n.path, "log", "-1", "--format=%B", n.squash[0])
    if msg is None:
        n.new_head = "?"
        return
    if dry:
        n.new_head = "(thử)"
        return
    tree = resolve_tree(n)
    _, out = git_io(n.path, "commit-tree", tree, "-p", n.base, "-F", "-", data=msg)
    new = out.strip()
    changed = set(git(n.path, "diff", "--name-only", "--no-renames", n.head, new).splitlines())
    if changed != set(n.remap):
        raise Usage(f"{n.label}: commit gộp {new[:8]} khác đỉnh cũ ở {sorted(changed ^ set(n.remap))}; chưa đổi nhánh")
    git(n.path, "update-ref", "-m", f"merge_audit squash: {len(n.squash)} commit", f"refs/heads/{n.branch}", new, n.head)
    for sub, sha in n.remap.items():
        line = git(n.path, "ls-files", "-s", "--", sub).split()
        if line and line[1] == n.head_links_old[sub]:
            git(n.path, "update-index", "--cacheinfo", f"160000,{sha},{sub}")
    n.new_head = new
    print(f"{n.label}: {n.head[:8]} → {new[:8]} (bản cũ còn ở reflog); cây giống đỉnh cũ"
          + (f", trừ con trỏ {', '.join(sorted(n.remap))}" if n.remap else ""))


def resolve_tree(n):
    """Cây của đỉnh cũ, con trỏ submodule thay bằng commit gộp; dựng trong index tạm, index thật không đổi."""
    n.head_links_old = gitlinks(n.path, "HEAD")
    if not n.remap:
        return git(n.path, "rev-parse", "HEAD^{tree}").strip()
    tmp = os.path.join(git(n.path, "rev-parse", "--absolute-git-dir").strip(), "merge_audit_squash.index")
    env = {"GIT_INDEX_FILE": tmp}
    try:
        git_io(n.path, "read-tree", "HEAD", env=env)
        for sub, sha in n.remap.items():
            git_io(n.path, "update-index", "--cacheinfo", f"160000,{sha},{sub}", env=env)
        return git_io(n.path, "write-tree", env=env)[1].strip()
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def cmd_squash(a):
    messages = {}
    for item in a.message or []:
        label, sep, file = item.partition("=")
        if not sep:
            raise Usage(f"-m {item}: cần <repo>=<file>, repo là '.' hoặc đường dẫn submodule như khi in kế hoạch")
        with open(file, encoding="utf-8") as f:
            messages[label] = f.read()
    root = plan_squash(a.repo, ".", {})
    nodes = list(walk(root))
    unknown = set(messages) - {n.label for n in nodes}
    if unknown:
        raise Usage(f"-m cho repo không có trong cây: {', '.join(sorted(unknown))}")
    for n in nodes:
        print_plan(n)
    apply_squash(root, messages, dry=True)
    missing = [n.label for n in nodes if n.new_head == "?"]
    if missing:
        print(f"cần message (-m <repo>=<file>) cho: {', '.join(missing)}")
        return 0 if a.dry_run else 2
    if a.dry_run:
        return 0
    for n in nodes:
        n.new_head, n.remap = None, {}
    apply_squash(root, messages, dry=False)
    return 0


# ---------------------------------------------------------------- regroup

GROUPED = re.compile(r"^Gom \d+ commit:", re.M)


def is_ancestor(repo, a, b):
    return git_rc(repo, "merge-base", "--is-ancestor", a, b)[0] == 0


def read_cuts(repo, file):
    """Kế hoạch gom: mỗi dòng `<commit cuối nhóm> [tiêu đề]`, cũ trước mới sau; bỏ dòng trống và dòng `#`."""
    cuts = []
    with open(file, encoding="utf-8-sig") as f:
        for line in f:
            rev, _, title = line.strip().partition(" ")
            if rev and not rev.startswith("#"):
                cuts.append((resolve(repo, rev), title.strip()))
    return cuts


def deletions(repo, rng):
    """(commit, blob, đường dẫn) của mỗi lần một file bị xoá trong rng, cũ trước; file dời chỗ không tính."""
    rows, cur = [], None
    for line in git(repo, "-c", "core.quotePath=false", "log", "--reverse", "--topo-order", "-M", "--diff-filter=D", "--raw",
                    "--no-abbrev", "--format=C %H", rng).splitlines():
        if line.startswith("C "):
            cur = line[2:]
        elif line.startswith(":") and not line.startswith(":160000"):
            meta, _, path = line.partition("\t")
            rows.append((cur, meta.split()[2], path))
    return rows


def commit_info(repo, rng):
    """{sha: (ngày, tiêu đề, message, biến môi trường giữ tác giả và ngày)} của rng, đọc một lượt."""
    res = {}
    keys = ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE")
    for rec in git(repo, "log", "--format=%H%x1f%as%x1f%s%x1f%an%x1f%ae%x1f%aI%x1f%cn%x1f%ce%x1f%cI%x1f%B%x1e", rng).split("\x1e"):
        if rec.strip():
            sha, day, subject, *who, body = rec.lstrip("\n").split("\x1f")
            res[sha] = (day, subject, body, dict(zip(keys, who)))
    return res


def group_message(title, mine, info, trailer):
    rows = []
    for c in mine:
        _, subject, body, _ = info[c]
        rows.append(f"* {subject}")
        if GROUPED.search(body):  # commit đã gom ở lần trước: mang theo danh sách của nó
            rows += ["  " + l for l in body.splitlines() if l.lstrip().startswith("* ")]
    return f"{title}\n\nGom {len(mine)} commit:\n\n" + "\n".join(rows) + (f"\n\n{trailer}" if trailer else "") + "\n"


def print_draft(repo, rng, info):
    """Kế hoạch nháp để sửa: mỗi ngày một nhóm, kèm chỗ cần cắt thêm nếu muốn giữ bản cuối của file bị xoá."""
    gone = collections.Counter(c for c, _, _ in deletions(repo, rng))
    # Chỉ cắt trên chuỗi cha thứ nhất: điểm cắt sau luôn chứa điểm cắt trước.
    chain = git(repo, "rev-list", "--reverse", "--first-parent", rng).split()
    print("# <commit cuối nhóm> <tiêu đề>. Gộp hay tách nhóm bằng cách bỏ, thêm dòng; dòng cuối phải là đỉnh nhánh.")
    for day, run in itertools.groupby(chain, key=lambda c: info[c][0]):
        mine = list(run)
        print(f"# {day} · {len(mine)} commit" + (f" · {info[mine[-1]][1]}" if len(mine) == 1 else ""))
        for c in mine:
            if gone[c]:
                before = (parents_of(repo, c) or ["gốc"])[0]
                print(f"#   {c[:8]} xoá {gone[c]} file; cắt ở {before[:8]} thì bản cuối của chúng còn trong lịch sử")
        print(mine[-1][:12] + (f" {info[mine[-1]][1]}" if len(mine) > 1 else ""))


def tags_in(repo, old, tips):
    """(tên, sha tag, commit nó trỏ) của mỗi tag đứng trong phần viết lại; tag ở giữa nhóm thì không biết dời đi đâu."""
    rows = []
    for line in git(repo, "for-each-ref", "--format=%(refname)|%(objectname)|%(*objectname)", "refs/tags").splitlines():
        name, obj, peeled = line.split("|")
        commit = peeled or obj
        if commit in old:
            if commit not in tips:
                raise Usage(f"{name} trỏ {commit[:8]} ở giữa một nhóm; thêm điểm cắt ở đó để tag có chỗ đứng")
            rows.append((name, obj, commit))
    return rows


def moved_tag(repo, obj, commit, new):
    if obj == commit:
        return new
    raw = git(repo, "cat-file", "-p", obj).replace(f"object {commit}", f"object {new}", 1)
    return git_io(repo, "mktag", data=raw)[1].strip()


def unseen_upstream(repo, branch, up):
    """Số commit của upstream mà nhánh chưa từng có. Commit nhánh từng có (còn trong reflog) là bản cũ của chính nó, bị một
    lần gom chưa đẩy thay đi: gom lại lúc đó là chuyện thường, không phải mất commit của ai."""
    seen = git(repo, "log", "-g", "--format=^%H", f"refs/heads/{branch}")
    return int(git_io(repo, "rev-list", "--count", "--stdin", data=f"{up}\n^refs/heads/{branch}\n{seen}")[1])


def stale_links(repo, old):
    """(repo cha, số commit của phần viết lại mà nó từng trỏ tới); None khi repo không phải submodule."""
    parent = git(repo, "rev-parse", "--show-superproject-working-tree").strip()
    if not parent:
        return None
    path = os.path.relpath(git(repo, "rev-parse", "--show-toplevel").strip(), parent).replace(os.sep, "/")
    return parent, len(set(link_history(parent, path, set())) & old)


def cmd_regroup(a):
    repo = a.repo
    branch = git(repo, "symbolic-ref", "-q", "--short", "HEAD", ok=(0, 1)).strip()
    if not branch:
        raise Usage("HEAD tách rời (detached); checkout nhánh trước khi gom")
    head, base = resolve(repo, "HEAD"), resolve(repo, a.base) if a.base else None
    if base and not is_ancestor(repo, base, head):
        raise Usage(f"--base {a.base} không nằm trong lịch sử của {branch}")
    rng = f"{base}..{head}" if base else head
    rc, up, _ = git_rc(repo, "rev-parse", "--verify", "-q", "@{upstream}")
    up = "" if rc else up.strip()
    unseen = unseen_upstream(repo, branch, up) if up else 0
    if unseen:
        raise Usage(f"upstream có {unseen} commit chưa có trên {branch}; nhận về trước, không thì lần đẩy đè sẽ xoá chúng")
    info = commit_info(repo, rng)
    if not info:
        raise Usage(f"{rng} không có commit nào")
    if not a.plan:
        print_draft(repo, rng, info)
        return 0

    cuts, groups, prev = read_cuts(repo, a.plan), [], base
    if not cuts or cuts[-1][0] != head:
        raise Usage(f"dòng cuối của kế hoạch phải là đỉnh {branch} ({head[:8]})")
    for sha, title in cuts:
        if prev and (sha == prev or not is_ancestor(repo, prev, sha)):
            raise Usage(f"điểm cắt {sha[:8]} không nằm sau {prev[:8]}; xếp kế hoạch từ cũ tới mới")
        mine = git(repo, "rev-list", "--reverse", "--topo-order", f"{prev}..{sha}" if prev else sha).split()
        if len(mine) > 1 and not title:
            raise Usage(f"nhóm kết ở {sha[:8]} có {len(mine)} commit, cần tiêu đề")
        groups.append((mine, title))
        prev = sha
    tips = [mine[-1] for mine, _ in groups]
    tags = tags_in(repo, set(info), set(tips))

    kept = {l.split()[2] for t in tips + ([base] if base else []) for l in git(repo, "ls-tree", "-r", t).splitlines()}
    lost = [f"{path} — xoá ở {c[:8]}" for c, blob, path in deletions(repo, rng) if blob not in kept]
    if lost:
        print(f"bản cuối trước khi xoá của {len(lost)} file không còn ở điểm cắt nào:")
        print_capped(lost, a.top)
        if not a.allow_lost:
            print("chưa đổi gì; thêm điểm cắt ở commit ngay trước lần xoá, hay --allow-lost nếu bỏ được")
            return 1

    new_of, parent = {}, base
    for (mine, title), tip in zip(groups, tips):
        _, subject, body, who = info[tip]
        msg = group_message(title, mine, info, a.trailer) if len(mine) > 1 else (title + "\n" if title else body)
        tree = git(repo, "rev-parse", f"{tip}^{{tree}}").strip()
        parent = git_io(repo, "commit-tree", tree, *(["-p", parent] if parent else []), "-F", "-", data=msg, env=who)[1].strip()
        new_of[tip] = parent
        print(f"{len(mine):5} commit  {tip[:8]} → {parent[:8]}  {title or subject}")
    if git_rc(repo, "diff", "--quiet", "--no-ext-diff", head, parent)[0]:
        raise Usage(f"đỉnh mới {parent[:8]} khác nội dung đỉnh cũ {head[:8]}; chưa đổi nhánh")
    print(f"{len(info)} commit → {len(groups)}, nội dung ở mọi điểm cắt giữ nguyên")

    authors = {who["GIT_AUTHOR_EMAIL"] for _, _, _, who in info.values()}
    if len(authors) > 1:
        print(f"{len(authors)} tác giả trong phần viết lại: ai đã kéo bản cũ phải lấy lại nhánh sau lần đẩy đè")
    for sha, name in other_tips(repo, branch):
        mb = git_rc(repo, "merge-base", sha, head)[1].strip()
        if sha != up and mb in info and not name.startswith("refs/tags/"):
            print(f"{name}: còn đứng trên lịch sử cũ ({mb[:8]})")
    links = stale_links(repo, set(info) - set(new_of.values()))
    if links and links[1]:
        print(f"repo cha {links[0]}: đang hay từng trỏ {links[1]} commit cũ; sau lần đẩy đè máy khác không lấy được chúng, "
              f"commit con trỏ mới")
    if a.dry_run:
        return 0
    moves = [(f"refs/heads/{branch}", parent, head)] + [(n, moved_tag(repo, obj, c, new_of[c]), obj) for n, obj, c in tags]
    git_io(repo, "update-ref", "-m", f"merge_audit regroup: {len(info)} → {len(groups)} commit", "--stdin",
           data="".join(f"update {name} {new} {old}\n" for name, new, old in moves))
    print(f"{branch}: {head[:8]} → {parent[:8]}" + "".join(f", {n} dời theo" for n, _, _ in tags)
          + f"; lấy lại bản cũ: git update-ref refs/heads/{branch} {head}")
    if up and not is_ancestor(repo, up, parent):
        remote, ref = git(repo, "for-each-ref", "--format=%(upstream:remotename) %(upstream:remoteref)", f"refs/heads/{branch}").split()
        print(f"chưa đẩy. Đừng pull trước khi đẩy: git push --force-with-lease={ref}:{up} {remote} {branch}:{ref}"
              + "".join(f" +{n}" for n, _, _ in tags))
    return 0


def cmd_check(a):
    """Một lệnh soát trọn sau merge: chạy `lines` rồi `assets` trên cùng merge commit."""
    rc_lines = cmd_lines(a)
    print()
    rc_assets = cmd_assets(a)
    return 1 if (rc_lines or rc_assets) else 0


# ---------------------------------------------------------------- cli

def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", dest="top_repo", default=None, help="gốc repo, mặc định .")
    ap.add_argument("--top", dest="top_limit", type=int, default=None, help="số dòng tối đa mỗi mục")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan", help="trước merge: commit dời thư mục, rename ghép sai, file mới lạc thư mục, conflict")
    p.add_argument("ours")
    p.add_argument("theirs")
    p.add_argument("--min-renames", type=int, default=20, help="ngưỡng coi một commit là commit dời thư mục")
    p.set_defaults(run=cmd_plan)

    t = sub.add_parser("take", help="lúc giải conflict: chọn từng khối của một file, phần git đã ghép sạch giữ nguyên")
    t.add_argument("file")
    t.add_argument("choices", nargs="*", help="mỗi khối một chữ: ours, theirs, ours+theirs, theirs+ours, none, keep, "
                   "@<file chữ thay>; bỏ trống thì liệt kê khối")
    t.set_defaults(run=cmd_take)

    c = sub.add_parser("check", help="sau merge (1 lệnh): chạy cả lines và assets")
    c.add_argument("merge", nargs="?", default="HEAD")
    c.add_argument("--ext", default=TEXT_EXTS, help=f"mặc định {TEXT_EXTS}")
    c.add_argument("--samples", type=int, default=3, help="số dòng mẫu mỗi file")
    c.add_argument("--near", type=int, default=3,
                   help="báo chỗ hai cha sửa cách nhau tối đa chừng này dòng mà git ghép không conflict; 0 để tắt")
    c.add_argument("--all", action="store_true", help="assets: in cả lỗi có sẵn ở một cha")
    c.add_argument("--groups", default=GROUPS_DIR, help=f"thư mục group Addressables, mặc định {GROUPS_DIR}")
    c.set_defaults(run=cmd_check)

    l = sub.add_parser("lines", help="sau merge: dòng mỗi cha thêm (so base) không còn trong merge")
    l.add_argument("merge", nargs="?", default="HEAD")
    l.add_argument("--ext", default=TEXT_EXTS, help=f"mặc định {TEXT_EXTS}")
    l.add_argument("--samples", type=int, default=3, help="số dòng mẫu mỗi file")
    l.add_argument("--near", type=int, default=3,
                   help="báo chỗ hai cha sửa cách nhau tối đa chừng này dòng mà git ghép không conflict; 0 để tắt")
    l.set_defaults(run=cmd_lines)

    s = sub.add_parser("assets", help="sau merge: GUID trùng, meta, tham chiếu gãy, thư mục sống lại, field đã bỏ, Addressables")
    s.add_argument("merge", nargs="?", default="HEAD")
    s.add_argument("--all", action="store_true", help="in cả lỗi có sẵn ở một cha")
    s.add_argument("--groups", default=GROUPS_DIR, help=f"thư mục group Addressables, mặc định {GROUPS_DIR}")
    s.set_defaults(run=cmd_assets)

    f = sub.add_parser("refs", help="trước push: YAML trong khoảng commit trỏ GUID không có trong commit (asset chưa track)")
    f.add_argument("range", nargs="?", default="@{upstream}..HEAD", help="<a>..<b> hoặc một commit; mặc định @{upstream}..HEAD")
    f.set_defaults(run=cmd_refs)

    r = sub.add_parser("replay", help="merge commit có sửa gì ngoài kết quả merge tự động")
    r.add_argument("merges", nargs="*")
    r.add_argument("--range", help="mọi merge commit trong a..b")
    r.add_argument("--find-renames", type=int, help="ngưỡng rename khi dựng lại, mặc định như git merge thường")
    r.set_defaults(run=cmd_replay)

    m = sub.add_parser("move", help="dời chuỗi commit chưa push từ nhánh nguồn sang nhánh đích, rồi lùi nguồn")
    m.add_argument("source")
    m.add_argument("target")
    m.add_argument("--range", help="khoảng a..b cần dời; mặc định <source>@{upstream}..<source> (commit chưa push)")
    m.add_argument("--keep-source", action="store_true", help="chỉ chép sang đích, không lùi nguồn")
    m.add_argument("--dry-run", action="store_true", help="dựng và kiểm bản chép, không đổi nhánh nào")
    m.set_defaults(run=cmd_move)

    q = sub.add_parser("squash", help="gộp commit chưa push của dự án và submodule, giữ commit ref khác hay repo cha còn trỏ")
    q.add_argument("-m", "--message", action="append", metavar="REPO=FILE",
                   help="message cho repo ('.' hay đường dẫn submodule); cần khi gộp từ hai commit trở lên")
    q.add_argument("--dry-run", action="store_true", help="in phần giữ, phần gộp của từng repo, không đổi gì")
    q.set_defaults(run=cmd_squash)

    g = sub.add_parser("regroup", help="gom lịch sử của nhánh, kể cả phần đã push, thành ít commit theo điểm cắt chọn sẵn")
    g.add_argument("--plan", help="file kế hoạch, mỗi dòng `<commit cuối nhóm> [tiêu đề]`; bỏ trống thì in kế hoạch nháp theo ngày")
    g.add_argument("--base", help="giữ nguyên lịch sử tới commit này, chỉ gom phần sau")
    g.add_argument("--trailer", help="dòng cuối thêm vào message của nhóm gom, như Co-Authored-By")
    g.add_argument("--allow-lost", action="store_true", help="vẫn gom khi bản cuối của file đã xoá không còn ở điểm cắt nào")
    g.add_argument("--dry-run", action="store_true", help="dựng và kiểm lịch sử mới, không dời nhánh, tag")
    g.set_defaults(run=cmd_regroup)

    for sp in (p, c, l, s, f, r, m, q, g):
        sp.add_argument("--repo", default=None)
        sp.add_argument("--top", type=int, default=None, help="số dòng tối đa mỗi mục")
    return ap


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    args.repo = getattr(args, "repo", None) or getattr(args, "top_repo", None) or "."
    args.top = getattr(args, "top", None) or getattr(args, "top_limit", None) or 40
    try:
        return args.run(args)
    except Usage as e:
        print(f"lỗi: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
