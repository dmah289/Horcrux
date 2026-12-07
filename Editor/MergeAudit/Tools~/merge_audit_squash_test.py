"""Ca khó cho merge_audit.py squash, trên dự án giả có submodule và remote trần dựng trong thư mục tạm. Đáp án viết tay.

  python -X utf8 -I merge_audit_squash_test.py      mã 0 khi mọi ca xanh
"""
import contextlib, importlib.util, io, os, pathlib, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("merge_audit.py")
spec = importlib.util.spec_from_file_location("ma", TOOL)
ma = importlib.util.module_from_spec(spec); spec.loader.exec_module(ma)
ENV = {"GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@x", "GIT_COMMITTER_NAME": "c", "GIT_COMMITTER_EMAIL": "c@x",
       "GIT_AUTHOR_DATE": "1700000000 +0700", "GIT_COMMITTER_DATE": "1700000000 +0700"}
os.environ.update(ENV)  # commit-tree trong tool cũng cần danh tính


def g(cwd, *a, check=True):
    p = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, encoding="utf-8")
    if check and p.returncode:
        raise RuntimeError(f"git {a}: {p.stderr}")
    return p.stdout.strip()


def commit(cwd, msg, files=None, link=None, gone=()):
    for k, v in (files or {}).items():
        (cwd / k).write_text(v, encoding="utf-8"); g(cwd, "add", k)
    for k in gone:
        g(cwd, "rm", "-q", k)
    if link:
        g(cwd, "update-index", "--add", "--cacheinfo", f"160000,{link},Sub")
    g(cwd, "commit", "-q", "--allow-empty", "-m", msg)
    return g(cwd, "rev-parse", "HEAD")


def repo(root, name, path):
    bare = root / f"{name}.git"; g(root, "init", "-q", "--bare", "-b", "main", str(bare))
    path.mkdir(parents=True, exist_ok=True); g(path, "init", "-q", "-b", "main")
    g(path, "remote", "add", "origin", str(bare))
    return path


def push(cwd):
    g(cwd, "push", "-q", "-u", "origin", "main")


def fixture(root):
    """Sub: s0 đã push, s1..s4 chưa. Dự án: p0 → s0, p1 → s1 đã push (dự án đẩy trước submodule); p2 → s3 dời a.txt
    sang b.txt, p3 → s4 chưa push."""
    m = repo(root, "main", root / "main")
    sub = repo(root, "sub", m / "Sub")
    s = {"s0": commit(sub, "s0", {"x": "0"})}; push(sub)
    for i in range(1, 5):
        s[f"s{i}"] = commit(sub, f"s{i}", {"x": str(i)})
    p = {"p0": commit(m, "p0", {"a.txt": "a\n", "f.txt": "0\n"}, link=s["s0"])}
    p["p1"] = commit(m, "p1", {"f.txt": "1\n"}, link=s["s1"]); push(m)
    p["p2"] = commit(m, "p2", {"b.txt": "a\n"}, link=s["s3"], gone=["a.txt"])
    p["p3"] = commit(m, "p3", {"f.txt": "3\n"}, link=s["s4"])
    return m, sub, s, p


def msgs(root, **kv):
    args = []
    for label, text in kv.items():
        f = root / f"msg-{label.strip('.') or 'top'}.txt"; f.write_text(text, encoding="utf-8")
        args += ["-m", f"{'.' if label == 'top' else label}={f}"]
    return args


