"""Kiểm kê file của repo git và thư mục ngoài git: ai đọc nó, commit cuối, từ vựng cấm, đoạn viết hai nơi, trang
`.html` lệch bản `.md`, lệnh tài liệu nêu mà script không có — cho một đợt dọn repo.

    python -X utf8 -I repo_audit.py inventory --words <words.json> --repo <dir> [--repo <dir> ...]
                                    [--outside <dir> ...] [--cite <đường dẫn>=<regex> ...] [--out <file.tsv>]
    python -X utf8 -I repo_audit.py vocab --words <words.json> --repo <dir>
    python -X utf8 -I repo_audit.py dupes --repo <dir> [--repo <dir> ...] [--glob <glob>] [--skip <glob>]
                                    [--extra <file.jsonl>:<trường>[,<trường>]] [--threshold 0.5]
    python -X utf8 -I repo_audit.py dupes --py --repo <dir> [--repo <dir> ...] [--skip <glob>] [--min-shingles 25]
    python -X utf8 -I repo_audit.py pages <trang.html | thư mục> ...
    python -X utf8 -I repo_audit.py commands --repo <dir> [--repo <dir> ...] [--skip <glob>]
    python -X utf8 -I repo_audit.py selftest

`pages` so mỗi trang `.html` với file `.md` cùng tên cạnh nó: chuỗi trong `<code>` không có trong `.md`, mục lục
(`href="#…"`) trỏ `id` không tồn tại, `<section id>` không có trong mục lục, và ký tự vô hình nằm thẳng trong hai file.
Mã thoát 1 khi có lỗi, dòng cuối `trang: n · lỗi: k`.

`commands` tìm trong `.md`, `.html` mọi chỗ gọi `<script>.py <lệnh>` viết như code và báo chỗ nêu lệnh con mà argparse của
script đó không khai. Mã thoát 1 khi có lỗi, dòng cuối `script: n · chỗ gọi: m · lỗi: k`.

`dupes` cắt file Markdown trong git thành đơn vị (đoạn văn, mục danh sách, hàng bảng; bỏ khối code) và in cặp đơn vị
có tỉ lệ bộ ba từ chung trên đơn vị ngắn hơn ≥ ngưỡng — ứng viên "một điều viết hai nơi" để người dọn phân xử. `--extra`
thêm mỗi hàng JSONL làm một đơn vị (ví dụ câu của một phép kiểm) và chỉ in cặp chạm hàng đó: luật đã có máy canh mà vẫn
được viết lại bằng lời. So theo chữ: hai bản khác ngôn ngữ hay viết lại hẳn ý thì không thấy.
`--py` cùng cách chấm, đơn vị là câu lệnh ghép và dict literal của file Python, token lấy từ AST — ứng viên đoạn code
chép sang chỗ khác.

`inventory` ghi TSV, mỗi dòng một mục: mọi file trong git của từng `--repo` (bỏ `.meta`), và mọi thư mục ngoài git tới
sâu 3 dưới mỗi `--outside`. Cột `readers` là số file văn bản của mọi repo đã cho nhắc tới mục đó: đường dẫn hay tên
file trong chữ (khớp đuôi đường dẫn; tên trần trùng nhiều file thì đánh `~`), `import <module>` của Python, tên type
`.cs` trong file `.cs` khác, regex của `--cite` (trích dẫn kiểu "blueprint 4.8"), hoặc — khi file không ai gọi thẳng —
một thư mục cha được nhắc (đánh `dir:`). Đây là heuristic để người dọn phán xử, không phải chứng minh không ai đọc.
In ra màn hình chỉ bản tóm.

`vocab` soát file trong git của một repo theo file từ vựng (trừ chính file đó khi nó nằm trong repo); in `đường dẫn:dòng: <từ>: <đoạn>` cho mỗi chỗ trúng ngoài
chỗ miễn, cả chỗ miễn không còn khớp gì (miễn cũ phải xoá). Mã thoát 1 khi có lỗi, dòng cuối luôn là `lỗi: n`.

File từ vựng (JSON): `words` {id: {"re": regex không phân biệt hoa thường, "why": lý do cấm}} · `skip` [glob đường
dẫn không soát — ảnh, dữ liệu ngoài] · `allow` [{"path": glob, "word": id, "line": chuỗi con của dòng (tuỳ), "why":
lý do}]: miễn từng chỗ, có lý do. Glob theo `fnmatch`, `*` khớp cả `/`.
"""
import argparse
import ast
import contextlib
import fnmatch
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import warnings

TEXT_MAX = 4 * 1024 * 1024  # file văn bản lớn hơn thì coi là dữ liệu, không đọc
FILE_TOKEN = re.compile(r"[\w~.\-/]*[\w\-]\.(?:py|md|jsonl|json|cs|js|html|txt|png|jpg|jpeg|webp|asmdef|toml|ya?ml|tsv|csv|gif|mp4|uss|uxml|shader)\b")
DIR_TOKEN = re.compile(r"[\w~.\-]+(?:/[\w~.\-]+)+/?")
PY_IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+))", re.M)
CS_IDENT = re.compile(r"\b[A-Z]\w+\b")
SKIP_DIRS = {".git", "__pycache__", "Library", "Temp", "node_modules", ".venv"}


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout


def tracked(repo):
    """Đường dẫn tương đối các file trong git, bỏ `.meta` và con trỏ submodule."""
    out = git(repo, "ls-files", "-s")
    files = []
    for line in out.splitlines():
        mode, _, _, path = line.split(None, 3)
        if mode != "160000" and not path.endswith(".meta"):
            files.append(path)
    return files


def last_commits(repo):
    """{đường dẫn: 'hash ngày'} của commit cuối chạm mỗi file, một lần `git log`."""
    out = git(repo, "log", "--name-only", "--no-renames", "--format=@%h %ad", "--date=short")
    seen, cur = {}, ""
    for line in out.splitlines():
        if line.startswith("@"):
            cur = line[1:]
        elif line and line not in seen:
            seen[line] = cur
    return seen


def read_text(path):
    """Nội dung file văn bản; None với file nhị phân hay quá lớn."""
    try:
        if os.path.getsize(path) > TEXT_MAX:
            return None
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="replace")


