"""Ca khó cho mục "ghép sạch mà sát nhau" của merge_audit.py lines, trên repo giả dựng trong thư mục tạm. Đáp án viết tay
theo số dòng của file base, không gọi lại hàm đang kiểm.

  python -X utf8 -I merge_audit_near_test.py      mã 0 khi mọi ca xanh
"""
import contextlib, importlib.util, io, os, pathlib, re, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("merge_audit.py")
spec = importlib.util.spec_from_file_location("ma", TOOL)
ma = importlib.util.module_from_spec(spec); spec.loader.exec_module(ma)
ENV = {**os.environ, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@x", "GIT_COMMITTER_NAME": "c",
       "GIT_COMMITTER_EMAIL": "c@x", "GIT_AUTHOR_DATE": "1700000000 +0700", "GIT_COMMITTER_DATE": "1700000000 +0700"}
BASE = [f"dòng {i}" for i in range(1, 21)]


def g(cwd, *a, check=True):
    p = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, encoding="utf-8", env=ENV)
    if check and p.returncode:
        raise RuntimeError(f"git {a}: {p.stderr}")
    return p.returncode


def write(m, lines, name="doc.md"):
    (m / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    g(m, "add", name)


def edit(lines, change):
    """change: {số dòng base: chữ mới | None (xoá) | [chữ, …] (thay bằng nhiều dòng)}."""
    out = []
    for i, l in enumerate(lines, 1):
        v = change.get(i, l)
        out += [] if v is None else v if isinstance(v, list) else [v]
    return out


def merged(root, ours, theirs, name="doc.md"):
    """Repo có base, nhánh ours và theirs mỗi bên một commit trên `name`, rồi merge theirs vào ours. Trả (repo, mã merge)."""
    m = root / "r"; m.mkdir(); g(m, "init", "-q", "-b", "ours"); g(m, "config", "core.autocrlf", "false")
    write(m, BASE, name); g(m, "commit", "-q", "-m", "base"); g(m, "branch", "theirs")
    write(m, edit(BASE, ours), name); g(m, "commit", "-q", "-m", "ours")
    g(m, "checkout", "-q", "theirs"); write(m, edit(BASE, theirs), name); g(m, "commit", "-q", "-m", "theirs")
    g(m, "checkout", "-q", "ours")
    return m, g(m, "merge", "--no-ff", "-q", "-m", "merge", "theirs", check=False)


def lines(m, *opts):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = ma.main(["lines", "HEAD", "--repo", str(m), *opts])
    out = buf.getvalue()
    sec = re.search(r"=== ghép sạch mà sát nhau: (\d+) file[^\n]*\n((?:  [^\n]*\n)*)", out)
    return rc, (int(sec.group(1)) if sec else None), (sec.group(2) if sec else ""), out


results = []


def case(name):
    def deco(fn):
        root = pathlib.Path(tempfile.mkdtemp(prefix="nrt"))
        try:
            fn(root); results.append((name, "xanh", ""))
        except AssertionError as e:
            results.append((name, "ĐỎ", str(e)))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return deco


@case("hai bên sửa hai dòng liền nhau thì git báo conflict: mục này chỉ cần báo từ cách 1 dòng")
def _(root):
    _, rc = merged(root, {5: "ours 5"}, {6: "theirs 6"})
    assert rc != 0, "git ghép sạch hai dòng liền nhau: giả định của near_pairs (cách 0 = đã conflict) không còn đúng"


@case("hai bên sửa cách nhau một dòng, git ghép sạch: báo đúng file, số dòng base, mã 1")
def _(root):
    m, rc = merged(root, {5: "ours 5"}, {7: "theirs 7"})
    assert rc == 0, "git báo conflict ở ca phải ghép sạch"
    code, n, body, out = lines(m)
    assert (code, n) == (1, 1), out
    assert "   1 chỗ   doc.md" in body and "dòng base 5 (cha 1) · 7 (cha 2) · cách 1" in body, body
    assert "cha 1 | ours 5" in body and "cha 2 | theirs 7" in body, body


@case("cách bốn dòng: mặc định không báo và mã 0, --near 4 thì báo")
def _(root):
    m, rc = merged(root, {5: "ours 5"}, {10: "theirs 10"})
    assert rc == 0
    code, n, _, out = lines(m)
    assert (code, n) == (0, 0), out
    code, n, body, out = lines(m, "--near", "4")
    assert (code, n) == (1, 1) and "5 (cha 1) · 10 (cha 2) · cách 4" in body, out


@case("một bên chỉ xoá câu, bên kia sửa câu cách một dòng: báo, ghi (chỉ xoá)")
def _(root):
    m, rc = merged(root, {5: None}, {7: "theirs 7"})
    assert rc == 0
    code, n, body, out = lines(m)
    assert (code, n) == (1, 1) and "cha 1 | (chỉ xoá)" in body and "5 (cha 1) · 7 (cha 2) · cách 1" in body, out


@case("một bên chèn dòng mới, bên kia sửa: vị trí chèn ghi `sau n`")
def _(root):
    m, rc = merged(root, {8: ["dòng 8", "ours chèn"]}, {10: "theirs 10"})
    assert rc == 0
    code, n, body, out = lines(m)
    assert (code, n) == (1, 1) and "sau 8 (cha 1) · 10 (cha 2) · cách 1" in body, out


@case("người merge đã viết lại chỗ đó: không còn ở mục này, hiện ở phần dòng mất")
def _(root):
    m, rc = merged(root, {5: "ours 5"}, {7: "theirs 7"})
    assert rc == 0
    write(m, edit(BASE, {5: "ours 5", 7: "viết lại khi merge"})); g(m, "commit", "-q", "--amend", "--no-edit")
    code, n, _, out = lines(m)
    assert (code, n) == (1, 0), out
    assert re.search(r"=== cha 2 [^\n]*: 1 file", out) and "theirs 7" in out, out


@case("hai bên sửa giống hệt cùng một dòng: không báo, mã 0")
def _(root):
    m, rc = merged(root, {5: "cùng một câu"}, {5: "cùng một câu"})
    assert rc == 0
    code, n, _, out = lines(m)
    assert (code, n) == (0, 0), out


@case("asset YAML không soát chỗ sửa sát nhau")
def _(root):
    m, rc = merged(root, {5: "ours 5"}, {7: "theirs 7"}, name="x.asset")
    assert rc == 0
    code, n, _, out = lines(m)
    assert (code, n) == (0, 0), out


@case("--near 0 tắt mục")
def _(root):
    m, rc = merged(root, {5: "ours 5"}, {7: "theirs 7"})
    assert rc == 0
    code, n, _, out = lines(m, "--near", "0")
    assert (code, n) == (0, None), out


def main():
    for name, state, why in results:
        print(f"[{state}] {name}" + (f"\n      {why[:600]}" if why else ""))
    red = sum(1 for _, s, _ in results if s != "xanh")
    print(f"{len(results) - red}/{len(results)} ca xanh")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