def run(m, *argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = ma.main(["squash", "--repo", str(m), *argv])
    return rc, buf.getvalue()


def heads(m, sub):
    return g(m, "rev-parse", "HEAD"), g(sub, "rev-parse", "HEAD")


results = []


def case(name):
    def deco(fn):
        root = pathlib.Path(tempfile.mkdtemp(prefix="sqt"))
        try:
            fn(root); results.append((name, "xanh", ""))
        except AssertionError as e:
            results.append((name, "ĐỎ", str(e)))
        except Exception as e:
            results.append((name, "ĐỎ", f"{type(e).__name__}: {e}"))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return deco


@case("dự án đã push trỏ s1 → submodule giữ tới s1, gộp s2..s4; dự án gộp p2, p3 trỏ commit gộp; cây không đổi")
def _(root):
    m, sub, s, p = fixture(root)
    old_tree, old_sub_tree = g(m, "rev-parse", "HEAD^{tree}"), g(sub, "rev-parse", "HEAD^{tree}")
    rc, out = run(m, *msgs(root, top="gộp dự án\n", Sub="gộp sub\n"))
    assert rc == 0, out
    new_m, new_s = heads(m, sub)
    assert g(sub, "rev-parse", "HEAD~1") == s["s1"], "submodule phải giữ s1 làm cha của commit gộp"
    assert g(sub, "rev-parse", "HEAD^{tree}") == old_sub_tree, "cây submodule đổi"
    assert g(sub, "log", "-1", "--format=%s") == "gộp sub"
    assert g(m, "rev-parse", "HEAD~1") == p["p1"], "dự án phải giữ p1 (đã push)"
    assert g(m, "rev-parse", "HEAD:Sub") == new_s, "con trỏ chưa tới commit gộp của submodule"
    assert g(m, "diff", "--name-only", p["p3"], "HEAD") == "Sub", "dự án khác đỉnh cũ ngoài con trỏ"
    assert g(m, "ls-tree", "--name-only", "HEAD", "a.txt") == "" and g(m, "show", "HEAD:b.txt") == "a", "file dời mất"
    assert g(m, "diff", "--cached", "--name-only") == "", "index thật lệch HEAD mới"
    assert "s1" in g(sub, "log", "--format=%s", "HEAD") and "ref origin/main" not in out.split("Sub:")[1].split("\n")[1]
    assert "main 1a" not in out


@case("thiếu message → mã 2, không repo nào đổi")
def _(root):
    m, sub, s, p = fixture(root)
    before = heads(m, sub)
    rc, out = run(m, *msgs(root, Sub="gộp sub\n"))
    assert rc == 2 and heads(m, sub) == before and "cần message" in out, out


@case("--dry-run in phần giữ kèm lý do, không đổi gì")
def _(root):
    m, sub, s, p = fixture(root)
    before = heads(m, sub)
    rc, out = run(m, "--dry-run")
    assert rc == 0 and heads(m, sub) == before, out
    assert f"giữ 1 tới {s['s1'][:8]}" in out and "trỏ tới" in out, out


@case("nhánh khác chứa commit giữa cụm → giữ tới đó")
def _(root):
    m, sub, s, p = fixture(root)
    g(sub, "branch", "keep", s["s2"])
    rc, out = run(m, *msgs(root, top="d\n", Sub="s\n"))
    assert rc == 0, out
    assert g(sub, "rev-parse", "HEAD~1") == s["s2"], "phải giữ s2 vì nhánh keep chứa nó"
    assert "ref keep" in out, out


@case("worktree tách rời đứng ở commit giữa cụm → giữ tới đó; worktree chính không tự giữ mình")
def _(root):
    m, sub, s, p = fixture(root)
    g(m, "worktree", "add", "-q", "--detach", str(root / "wt"), p["p2"])
    rc, out = run(m, *msgs(root, top="d\n", Sub="s\n"))
    assert rc == 0, out
    assert g(m, "rev-parse", "HEAD~1") == p["p2"] and "worktree tách rời" in out, out
    assert g(sub, "rev-parse", "HEAD~1") == s["s3"], "p2 trỏ s3 nên submodule giữ tới s3"


@case("con trỏ ở đỉnh dự án trỏ commit giữa cụm submodule → giữ tới commit đó")
def _(root):
    m, sub, s, p = fixture(root)
    s5 = commit(sub, "s5", {"x": "5"})  # submodule đi trước con trỏ đỉnh (s4)
    rc, out = run(m, *msgs(root, top="d\n", Sub="s\n"))
    assert rc == 0, out
    assert g(sub, "rev-parse", "HEAD~1") == s["s4"], "s4 là con trỏ đỉnh, phải giữ"
    assert g(m, "rev-parse", "HEAD:Sub") == s["s4"], "con trỏ không được đổi"


@case("submodule tách rời → mã 2, không đổi")
def _(root):
    m, sub, s, p = fixture(root)
    g(sub, "checkout", "-q", "--detach")
    before = heads(m, sub)
    rc, out = run(m, *msgs(root, top="d\n", Sub="s\n"))
    assert rc == 2 and heads(m, sub) == before and "tách rời" in out, out


@case("con trỏ submodule đã stage ở dự án → mã 2, không đổi")
def _(root):
    m, sub, s, p = fixture(root)
    g(m, "update-index", "--cacheinfo", f"160000,{s['s2']},Sub")
    before = heads(m, sub)
    rc, out = run(m, *msgs(root, top="d\n", Sub="s\n"))
    assert rc == 2 and heads(m, sub) == before and "stage" in out, out


@case("phép chứng minh đỏ được: commit gộp lệch cây → mã 2, nhánh dự án không đổi")
def _(root):
    m, sub, s, p = fixture(root)
    before = g(m, "rev-parse", "HEAD")
    real = ma.resolve_tree
    def fake(n):
        t = real(n)
        return g(n.path, "rev-parse", "HEAD~1^{tree}") if n.label == "." else t
    ma.resolve_tree = fake
    try:
        rc, out = run(m, *msgs(root, top="d\n", Sub="s\n"))
    finally:
        ma.resolve_tree = real
    assert rc == 2 and g(m, "rev-parse", "HEAD") == before and "khác đỉnh cũ" in out, out


for name, res, why in results:
    print(f"{res:4} {name}" + (f"\n      {why[:600]}" if why else ""))
red = sum(r == "ĐỎ" for _, r, _ in results)
print(f"đỏ: {red}/{len(results)}")
sys.exit(1 if red else 0)
