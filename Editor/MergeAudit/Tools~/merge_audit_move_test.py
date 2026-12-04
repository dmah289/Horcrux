"""Ca khó cho merge_audit.py move, trên repo giả dựng trong thư mục tạm. Đáp án viết tay, không gọi lại hàm đang kiểm.

  python -X utf8 -I merge_audit_move_test.py      mã 0 khi mọi ca xanh
"""
import contextlib, importlib.util, io, os, pathlib, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("merge_audit.py")
spec = importlib.util.spec_from_file_location("ma", TOOL)
ma = importlib.util.module_from_spec(spec); spec.loader.exec_module(ma)
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Nguyễn Tác Giả", "GIT_AUTHOR_EMAIL": "a@x", "GIT_COMMITTER_NAME": "c",
       "GIT_COMMITTER_EMAIL": "c@x", "GIT_AUTHOR_DATE": "1700000000 +0700", "GIT_COMMITTER_DATE": "1700000000 +0700"}


def g(cwd, *a, check=True):
    p = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, encoding="utf-8", env=ENV)
    if check and p.returncode:
        raise RuntimeError(f"git {a}: {p.stderr}")
    return p.stdout.strip()


def commit(cwd, msg, files=None, link=None):
    for k, v in (files or {}).items():
        (cwd / k).write_text(v, encoding="utf-8"); g(cwd, "add", k)
    if link:
        g(cwd, "update-index", "--add", "--cacheinfo", f"160000,{link},Sub")
    g(cwd, "commit", "-q", "--allow-empty", "-m", msg)
    return g(cwd, "rev-parse", "HEAD")


LINES = [f"dòng {i}\n" for i in range(1, 13)]


def fixture(root):
    """main: base có f.txt 12 dòng, Sub trỏ s0. Sub: s0 → s1 → s2, và sX rẽ từ s0. Nhánh src, dst từ base; HEAD ở src."""
    m = root / "main"; m.mkdir(); g(m, "init", "-q", "-b", "base")
    sub = m / "Sub"; sub.mkdir(); g(sub, "init", "-q", "-b", "main")
    s = {}
    s["s0"] = commit(sub, "s0", {"x": "0"}); s["s1"] = commit(sub, "s1", {"x": "1"}); s["s2"] = commit(sub, "s2", {"x": "2"})
    g(sub, "checkout", "-q", "-b", "side", s["s0"]); s["sX"] = commit(sub, "sX", {"x": "X"}); g(sub, "checkout", "-q", "main")
    base = commit(m, "base", {"f.txt": "".join(LINES), "g.txt": "g\n"}, link=s["s0"])
    g(m, "branch", "dst"); g(m, "checkout", "-q", "-b", "src")
    return m, s, base


def edit(line_no, text):
    ls = list(LINES); ls[line_no - 1] = text + "\n"; return "".join(ls)


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = ma.main(["move", *argv])
    return rc, buf.getvalue()


results = []


def case(name):
    def deco(fn):
        root = pathlib.Path(tempfile.mkdtemp(prefix="mvt"))
        try:
            fn(root); results.append((name, "xanh", ""))
        except AssertionError as e:
            results.append((name, "ĐỎ", str(e)))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return deco


def refs(m):
    return g(m, "rev-parse", "src"), g(m, "rev-parse", "dst")


@case("submodule conflict, commit con cháu đích → lấy của commit; ngữ cảnh lệch vẫn đúng; tác giả, message giữ")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "dst"); commit(m, "d1", {"f.txt": edit(1, "đích sửa đầu")}, link=s["s1"]); g(m, "checkout", "-q", "src")
    c1 = commit(m, "c1 trỏ Sub\n\nthân nhiều dòng\n", {"g.txt": "g2\n"}, link=s["s2"])
    c2 = commit(m, "c2", {"f.txt": edit(12, "nguồn sửa cuối")})
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 0, out
    assert g(m, "rev-parse", "src") == base, "src chưa lùi về base"
    assert g(m, "rev-parse", "dst:Sub") == s["s2"], "Sub trên dst phải là s2"
    f = g(m, "show", "dst:f.txt").splitlines()
    assert f[0] == "đích sửa đầu" and f[-1] == "nguồn sửa cuối", f"f.txt sai: {f}"
    assert g(m, "show", "dst:g.txt") == "g2"
    assert g(m, "log", "-1", "--format=%an|%ad", "--date=raw", "dst~1") == "Nguyễn Tác Giả|1700000000 +0700"
    assert g(m, "log", "-1", "--format=%B", "dst~1") == "c1 trỏ Sub\n\nthân nhiều dòng"
    assert g(m, "rev-list", "--count", "dst") == "4", "dst phải có base, d1, c1', c2'"
    assert "con cháu" in out, out


@case("đích đã mới hơn commit → giữ bản đích, có ghi chú")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "dst"); commit(m, "d1", link=s["s2"]); g(m, "checkout", "-q", "src")
    commit(m, "c1", {"g.txt": "g2\n"}, link=s["s1"])
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 0, out
    assert g(m, "rev-parse", "dst:Sub") == s["s2"]
    assert "mới hơn" in out, out


@case("submodule rẽ nhánh → mã 1, không nhánh nào đổi")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "dst"); commit(m, "d1", link=s["sX"]); g(m, "checkout", "-q", "src")
    commit(m, "c1", link=s["s1"])
    before = refs(m)
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 1 and refs(m) == before and "rẽ nhánh" in out, out


@case("conflict text → mã 1, không nhánh nào đổi")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "dst"); commit(m, "d1", {"f.txt": edit(5, "đích")}); g(m, "checkout", "-q", "src")
    commit(m, "c1", {"f.txt": edit(5, "nguồn")})
    before = refs(m)
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 1 and refs(m) == before and "f.txt" in out, out


