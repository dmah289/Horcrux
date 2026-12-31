"""Ca khó cho merge_audit.py regroup, trên repo giả có remote trần dựng trong thư mục tạm. Đáp án viết tay.

  python -X utf8 -I merge_audit_regroup_test.py      mã 0 khi mọi ca xanh
"""
import contextlib, importlib.util, io, os, pathlib, re, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("merge_audit.py")
spec = importlib.util.spec_from_file_location("ma", TOOL)
ma = importlib.util.module_from_spec(spec); spec.loader.exec_module(ma)
os.environ.update({"GIT_AUTHOR_NAME": "chạy", "GIT_AUTHOR_EMAIL": "run@x", "GIT_COMMITTER_NAME": "chạy", "GIT_COMMITTER_EMAIL": "run@x"})


def g(cwd, *a, env=None):
    p = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, encoding="utf-8", env={**os.environ, **(env or {})})
    if p.returncode:
        raise RuntimeError(f"git {a}: {p.stderr}")
    return p.stdout.strip()


def commit(cwd, day, msg, files=None, gone=(), who="tác giả"):
    for k, v in (files or {}).items():
        (cwd / k).write_text(v, encoding="utf-8"); g(cwd, "add", k)
    for k in gone:
        g(cwd, "rm", "-q", k)
    date = f"2026-01-{day:02d}T10:00:00+07:00"
    g(cwd, "commit", "-q", "--allow-empty", "-m", msg, env={"GIT_AUTHOR_NAME": who, "GIT_AUTHOR_EMAIL": f"{len(who)}@x",
      "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_NAME": who, "GIT_COMMITTER_DATE": date})
    return g(cwd, "rev-parse", "HEAD")


def fixture(root, name="main"):
    """c1, c2 ngày 1 · c3 ngày 2 thêm lưu.txt, c4 ngày 2 sửa nó · c5 ngày 3 xoá nó, c6 ngày 3. Đã push tới c5."""
    bare = root / f"{name}.git"; g(root, "init", "-q", "--bare", "-b", "main", str(bare))
    m = root / name; m.mkdir(); g(m, "init", "-q", "-b", "main"); g(m, "config", "core.autocrlf", "false")
    g(m, "remote", "add", "origin", str(bare))
    c = {1: commit(m, 1, "c1", {"a": "1"}), 2: commit(m, 1, "c2\n\nthân hai", {"a": "2"}),
         3: commit(m, 2, "c3", {"lưu.txt": "đầu"}), 4: commit(m, 2, "c4", {"lưu.txt": "bản cuối"}),
         5: commit(m, 3, "c5", gone=["lưu.txt"])}
    g(m, "push", "-q", "-u", "origin", "main")
    c[6] = commit(m, 3, "c6\n\nthân sáu", {"a": "6"})
    return m, c


def run(m, *argv, plan=None):
    if plan is not None:
        f = m.parent / "plan.txt"; f.write_text(plan, encoding="utf-8"); argv += ("--plan", str(f))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = ma.main(["regroup", "--repo", str(m), *argv])
    return rc, buf.getvalue()


def head(m):
    return g(m, "rev-parse", "HEAD")


def trees(m, *revs):
    return [g(m, "rev-parse", f"{r}^{{tree}}") for r in revs]


results = []


def case(name):
    def deco(fn):
        root = pathlib.Path(tempfile.mkdtemp(prefix="rgt"))
        try:
            fn(root); results.append((name, "xanh", ""))
        except AssertionError as e:
            results.append((name, "ĐỎ", str(e)))
        except Exception as e:
            results.append((name, "ĐỎ", f"{type(e).__name__}: {e}"))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return deco