def load_words(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    words = {k: re.compile(v["re"], re.I) for k, v in data.get("words", {}).items()}
    return words, data.get("skip", []), data.get("allow", [])


def match_glob(path, globs):
    return any(fnmatch.fnmatchcase(path, g) for g in globs)


def vocab_hits(rel, text, words, allow, used):
    """[(dòng, id, đoạn)] trúng ngoài chỗ miễn; đánh dấu chỉ số miễn đã dùng vào `used`."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for wid, rx in words.items():
            m = rx.search(line)
            if not m:
                continue
            exempt = None
            for i, a in enumerate(allow):
                if a["word"] == wid and fnmatch.fnmatchcase(rel, a["path"]) and a.get("line", "") in line:
                    exempt = i
                    break
            if exempt is None:
                s = max(0, m.start() - 40)
                hits.append((n, wid, line[s:m.end() + 40].strip()))
            else:
                used.add(exempt)
    return hits


def norm(token):
    t = token.replace("\\", "/").rstrip("/")
    while t.startswith("../") or t.startswith("./"):
        t = t[3:] if t.startswith("../") else t[2:]
    return t


class Corpus:
    """Mọi file văn bản của các repo: chỉ mục token đường dẫn, import, tên type để tra ai đọc một mục."""

    def __init__(self, entries, cites):
        self.by_base, self.dirs, self.imports, self.idents = {}, {}, {}, {}
        self.cites = [(target, re.compile(rx, re.I), set()) for target, rx in cites]
        for key, text in entries:
            for tok in set(FILE_TOKEN.findall(text)):
                t = norm(tok)
                self.by_base.setdefault(t.rsplit("/", 1)[-1], []).append((key, t))
            for tok in set(DIR_TOKEN.findall(text)):
                parts = norm(tok).split("/")
                for i in range(len(parts) - 1):  # mọi đuôi có từ hai đoạn trở lên
                    self.dirs.setdefault("/".join(parts[i:]), set()).add(key)
            if key.endswith(".py"):
                for a, b in PY_IMPORT.findall(text):
                    for mod in (a or b).replace(" ", "").split(","):
                        if mod:
                            self.imports.setdefault(mod.split(".")[-1], set()).add(key)
            if key.endswith(".cs"):
                for ident in set(CS_IDENT.findall(text)):
                    self.idents.setdefault(ident, set()).add(key)
            for _, rx, found in self.cites:
                if rx.search(text):
                    found.add(key)

    def readers(self, key, forms):
        """(tập file đọc trực tiếp, cờ mơ hồ, tập file đọc qua thư mục cha). `forms`: các cách viết đường dẫn của mục."""
        base = key.rsplit("/", 1)[-1]
        direct, vague = set(), False
        for reader, tok in self.by_base.get(base, []):
            if "/" in tok:
                if any(f == tok or f.endswith("/" + tok) for f in forms):
                    direct.add(reader)
            else:
                direct.add(reader)
                vague = True
        stem, ext = os.path.splitext(base)
        if ext == ".py":
            direct |= {r for r in self.imports.get(stem, ()) if r.rsplit("/", 1)[0] == key.rsplit("/", 1)[0]}
        if ext == ".cs":
            direct |= self.idents.get(stem, set())
        for target, _, found in self.cites:
            if any(f == target or f.endswith("/" + target) for f in forms):
                direct |= found
        direct.discard(key)
        via_dir = set()
        if not direct:
            for form in forms:
                parts = form.split("/")
                for i in range(len(parts) - 1, 1, -1):
                    via_dir |= self.dirs.get("/".join(parts[:i]), set())
            via_dir.discard(key)
        return direct, vague, via_dir


def collect(repos, words, skip, allow):
    """[(khoá, đường dẫn tuyệt đối, repo, rel, text|None)] — khoá là đường dẫn tính từ repo đầu tiên."""
    root = os.path.abspath(repos[0])
    items = []
    for repo in repos:
        repo = os.path.abspath(repo)
        prefix = os.path.relpath(repo, root).replace("\\", "/")
        prefix = "" if prefix == "." else prefix + "/"
        for rel in tracked(repo):
            path = os.path.join(repo, rel)
            text = read_text(path) if os.path.isfile(path) else None
            items.append((prefix + rel, path, repo, rel, text))
    return root, items


def outside_dirs(base, depth=3):
    """Thư mục dưới `base` tới sâu `depth`: (đường dẫn, số file, byte, mtime mới nhất, [file văn bản])."""
    found = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        if os.path.relpath(dirpath, base).count(os.sep) >= depth - 1 and dirpath != base:
            dirnames[:] = []
        files, size, mtime = 0, 0, 0
        for d, _, names in os.walk(dirpath):
            for name in names:
                p = os.path.join(d, name)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                files += 1
                size += st.st_size
                mtime = max(mtime, st.st_mtime)
        found.append((dirpath, files, size, mtime))
    return found


def cmd_inventory(args):
    words, skip, allow = load_words(args.words)
    root, items = collect(args.repo, words, skip, allow)
    cites = [c.split("=", 1) for c in args.cite]
    corpus = Corpus([(k, t) for k, _, _, _, t in items if t is not None], cites)
    commits = {}
    for repo in args.repo:
        repo = os.path.abspath(repo)
        prefix = os.path.relpath(repo, root).replace("\\", "/")
        commits[repo] = (("" if prefix == "." else prefix + "/"), last_commits(repo))
    rows, used = [], set()
    for key, path, repo, rel, text in items:
        prefix, log = commits[repo]
        forms = {key, rel}
        direct, vague, via = corpus.readers(key, forms)
        hits = []
        if text is not None and not match_glob(rel, skip):
            hits = vocab_hits(rel, text, words, allow, used)
        rows.append(("git", key, len(direct), ("~" if vague else ""), sorted(direct)[:3], len(via), log.get(rel, ""),
                     len(hits), sorted({h[1] for h in hits})))
    tracked_abs = {os.path.normcase(os.path.abspath(p)) for _, p, _, _, _ in items}
    for base in args.outside:
        for d, files, size, mtime in outside_dirs(base):
            key = os.path.relpath(d, root).replace("\\", "/")
            inside = [t for t in tracked_abs if t.startswith(os.path.normcase(os.path.abspath(d)) + os.sep)]
            kind = "partial" if inside else "outside"
            n_hits, ids = 0, set()
            for dd, _, names in os.walk(d):
                for name in names:
                    p = os.path.join(dd, name)
                    text = read_text(p) if not name.endswith(".meta") else None
                    if text:
                        h = vocab_hits(key + "/" + name, text, words, [], set())
                        n_hits += len(h)
                        ids |= {x[1] for x in h}
            forms = {key, key.split("/", 1)[-1]}
            direct = set()
            for form in forms:
                parts = form.split("/")
                direct |= corpus.dirs.get("/".join(parts[-2:]), set()) if len(parts) >= 2 else set()
            day = time.strftime("%Y-%m-%d", time.localtime(mtime)) if mtime else ""
            rows.append((kind, key, len(direct), f"{size // 1024}KB/{files}f", sorted(direct)[:3], 0, day, n_hits,
                         sorted(ids)))
    out = open(args.out, "w", encoding="utf-8", newline="\n") if args.out else None
    if out:
        out.write("kind\tpath\treaders\tnote\tsample_readers\tvia_dir\tlast\tvocab\twords\n")
        for r in rows:
            out.write("\t".join([r[0], r[1], str(r[2]), r[3], ",".join(r[4]), str(r[5]), r[6], str(r[7]),
                                 ",".join(r[8])]) + "\n")
        out.close()
    git_rows = [r for r in rows if r[0] == "git"]
    print(f"mục git: {len(git_rows)} · không ai đọc thẳng: {sum(1 for r in git_rows if r[2] == 0)} "
          f"(trong đó qua thư mục cha: {sum(1 for r in git_rows if r[2] == 0 and r[5])}) · "
          f"có từ vựng: {sum(1 for r in git_rows if r[7])} file, {sum(r[7] for r in git_rows)} chỗ")
    other = [r for r in rows if r[0] != "git"]
    if other:
        print(f"thư mục ngoài git: {len(other)} · có từ vựng: {sum(1 for r in other if r[7])}")
    stale = [a for i, a in enumerate(allow) if i not in used]
    for a in stale:
        print(f"miễn không còn khớp: {a['path']} · {a['word']}")
    if args.out:
        print(f"bảng: {args.out}")
    return 0


def cmd_vocab(args):
    words, skip, allow = load_words(args.words)
    repo = args.repo[0]
    own = os.path.relpath(os.path.abspath(args.words), os.path.abspath(repo)).replace(os.sep, "/")
    used, errors = set(), 0
    for rel in tracked(repo):
        if rel == own or match_glob(rel, skip):
            continue
        text = read_text(os.path.join(repo, rel))
        if text is None:
            continue
        for n, wid, excerpt in vocab_hits(rel, text, words, allow, used):
            print(f"{rel}:{n}: {wid}: {excerpt}")
            errors += 1
    for i, a in enumerate(allow):
        if i not in used:
            print(f"miễn không còn khớp, xoá: {a['path']} · {a['word']} · {a.get('line', '')}")
            errors += 1
    print(f"lỗi: {errors}")
    return 1 if errors else 0


WORD = re.compile(r"\w+")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
SHINGLE = 3  # bộ ba từ liền nhau: đủ dài để không trúng cụm phổ biến, đủ ngắn để bắt câu viết lại ít chữ


def md_units(text):
    """[(dòng, đoạn)] của một file Markdown: mỗi đoạn văn, mỗi mục danh sách, mỗi hàng bảng một đơn vị; bỏ khối code."""
    units, buf, start, fence = [], [], 0, False

    def flush():
        if buf:
            units.append((start, " ".join(buf)))
            buf.clear()

    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```"):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        if not s or s.startswith("#") or s.startswith("<!--"):
            flush()
            continue
        if s.startswith("|"):
            flush()
            if not set(s) <= set("|-: "):
                units.append((n, s))
            continue
        if LIST_ITEM.match(line) or s.startswith(">"):
            flush()
        if not buf:
            start = n
        buf.append(s.lstrip("> "))
    flush()
    return units


def grams(toks, size=SHINGLE):
    return {" ".join(toks[i:i + size]) for i in range(len(toks) - size + 1)}


def shingles(text):
    return grams(WORD.findall(text.lower()))


# `--py`: đơn vị là câu lệnh ghép và dict literal của file Python, token lấy từ AST; chấm điểm chung với văn xuôi
PY_UNITS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try,
            ast.If)
PY_SHINGLE = 3
PY_DICT_KEYS = 4  # dict ít khoá hơn là chữ khuôn
PY_STR_MAX = 20  # chuỗi dài hơn là câu báo: thành một token, đổi lời không che đoạn chép


def py_bound(node):
    """Tên được gán trong đơn vị (đích gán, for, with, comprehension, tham số, tên hàm lồng)."""
    bound = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            bound.add(n.id)
        elif isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
        elif n is not node and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
    return bound


def py_tokens(roots, bound):
    """Đi thẳng AST: tên loại node; tên ngoài đơn vị giữ nguyên, tên gán trong đơn vị thành v0, v1… theo thứ tự gặp."""
    toks, seen = [], {}

    def name(n):
        return f"v{seen.setdefault(n, len(seen))}" if n in bound else n

    def walk(node):
        if isinstance(node, ast.expr_context):
            return
        toks.append(type(node).__name__)
        if isinstance(node, ast.JoinedStr):  # chữ của f-string bỏ, chỉ giữ biểu thức chèn
            for v in node.values:
                if isinstance(v, ast.FormattedValue):
                    walk(v)
            return
        if isinstance(node, ast.Name):
            toks.append(name(node.id))
        elif isinstance(node, ast.arg):
            toks.append(name(node.arg))
        elif isinstance(node, ast.Attribute):
            toks.append(node.attr)
        elif isinstance(node, ast.keyword) and node.arg:
            toks.append(node.arg)
        elif isinstance(node, ast.alias):
            toks.append(node.name)
        elif isinstance(node, (ast.ExceptHandler, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name:
            toks.append(name(node.name))
        elif isinstance(node, ast.Constant):
            v = node.value
            toks.append("STR" if isinstance(v, (str, bytes)) and len(v) > PY_STR_MAX else repr(v))
        for child in ast.iter_child_nodes(node):
            walk(child)

    for root in roots:
        walk(root)
    return toks


def py_units(source):
    """[(dòng đầu, dòng cuối, token)]: câu lệnh ghép (hàm chỉ lấy thân, bỏ docstring) và dict từ `PY_DICT_KEYS` khoá."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source.lstrip("\ufeff"))
    units = []
    for node in ast.walk(tree):
        if isinstance(node, PY_UNITS):
            roots = [node]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                roots = node.body[1:] if ast.get_docstring(node) is not None else node.body
        elif isinstance(node, ast.Dict) and len(node.keys) >= PY_DICT_KEYS:
            roots = [node]
        else:
            continue
        units.append((node.lineno, node.end_lineno, py_tokens(roots, py_bound(node))))
    return units


def inside(a, b):
    """Đơn vị a = (file, đầu, cuối) nằm trong b (kể cả trùng dải)."""
    return a[0] == b[0] and b[1] <= a[1] and a[2] <= b[2]


def outer_pairs(pairs, spans):
    """Bỏ cặp một đơn vị với chính tổ tiên hay con cháu của nó, và cặp đã nằm gọn trong một cặp bao ngoài. Hai cặp
    trùng dải dòng ở cả hai vế (câu lệnh một dòng và dict trong nó) là một cặp: giữ cặp gặp trước, không để chúng
    loại lẫn nhau."""
    kept, taken = [], set()
    for p in pairs:
        a, b = spans[p[1]], spans[p[2]]
        if inside(a, b) or inside(b, a) or frozenset((a, b)) in taken:
            continue
        taken.add(frozenset((a, b)))
        kept.append(p)
    pairs, by_files = kept, {}
    for p in pairs:
        by_files.setdefault(frozenset((spans[p[1]][0], spans[p[2]][0])), []).append(p)

    def implied(p):
        a, b = spans[p[1]], spans[p[2]]
        return any(q is not p and (inside(a, spans[q[1]]) and inside(b, spans[q[2]])
                                   or inside(a, spans[q[2]]) and inside(b, spans[q[1]]))
                   for q in by_files[frozenset((a[0], b[0]))])

    return [p for p in pairs if not implied(p)]


def json_field(row, path):
    for k in path.split("."):
        row = row.get(k) if isinstance(row, dict) else None
    return row if isinstance(row, str) else ""


def dupe_pairs(units, threshold, min_shared, common):
    """[(điểm, i, j, chung)] cặp đơn vị có tỉ lệ bộ ba chung trên đơn vị ngắn hơn ≥ threshold.

    Chỉ số ngược theo bộ ba; bộ ba nằm ở hơn `common` đơn vị là chữ khuôn (đầu bảng, câu mẫu), không tính."""
    index = {}
    for i, (_, _, sh) in enumerate(units):
        for s in sh:
            index.setdefault(s, []).append(i)
    shared = {}
    for posting in index.values():
        if len(posting) > common:
            continue
        for a in range(len(posting)):
            for b in range(a + 1, len(posting)):
                key = (posting[a], posting[b])
                shared[key] = shared.get(key, 0) + 1
    out = []
    for (i, j), c in shared.items():
        if c < min_shared:
            continue
        score = c / min(len(units[i][2]), len(units[j][2]))
        if score >= threshold:
            out.append((score, i, j, c))
    out.sort(key=lambda t: (-t[0], -t[3]))
    return out


def cmd_dupes(args):
    units, spans = [], []  # (nhãn, chữ, bộ ba) · `--py`: (file, dòng đầu, dòng cuối) cùng chỉ số
    py = getattr(args, "py", False)
    for repo in args.repo:
        name = os.path.basename(os.path.abspath(repo))
        for rel in tracked(repo):
            if not match_glob(rel, args.glob) or match_glob(rel, args.skip):
                continue
            text = read_text(os.path.join(repo, rel))
            if text is None:
                continue
            if py:
                try:
                    found = py_units(text)
                except (SyntaxError, ValueError, RecursionError) as e:
                    print(f"không parse được, bỏ: {name}/{rel}: {e}", file=sys.stderr)
                    continue
                lines = text.split("\n")
                for first, last, toks in found:
                    sh = grams(toks, PY_SHINGLE)
                    if len(sh) >= args.min_shingles:
                        units.append((f"{name}/{rel}:{first}-{last}", lines[first - 1].strip(), sh))
                        spans.append((f"{name}/{rel}", first, last))
                continue
            for n, para in md_units(text):
                sh = shingles(para)
                if len(sh) >= args.min_shingles:
                    units.append((f"{name}/{rel}:{n}", para, sh))
    n_doc = len(units)
    for spec in args.extra:
        path, _, fields = spec.rpartition(":")  # đường dẫn Windows có `C:`
        with open(path, encoding="utf-8") as f:
            for k, line in enumerate(f, 1):
                if not line.strip():
                    continue
                row = json.loads(line)
                for field in fields.split(","):
                    para = json_field(row, field)
                    sh = shingles(para)
                    if len(sh) >= args.min_shingles:
                        units.append((f"{os.path.basename(path)}#{row.get('id', k)}.{field}", para, sh))
    pairs = dupe_pairs(units, args.threshold, args.min_shared, args.common)
    if args.extra:
        pairs = [p for p in pairs if (p[1] >= n_doc) != (p[2] >= n_doc)]
    if py:
        pairs = outer_pairs(pairs, spans)
    for score, i, j, c in pairs[:args.limit]:
        print(f"{score:.2f} ({c})  {units[i][0]}  ~  {units[j][0]}")
        print(f"    {units[i][1][:140]}")
        print(f"    {units[j][1][:140]}")
    print(f"đơn vị: {len(units)} · cặp: {len(pairs)}")
    return 0


CODE = re.compile(r"<code\b[^>]*>(.*?)</code>", re.S)
PRE = re.compile(r"<pre\b.*?</pre>", re.S)
MERMAID = re.compile(r"""<pre\b[^>]*class=["'][^"']*\bmermaid\b[^"']*["'][^>]*>(.*?)</pre>""", re.S)
HTML_LABELS_ON = re.compile(r"htmlLabels\s*:\s*true\b")
MERMAID_TAG = re.compile(r"</?([a-zA-Z\u00C0-\u024F\u1E00-\u1EFF][\w-]*)\b[^>]*/?>")
MERMAID_SAFE = frozenset({"br", "b", "i", "u", "s", "em", "strong", "code", "small", "sub", "sup", "span", "div", "p", "hr"})
TAG = re.compile(r"<[^>]+>")
ANY_ID = re.compile(r"""\bid=["']([^"']+)["']""")
SECTION_ID = re.compile(r"""<section\b[^>]*\bid=["']([^"']+)["']""")
TOC_LINK = re.compile(r"""\bhref=["']#([^"']+)["']""")
INVISIBLE = {0x00A0: "NBSP", 0x00AD: "SHY", 0x200B: "ZWSP", 0xFEFF: "BOM"}


def mermaid_errors(page):
    """Nhãn `&lt;name&gt;` trong `<pre class=\"mermaid\">` bị giải thành `<name>` và trình duyệt nuốt khi `htmlLabels: true`."""
    if not HTML_LABELS_ON.search(page):
        return []
    bad = []
    for block in MERMAID.findall(page):
        for tag in MERMAID_TAG.findall(html.unescape(block)):
            if tag.lower() not in MERMAID_SAFE:
                bad.append(tag)
    return [f"mermaid htmlLabels nuốt thẻ <{t}>: dùng {{{t}}} hoặc &amp;lt;{t}&amp;gt;" for t in dict.fromkeys(bad)]


def page_errors(page, source=None):
    """Lỗi của một trang; có `source` thì soát thêm `<code>` so với `.md` (bỏ khối `<pre>`)."""
    errors = []
    if source is not None:
        plain = lambda s: " ".join(html.unescape(TAG.sub("", s)).split())
        known = " ".join(source.split())
        codes = dict.fromkeys(plain(c) for c in CODE.findall(PRE.sub("", page)))
        errors += [f"<code> không có trong .md: {c}" for c in codes if c not in known]
    ids, links = set(ANY_ID.findall(page)), set(TOC_LINK.findall(page))
    errors += [f"href trỏ id không tồn tại: #{i}" for i in sorted(links - ids)]
    errors += [f"section không có trong mục lục: #{i}" for i in SECTION_ID.findall(page) if i not in links]
    errors += mermaid_errors(page)
    return errors


def invisible_errors(text):
    body = text[1:] if text.startswith("\ufeff") else text  # BOM đầu file là hợp lệ
    return [f"dòng {n}: ký tự vô hình {INVISIBLE[ord(c)]}, viết dạng escape hay entity"
            for n, line in enumerate(body.split("\n"), 1) for c in line if ord(c) in INVISIBLE]


def cmd_pages(args):
    pages = []
    for p in args.path:
        if os.path.isdir(p):
            for base, dirs, names in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                pages += [os.path.join(base, n) for n in sorted(names) if n.endswith(".html")]
        else:
            pages.append(p)
    count = 0
    for path in pages:
        source_path = os.path.splitext(path)[0] + ".md"
        with open(path, encoding="utf-8") as f:
            page = f.read()
        errors = [(path, x) for x in invisible_errors(page)]
        if os.path.exists(source_path):
            with open(source_path, encoding="utf-8") as f:
                source = f.read()
            errors += [(path, x) for x in page_errors(page, source)] + [(source_path, x) for x in invisible_errors(source)]
        elif getattr(args, "standalone", False):
            errors += [(path, x) for x in page_errors(page, None)]
        else:
            errors.append((path, "không có file .md cùng tên"))
        for where, x in errors:
            print(f"{where.replace(os.sep, '/')}: {x}")
        count += len(errors)
    print(f"trang: {len(pages)} · lỗi: {count}")
    return 1 if count or not pages else 0


# Chỗ gọi viết như code: mở bằng `, <code> hay `python …`; từ sau tên script là lệnh khi nó đứng riêng (`x.py a.json` thì không)
COMMAND_CALL = re.compile(r'(?:`|<code>|\bpython\b[^`<|\n]*?\s)"?(?:[\w~.<>-]+/)*([\w-]+\.py)"? ([a-z][a-z0-9-]*)(?![\w./-])')


def _calls(node):
    return {getattr(c.func, "attr", getattr(c.func, "id", "")) for c in ast.walk(node) if isinstance(c, ast.Call)}


def script_commands(sources):
    """{tên file .py: chữ có thể là tên lệnh con} của mỗi script khai lệnh bằng argparse; `sources` {đường dẫn: mã}.
    Lệnh có khi khai qua vòng lặp hay hàm chung (`step_commands(sub, build=…)`), nên nhận mọi chuỗi và tên đối số trong hàm
    khai lệnh, cùng hàm khai lệnh mà nó gọi: thà sót một lệnh sai còn hơn báo nhầm lệnh đúng."""
    declared, makers, plain = {}, {}, set()  # declared {tên file: [(hàm khai lệnh, tên các hàm nó gọi)]}
    for path, source in sources.items():
        name = os.path.basename(path)
        if "add_parser" not in source and "add_subparsers" not in source:
            plain.add(name)
            continue
        try:
            body = ast.parse(source).body
        except (SyntaxError, ValueError, RecursionError):
            continue
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.If)):
                calls = _calls(node)
                if calls & {"add_parser", "add_subparsers"}:
                    declared.setdefault(name, []).append((node, calls))
                    if isinstance(node, ast.FunctionDef):
                        makers.setdefault(node.name, []).append(node)

    def words(node):
        out = {n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        return out | {n.arg.replace("_", "-") for n in ast.walk(node) if isinstance(n, ast.keyword) and n.arg}

    found = {}
    for name, own in declared.items():
        if name not in plain:  # trùng tên với script không có lệnh con thì không rõ tài liệu nói bản nào
            called = [m for _, calls in own for c in calls for m in makers.get(c, [])]
            found[name] = set().union(*(words(n) for n in [n for n, _ in own] + called))
    return found


def command_errors(sources, docs):
    """([(đường dẫn, dòng, script, lệnh)], số script, số chỗ gọi) — `docs` {đường dẫn: chữ}."""
    known, errors, calls = script_commands(sources), [], 0
    for path, text in docs.items():
        for n, line in enumerate(text.splitlines(), 1):
            for script, cmd in COMMAND_CALL.findall(line):
                if script in known:
                    calls += 1
                    if cmd not in known[script]:
                        errors.append((path, n, script, cmd))
    return errors, len(known), calls


def cmd_commands(args):
    sources, docs = {}, {}
    for repo in args.repo:
        for rel in tracked(repo):
            kind = sources if rel.endswith(".py") else docs if rel.endswith((".md", ".html")) else None
            if kind is None or match_glob(rel, args.skip):
                continue
            text = read_text(os.path.join(repo, rel))
            if text is not None:
                kind[f"{os.path.basename(os.path.abspath(repo))}/{rel}"] = text
    errors, scripts, calls = command_errors(sources, docs)
    for path, n, script, cmd in errors:
        print(f"{path}:{n}: `{script} {cmd}`: script không có lệnh này")
    print(f"script: {scripts} · chỗ gọi: {calls} · lỗi: {len(errors)}")
    return 1 if errors else 0


def selftest_commands():
    """Lệnh khai thẳng, qua vòng lặp, qua hàm chung ở file khác; chỗ gọi đúng, sai, và chữ không phải lệnh."""
    sources = {
        "t/a.py": "def main():\n    sub = p.add_subparsers()\n    sub.add_parser('open')\n"
                  "    for name in ('list', 'show'):\n        sub.add_parser(name)\n    common.steps(sub, dry_run=f)\n",
        "t/common.py": "def steps(sub, **handlers):\n    for name in handlers:\n        sub.add_parser(name)\n    sub.add_parser('selftest')\n",
        "t/plain.py": "import sys\nprint(sys.argv)\n",
        "t/two.py": "def main():\n    p.add_subparsers().add_parser('go')\n", "u/two.py": "print(1)\n",
        "t/broken.py": "def main(:\n    sub.add_parser('go')\n",
    }
    good = ("`a.py open`, `t/a.py list`, `a.py show`, `a.py dry-run`, `a.py selftest`\npython -X utf8 -I \"<root>/t/a.py\" open --job x\n"
            "`a.py lock.json` `a.py <job>` `a.py --all` a.py locks the file\n`plain.py lock` `two.py lock` `broken.py lock` `gone.py lock`\n")
    bad = "x\n| `t/a.py lock` | <code>a.py file</code> |\npython -X utf8 t/a.py close --job x\n"
    out = []
    clean = command_errors(sources, {"d.md": good})
    if clean[0] or clean[2] != 6:
        out.append(f"commands: tài liệu đúng phải sạch, 6 chỗ gọi: {clean}")
    found = [(n, script, cmd) for _, n, script, cmd in command_errors(sources, {"d.md": bad})[0]]
    if found != [(2, "a.py", "lock"), (2, "a.py", "file"), (3, "a.py", "close")]:
        out.append(f"commands: ba lệnh không có phải ra đúng dòng: {found}")
    return out


def selftest_pages():
    """Trang khớp thì sạch; mỗi kiểu lệch ra đúng một lỗi của kiểu đó."""
    source = "Gọi `List<int>\nGet()` rồi đọc `Value`.\n"  # tên ngắt dòng giữa chừng trong .md
    page = ('<a href="#a">A</a><section id="a"><code class="k">List&lt;int&gt; Get()</code> <code>Value</code>'
            '<pre><code>var x = Other();</code></pre></section>')
    cases = [
        ("khớp", page, source, []),
        ("tên lạ trong code", page.replace("<code>Value", "<code>Valeu"), source, ["<code> không có trong .md: Valeu"]),
        ("mục lục trỏ hụt", page.replace('href="#a"', 'href="#b"'), source,
         ["href trỏ id không tồn tại: #b", "section không có trong mục lục: #a"]),
        ("section thiếu mục lục", page + '<section id="c"></section>', source, ["section không có trong mục lục: #c"]),
        ("standalone bỏ qua .md", page.replace("<code>Value", "<code>Other"), None, []),
        ("mermaid htmlLabels nuốt thẻ",
         page + '<pre class="mermaid">A["Games/&lt;game&gt;/&lt;br/&gt;x"]</pre><script>htmlLabels:true</script>', None,
         ["mermaid htmlLabels nuốt thẻ <game>: dùng {game} hoặc &amp;lt;game&amp;gt;"]),
        ("mermaid dùng {name} sạch",
         page + '<pre class="mermaid">A["Games/{game}/&lt;br/&gt;x"]</pre><script>htmlLabels:true</script>', None, []),
        ("mermaid không bật htmlLabels",
         page + '<pre class="mermaid">A["Games/&lt;game&gt;/x"]</pre>', None, []),
    ]
    bad = [f"pages · {name}: {page_errors(p, src)}" for name, p, src, want in cases if page_errors(p, src) != want]
    if len(invisible_errors("\ufeffa\nb\u200bc")) != 1 or "dòng 2" not in invisible_errors("\ufeffa\nb\u200bc")[0]:
        bad.append("pages · ký tự vô hình: BOM đầu file phải qua, ZWSP ở dòng 2 phải đỏ")
    return bad


def selftest_dupes(tmp):
    """Đoạn viết lại vài chữ ở file khác phải ra một cặp; khối code, chữ khuôn lặp mọi file, hàng jsonl không ai chép thì không."""
    repo = os.path.join(tmp, "d")
    rule = "Mỗi điều định nghĩa ở một nơi duy nhất, nơi khác trỏ sang và không chép lại nội dung của nó vào file mình"
    boiler = "Đọc trọn file này cùng skill của nó trước khi chạm vào miền đó"
    files = {
        "a.md": f"# A\n\n{boiler}\n\n- {rule}.\n\n```\n{rule}\n```\n",
        "b.md": f"# B\n\n{boiler}\n\n| Luật | {rule.replace('duy nhất', 'thôi')} |\n",
        "c.md": f"# C\n\n{boiler}\n\nMột đoạn khác hẳn nói về thời gian chạy của các phép kiểm trên máy có GPU rời, chỉ mượn "
                f"một khúc: nơi khác trỏ sang và không chép lại nội dung, rồi nói tiếp chuyện đo giờ chạy của từng "
                f"lệnh kiểm trên máy dựng.\n",  # chung 7 bộ ba với `rule`, dưới ngưỡng: không thành cặp
    }
    for i in range(14):  # chữ khuôn nằm ở hơn `common` file thì không thành cặp
        files[f"x{i}.md"] = f"{boiler}\n"
    _git_repo(repo, files)
    rows = os.path.join(tmp, "rows.jsonl")
    with open(rows, "w", encoding="utf-8") as f:
        f.write(json.dumps({"id": "r1", "says": rule}) + "\n" + json.dumps({"id": "r2", "says": "câu không ai viết lại ở đâu cả trong mọi file của kho này đâu"}) + "\n")

    def run(extra):
        ns = argparse.Namespace(repo=[repo], glob=["*.md"], skip=[], extra=extra, threshold=0.5, min_shared=6,
                                min_shingles=8, common=12, limit=50)
        buf, stdout = [], sys.stdout
        sys.stdout = type("W", (), {"write": lambda s, t: buf.append(t), "flush": lambda s: None})()
        try:
            cmd_dupes(ns)
        finally:
            sys.stdout = stdout
        return [l for l in "".join(buf).splitlines() if "  ~  " in l]

    bad = []
    pairs = run([])
    if len(pairs) != 1 or "a.md:" not in pairs[0] or "b.md:" not in pairs[0]:
        bad.append(f"dupes: cần đúng một cặp a.md ~ b.md, được {pairs}")
    pairs = run([f"{rows}:says"])
    if len(pairs) != 2 or any("rows.jsonl#r1.says" not in p for p in pairs):
        bad.append(f"dupes --extra: cần hai cặp chạm r1 (a.md, b.md), được {pairs}")
    return bad


def selftest_dupes_py(tmp):
    """Hàm chép sang file khác, đổi mọi tên cục bộ và lời một câu báo, ra đúng một cặp; hàm khác hẳn, vòng lặp nằm
    trong chính hàm đó và file hỏng cú pháp thì không. Hai dict cùng bộ khoá ở hai file ra một cặp."""
    repo = os.path.join(tmp, "p")
    files = {
        "a.py": '''import os
import shutil


def copy_files(files, folder, log):
    """Chép file vào thư mục đích."""
    os.makedirs(folder, exist_ok=True)
    rows = []
    for index, path in enumerate(files, 1):
        target = os.path.join(folder, f"item-{index}{os.path.splitext(path)[1].lower()}")
        shutil.copy2(path, target)
        log.info("đã chép xong một file vào thư mục đích")
        rows.append((index, target, os.path.getsize(target)))
    return rows
''',
        "b.py": '''import os
import shutil


def stash(sources, out_dir, sink):
    """Cất file."""
    os.makedirs(out_dir, exist_ok=True)
    done = []
    for k, src in enumerate(sources, 1):
        dst = os.path.join(out_dir, f"item-{k}{os.path.splitext(src)[1].lower()}")
        shutil.copy2(src, dst)
        sink.info("file này đã nằm ở chỗ mới, xong phần chép")
        done.append((k, dst, os.path.getsize(dst)))
    return done


def total(table):
    best = None
    for key, value in sorted(table.items()):
        if value > 10 and key.startswith("x"):
            best = max(best or 0, value)
        elif not value:
            raise ValueError("bảng có ô rỗng")
    while best and best % 2:
        best //= 2
    return {"best": best, "size": len(table)}
''',
        "c.py": "def broken(:\n    pass\n",
        "line1.py": '''if item.ready and item.size > 3: rows.append({"path": item.path, "origin": "scan", "kind": "file", "unit": item.unit, "at": clock.now(), "size": len(item.data), "source": item.path, "level": item.level + 1})
''',
        "line2.py": '''import os


if item.ready and item.size > 3: rows.append({"path": item.path, "origin": "scan", "kind": "file", "unit": item.unit, "at": clock.now(), "size": len(item.data), "source": item.path, "level": item.level + 1})
''',
        "rows1.py": '''ROW = {"path": item.path, "origin": "scan", "kind": "file", "unit": item.unit, "at": clock.now(),
       "size": len(item.data), "source": item.path}
''',
        "rows2.py": '''TABLE = []

TABLE.insert(0, {"path": item.path, "origin": "scan", "kind": "file", "unit": item.group, "at": clock.now(),
                 "size": len(item.blob), "source": item.path})
''',
    }
    _git_repo(repo, files)

    def run(glob):
        ns = argparse.Namespace(repo=[repo], glob=glob, skip=[], extra=[], py=True, limit=50, **DUPE_DEFAULTS[True])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            cmd_dupes(ns)
        found = [l for l in out.getvalue().splitlines() if "  ~  " in l]
        run.scores = [l.split(" ", 1)[0] for l in found]
        return [l.split("  ", 1)[1] for l in found], err.getvalue()

    bad = []
    pairs, err = run(["?.py"])
    if pairs != ["p/a.py:5-14  ~  p/b.py:5-14"]:
        bad.append(f"dupes --py: cần đúng một cặp hàm a.py:5-14 ~ b.py:5-14, được {pairs}")
    if run.scores != ["1.00"]:  # chỉ khác tên cục bộ, docstring và lời câu báo: token phải trùng hết
        bad.append(f"dupes --py: bản chép đổi tên cục bộ, docstring, lời câu báo phải chấm 1.00, được {run.scores}")
    if "p/c.py" not in err:
        bad.append(f"dupes --py: file hỏng cú pháp không được nêu ở stderr: {err!r}")
    pairs, _ = run(["rows*.py"])
    if pairs != ["p/rows1.py:1-2  ~  p/rows2.py:3-4"]:
        bad.append(f"dupes --py: cần đúng một cặp dict rows1.py:1-2 ~ rows2.py:3-4, được {pairs}")
    pairs, _ = run(["line*.py"])
    if pairs != ["p/line1.py:1-1  ~  p/line2.py:4-4"]:
        bad.append(f"dupes --py: câu lệnh một dòng chép nguyên cần đúng một cặp line1.py:1-1 ~ line2.py:4-4, được {pairs}")
    return bad


def _git_repo(repo, files):
    """Repo git tạm đã commit các file {đường dẫn: chữ}."""
    for rel, text in files.items():
        p = os.path.join(repo, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    for cmd in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", "-C", repo, *cmd], check=True, capture_output=True)


def selftest():
    """Repo git tạm: đọc qua đường dẫn, import, type C#, trích dẫn, thư mục cha; từ vựng trúng, miễn, miễn cũ."""
    tmp = tempfile.mkdtemp()
    try:
        repo = os.path.join(tmp, "r")
        files = {
            "docs/design.md": "Thiết kế. Xem `Tools~/a.py` và `Data/x/`",
            "Tools~/a.py": "import b\nprint('blueprint 4.2')\n",
            "Tools~/b.py": "X = 1\n",
            "Tools~/orphan.py": "# không ai gọi\n",
            "Editor/Foo.cs": "class Foo {}\n",
            "Editor/Bar.cs": "class Bar { Foo f; }\n",
            "Data/x/one.json": "{}\n",
            "notes.md": "sau đợt restructure\nrestructure được miễn ở đây\n",
        }
        _git_repo(repo, files)
        words = os.path.join(tmp, "w.json")
        spec = {"words": {"restructure": {"re": r"\brestructure\b", "why": "t"}},
                "allow": [{"path": "notes.md", "word": "restructure", "line": "được miễn", "why": "t"},
                          {"path": "gone.md", "word": "restructure", "why": "cũ"}]}
        with open(words, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        out = os.path.join(tmp, "inv.tsv")
        ns = argparse.Namespace(words=words, repo=[repo], outside=[], cite=["docs/design.md=blueprint \\d"], out=out)
        with open(os.devnull, "w") as devnull:
            stdout, sys.stdout = sys.stdout, devnull
            try:
                cmd_inventory(ns)
                code = cmd_vocab(ns)
            finally:
                sys.stdout = stdout
        rows = {l.split("\t")[1]: l.split("\t") for l in open(out, encoding="utf-8").read().splitlines()[1:]}
        expect = {"Tools~/a.py": "1", "Tools~/b.py": "1", "Tools~/orphan.py": "0", "Editor/Foo.cs": "1",
                  "docs/design.md": "1", "notes.md": "0"}
        bad = [f"{k}: readers {rows[k][2]} ≠ {v}" for k, v in expect.items() if rows[k][2] != v]
        if rows["Data/x/one.json"][5] == "0":
            bad.append("Data/x/one.json: không thấy đọc qua thư mục cha")
        if rows["notes.md"][7] != "1":
            bad.append(f"notes.md: vocab {rows['notes.md'][7]} ≠ 1 (một dòng trúng, một dòng miễn)")
        if code != 1:
            bad.append("vocab: không đỏ với chỗ trúng và miễn cũ")
        # đối chứng: bỏ chỗ trúng và miễn cũ thì xanh
        with open(os.path.join(repo, "notes.md"), "w", encoding="utf-8") as f:
            f.write("restructure được miễn ở đây\n")
        spec["allow"] = spec["allow"][:1]
        # file từ vựng nằm trong repo: regex của nó không tự trúng
        ns.words = os.path.join(repo, "words.json")
        with open(ns.words, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        subprocess.run(["git", "-C", repo, "add", "."], check=True, capture_output=True)
        with open(os.devnull, "w") as devnull:
            stdout, sys.stdout = sys.stdout, devnull
            try:
                code = cmd_vocab(ns)
            finally:
                sys.stdout = stdout
        if code != 0:
            bad.append("vocab: đối chứng sạch vẫn đỏ")
        bad += selftest_dupes(tmp)
        bad += selftest_dupes_py(tmp)
        bad += selftest_pages()
        bad += selftest_commands()
        for b in bad:
            print("ĐỎ", b)
        print("selftest: " + ("đỏ" if bad else "xanh"))
        return 1 if bad else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


DUPE_DEFAULTS = {False: {"threshold": 0.5, "min_shared": 6, "min_shingles": 8, "common": 12},
                 # --py: một đoạn code được đếm ở cả đơn vị bao nó (hàm, vòng lặp, if…) nên trần chữ khuôn cao hơn
                 True: {"threshold": 0.55, "min_shared": 6, "min_shingles": 25, "common": 40}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("inventory", "vocab"):
        p = sub.add_parser(name)
        p.add_argument("--words", required=True)
        p.add_argument("--repo", action="append", required=True)
        p.add_argument("--outside", action="append", default=[])
        p.add_argument("--cite", action="append", default=[])
        p.add_argument("--out")
    p = sub.add_parser("dupes")
    p.add_argument("--repo", action="append", required=True)
    p.add_argument("--py", action="store_true", help="soát khối code Python gần giống thay cho đoạn văn")
    p.add_argument("--glob", action="append", default=None, help="file soát, mặc định *.md (--py: *.py)")
    p.add_argument("--skip", action="append", default=[])
    p.add_argument("--extra", action="append", default=[], help="<file.jsonl>:<trường>[,<trường>] — chỉ báo cặp chạm hàng này")
    for flag, kind in (("--threshold", float), ("--min-shared", int), ("--min-shingles", int), ("--common", int)):
        p.add_argument(flag, type=kind)  # mặc định theo chế độ: DUPE_DEFAULTS
    p.add_argument("--limit", type=int, default=400)
    p = sub.add_parser("pages")
    p.add_argument("--standalone", action="store_true",
                   help="cho phép trang .html không có .md cùng tên (soát href, mục lục, ký tự vô hình, Mermaid)")
    p.add_argument("path", nargs="+", help="trang .html, hay thư mục quét mọi .html trong đó")
    p = sub.add_parser("commands")
    p.add_argument("--repo", action="append", required=True)
    p.add_argument("--skip", action="append", default=[], help="glob file không soát (kế hoạch, tài liệu ghi lại một thời điểm)")
    sub.add_parser("selftest")
    args = ap.parse_args()
    if args.cmd == "selftest":
        return selftest()
    if args.cmd == "pages":
        return cmd_pages(args)
    if args.cmd == "commands":
        return cmd_commands(args)
    if args.cmd == "dupes":
        if args.py and args.extra:
            ap.error("--extra là hàng văn xuôi, không đi với --py")
        args.glob = args.glob or (["*.py"] if args.py else ["*.md"])
        for key, value in DUPE_DEFAULTS[args.py].items():
            if getattr(args, key) is None:
                setattr(args, key, value)
        return cmd_dupes(args)
    return cmd_inventory(args) if args.cmd == "inventory" else cmd_vocab(args)


if __name__ == "__main__":
    sys.exit(main())