@case("worktree nguồn đang sửa file commit chạm → mã 2 trước khi đổi gì")
def _(root):
    m, s, base = fixture(root)
    commit(m, "c1", {"g.txt": "g2\n"})
    (m / "g.txt").write_text("đang sửa\n", encoding="utf-8")
    before = refs(m)
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 2 and refs(m) == before and "g.txt" in out, out
    assert (m / "g.txt").read_text(encoding="utf-8") == "đang sửa\n"


@case("worktree nguồn sửa file khác → dời được, file đang sửa giữ nguyên")
def _(root):
    m, s, base = fixture(root)
    commit(m, "c1", {"g.txt": "g2\n"})
    (m / "f.txt").write_text("đang sửa\n", encoding="utf-8")
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 0, out
    assert (m / "f.txt").read_text(encoding="utf-8") == "đang sửa\n" and (m / "g.txt").read_text(encoding="utf-8") == "g\n"


@case("commit đã lên remote → mã 2; --keep-source thì chỉ chép")
def _(root):
    m, s, base = fixture(root)
    c1 = commit(m, "c1", {"g.txt": "g2\n"})
    g(m, "update-ref", "refs/remotes/origin/src", c1)
    before = refs(m)
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 2 and refs(m) == before and "remote" in out, out
    rc, out = run("src", "dst", "--range", f"{base}..src", "--keep-source", "--repo", str(m))
    assert rc == 0 and g(m, "rev-parse", "src") == c1 and g(m, "show", "dst:g.txt") == "g2", out


@case("khoảng mặc định theo upstream: chỉ commit chưa push")
def _(root):
    m, s, base = fixture(root)
    c1 = commit(m, "c1 đã push", {"g.txt": "g2\n"})
    g(m, "update-ref", "refs/remotes/origin/src", c1)
    for k, v in (("remote.origin.url", "nowhere"), ("remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"),
                 ("branch.src.remote", "origin"), ("branch.src.merge", "refs/heads/src")):
        g(m, "config", k, v)
    commit(m, "c2 chưa push", {"f.txt": edit(3, "x")})
    rc, out = run("src", "dst", "--repo", str(m))
    assert rc == 0, out
    assert g(m, "rev-parse", "src") == c1, "src phải lùi về đúng commit đã push"
    assert g(m, "log", "--format=%s", "dst") == "c2 chưa push\nbase", g(m, "log", "--format=%s", "dst")


@case("khoảng có merge commit → mã 2")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "-b", "side", base); commit(m, "side", {"h.txt": "h"}); g(m, "checkout", "-q", "src")
    commit(m, "c1", {"g.txt": "g2\n"}); g(m, "merge", "-q", "--no-ff", "-m", "mg", "side")
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 2 and "merge" in out, out


@case("khoảng không tới đỉnh nguồn, không --keep-source → mã 2")
def _(root):
    m, s, base = fixture(root)
    c1 = commit(m, "c1", {"g.txt": "g2\n"}); commit(m, "c2", {"f.txt": edit(2, "y")})
    rc, out = run("src", "dst", "--range", f"{base}..{c1}", "--repo", str(m))
    assert rc == 2 and "đỉnh" in out, out


@case("đích checkout ở worktree khác → ff ở đó, file trong worktree đích cập nhật")
def _(root):
    m, s, base = fixture(root)
    commit(m, "c1", {"g.txt": "g2\n"})
    wt = root / "w"; g(m, "worktree", "add", "-q", str(wt), "dst")
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 0, out
    assert (wt / "g.txt").read_text(encoding="utf-8") == "g2\n" and g(wt, "status", "--porcelain") == "", out


@case("--dry-run → không nhánh nào đổi")
def _(root):
    m, s, base = fixture(root)
    commit(m, "c1", {"g.txt": "g2\n"})
    before = refs(m)
    rc, out = run("src", "dst", "--range", f"{base}..src", "--dry-run", "--repo", str(m))
    assert rc == 0 and refs(m) == before and "→" in out, out


@case("thay đổi đã có trên đích → bỏ qua commit rỗng, vẫn lùi nguồn")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "dst"); d1 = commit(m, "d1", {"g.txt": "g2\n"}); g(m, "checkout", "-q", "src")
    commit(m, "c1 trùng", {"g.txt": "g2\n"})
    rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    assert rc == 0 and g(m, "rev-parse", "dst") == d1 and g(m, "rev-parse", "src") == base, out


@case("phép chứng minh đỏ được: bản chép lệch → mã 2, không nhánh nào đổi")
def _(root):
    m, s, base = fixture(root)
    g(m, "checkout", "-q", "dst"); commit(m, "d1", {"f.txt": edit(1, "đích")}); g(m, "checkout", "-q", "src")
    commit(m, "c1", {"f.txt": edit(12, "nguồn")})
    before = refs(m)
    real = ma.change_lines
    calls = []
    def fake(*a):
        calls.append(a)
        return (["lệch"] if len(calls) % 2 == 0 else []), []
    ma.change_lines = fake
    try:
        rc, out = run("src", "dst", "--range", f"{base}..src", "--repo", str(m))
    finally:
        ma.change_lines = real
    assert rc == 2 and refs(m) == before and "lệch" in out, out


for name, res, why in results:
    print(f"{res:4} {name}" + (f"\n      {why[:400]}" if why else ""))
red = sum(r == "ĐỎ" for _, r, _ in results)
print(f"đỏ: {red}/{len(results)}")
sys.exit(1 if red else 0)