@case("gom ba nhóm: cây từng điểm cắt, tác giả, ngày giữ nguyên; nhóm một commit giữ lời; lệnh đẩy in ra chạy được")
def _(root):
    m, c = fixture(root)
    (m / "a").write_text("sửa dở", encoding="utf-8")
    rc, out = run(m, "--trailer", "Ký: ai", plan=f"# chú thích\n{c[2]} ngày một\n\n{c[4][:9]} ngày hai\n{c[5]}\n{c[6]}\n")
    assert rc == 0, out
    assert g(m, "rev-list", "--count", "HEAD") == "4", out
    assert trees(m, "HEAD~3", "HEAD~2", "HEAD~1", "HEAD") == trees(m, c[2], c[4], c[5], c[6]), "cây lệch"
    assert g(m, "log", "-1", "--format=%B", "HEAD~3") == "ngày một\n\nGom 2 commit:\n\n* c1\n* c2\n\nKý: ai"
    assert g(m, "log", "-1", "--format=%B") == "c6\n\nthân sáu", "nhóm một commit phải giữ nguyên lời"
    assert g(m, "log", "-1", "--format=%an %ae %aI %cn %cI", "HEAD~2") == g(m, "log", "-1", "--format=%an %ae %aI %cn %cI", c[4])
    assert (m / "a").read_text(encoding="utf-8") == "sửa dở" and g(m, "status", "--short") == "M a", "chạm cây làm việc hay index"
    assert "tác giả trong phần viết lại" not in out, out
    push = re.search(r"git (push --force-with-lease=\S+ .*)", out).group(1).split()
    assert push[1].endswith(c[5]), "phải khoá theo đỉnh remote cũ"
    g(m, *push)
    assert g(m, "ls-remote", "origin", "refs/heads/main").split()[0] == head(m)
    g(m, *re.search(r"git (update-ref \S+ \w+)", out).group(1).split())
    assert head(m) == c[6], "lệnh lấy lại bản cũ không về đúng đỉnh cũ"


@case("không có --plan: in kế hoạch nháp theo ngày, chỉ chỗ cắt trước lần xoá, không đổi gì; nháp dùng lại được ngay")
def _(root):
    m, c = fixture(root)
    rc, out = run(m)
    assert rc == 0 and head(m) == c[6], out
    assert [l.split()[0] for l in out.splitlines() if not l.startswith("#")] == [c[2][:12], c[4][:12], c[6][:12]], out
    assert f"{c[5][:8]} xoá 1 file; cắt ở {c[4][:8]}" in out, out
    rc, out = run(m, plan=out)
    assert rc == 0 and g(m, "rev-list", "--count", "HEAD") == "3", out


@case("bản cuối của file đã xoá không ở điểm cắt nào → mã 1, không đổi; --allow-lost thì gom")
def _(root):
    m, c = fixture(root)
    plan = f"{c[3]} một\n{c[6]} hai\n"  # c3 còn lưu.txt nhưng là bản đầu, bản cuối ở c4
    rc, out = run(m, plan=plan)
    assert rc == 1 and head(m) == c[6] and f"lưu.txt — xoá ở {c[5][:8]}" in out, out
    rc, out = run(m, "--allow-lost", plan=plan)
    assert rc == 0 and g(m, "rev-list", "--count", "HEAD") == "2", out


@case("file chỉ dời chỗ trong nhóm không bị coi là mất")
def _(root):
    m, c = fixture(root)
    to = commit(m, 4, "thêm", {"x.txt": "nội dung đủ dài để git nhận ra file dời\n" * 4})
    g(m, "mv", "x.txt", "y.txt")
    last = commit(m, 4, "dời và sửa", {"y.txt": "nội dung đủ dài để git nhận ra file dời\n" * 4 + "thêm\n"})
    rc, out = run(m, plan=f"{c[4]} a\n{last} b\n")
    assert rc == 0 and "không còn ở điểm cắt" not in out, out


@case("--base: phần trước giữ nguyên mã commit, chỉ gom phần sau")
def _(root):
    m, c = fixture(root)
    rc, out = run(m, "--base", c[2], plan=f"{c[4]} b\n{c[6]} c\n")
    assert rc == 0 and g(m, "rev-parse", "HEAD~2") == c[2] and g(m, "rev-list", "--count", "HEAD") == "4", out


@case("--dry-run in lịch sử mới, không dời nhánh, tag")
def _(root):
    m, c = fixture(root)
    g(m, "tag", "v1", c[4])
    rc, out = run(m, "--dry-run", plan=f"{c[4]} b\n{c[6]} c\n")
    assert rc == 0 and head(m) == c[6] and g(m, "rev-parse", "v1") == c[4] and "6 commit → 2" in out, out


@case("remote có commit chưa nhận → mã 2, vì đẩy đè sẽ xoá nó")
def _(root):
    m, c = fixture(root)
    other = root / "khác"; g(root, "clone", "-q", str(root / "main.git"), str(other))
    commit(other, 5, "của người khác", {"b": "1"}); g(other, "push", "-q"); g(m, "fetch", "-q")
    rc, out = run(m, plan=f"{c[4]} b\n{c[6]} c\n")
    assert rc == 2 and head(m) == c[6] and "1 commit chưa có trên main" in out, out


@case("kế hoạch sai: không tới đỉnh, sai thứ tự, nhóm thiếu tiêu đề → mã 2, không đổi")
def _(root):
    m, c = fixture(root)
    for plan, why in ((f"{c[4]} b\n", "đỉnh main"), (f"{c[4]} b\n{c[2]} a\n{c[6]} c\n", "không nằm sau"),
                      (f"{c[4]}\n{c[6]} c\n", "cần tiêu đề"), ("", "đỉnh main")):
        rc, out = run(m, plan=plan)
        assert rc == 2 and head(m) == c[6] and why in out, f"{plan!r}: {out}"


@case("tag ở điểm cắt dời theo, tag có lời giữ lời; tag giữa nhóm → mã 2, không đổi")
def _(root):
    m, c = fixture(root)
    g(m, "tag", "nhẹ", c[4]); g(m, "tag", "-a", "v1", "-m", "bản một", c[4])
    plan = f"{c[4]} b\n{c[6]} c\n"
    rc, out = run(m, plan=plan)
    assert rc == 0, out
    assert g(m, "rev-parse", "v1^{commit}") == g(m, "rev-parse", "nhẹ") == g(m, "rev-parse", "HEAD~1"), out
    assert g(m, "for-each-ref", "--format=%(contents:subject)", "refs/tags/v1") == "bản một" and "+refs/tags/v1" in out
    g(m, "reset", "-q", "--hard", c[6]); g(m, "tag", "giữa", c[3])
    rc, out = run(m, plan=plan)
    assert rc == 2 and head(m) == c[6] and "giữa" in out, out


@case("lịch sử có merge: gom được, nhánh khác và người khác còn trên lịch sử cũ thì nêu tên")
def _(root):
    m, c = fixture(root)
    g(m, "checkout", "-q", "-b", "phụ", c[4]); commit(m, 3, "phụ một", {"p": "1"}, who="người hai")
    g(m, "checkout", "-q", "main"); g(m, "merge", "-q", "--no-ff", "-m", "gộp phụ", "phụ")
    tip = head(m)
    rc, out = run(m, plan=f"{c[4]} b\n{tip} c\n")
    assert rc == 0 and trees(m, "HEAD") == trees(m, tip) and g(m, "rev-list", "--count", "HEAD") == "2", out
    assert "* phụ một" in g(m, "log", "-1", "--format=%B") and "phụ: còn đứng trên lịch sử cũ" in out, out
    assert "tác giả trong phần viết lại" in out, out


@case("submodule: báo số commit cũ mà repo cha từng trỏ tới")
def _(root):
    m, c = fixture(root)
    top = root / "cha"; top.mkdir(); g(top, "init", "-q", "-b", "main")
    g(top, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(root / "main.git"), "Sub")
    sub = top / "Sub"; g(sub, "config", "core.autocrlf", "false")
    commit(top, 5, "trỏ c5"); g(sub, "checkout", "-q", "main")
    g(top, "update-index", "--cacheinfo", f"160000,{c[3]},Sub"); g(top, "commit", "-q", "-m", "trỏ c3")
    rc, out = run(sub, plan=f"{c[2]} a\n{c[4]} b\n{c[5]}\n")
    assert rc == 0 and "từng trỏ 2 commit cũ" in out, out


@case("gom lần hai khi lần đầu chưa đẩy: không coi bản cũ của mình là commit người khác, vẫn khoá đúng đỉnh remote, "
      "mang theo danh sách của lần đầu")
def _(root):
    m, c = fixture(root)
    assert run(m, plan=f"{c[4]} đợt đầu\n{c[6]} đợt sau\n")[0] == 0
    rc, out = run(m, "--allow-lost", plan=f"{head(m)} tất cả\n")
    assert rc == 0 and f"--force-with-lease=refs/heads/main:{c[5]} origin" in out, out
    assert g(m, "log", "-1", "--format=%B") == ("tất cả\n\nGom 2 commit:\n\n* đợt đầu\n  * c1\n  * c2\n  * c3\n  * c4\n"
                                                "* đợt sau\n  * c5\n  * c6"), g(m, "log", "-1", "--format=%B")


for name, res, why in results:
    print(f"{res:4} {name}" + (f"\n      {why[:900]}" if why else ""))
red = sum(r == "ĐỎ" for _, r, _ in results)
print(f"đỏ: {red}/{len(results)}")
sys.exit(1 if red else 0)
