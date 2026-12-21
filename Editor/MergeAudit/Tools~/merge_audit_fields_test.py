"""Ca khó cho mục "field một cha đã bỏ" của merge_audit.py assets, trên repo giả dựng trong thư mục tạm. Đáp án viết tay,
không gọi lại hàm đang kiểm.

  python -X utf8 -I merge_audit_fields_test.py      mã 0 khi mọi ca xanh
"""
import contextlib, importlib.util, io, os, pathlib, re, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("merge_audit.py")
spec = importlib.util.spec_from_file_location("ma", TOOL)
ma = importlib.util.module_from_spec(spec); spec.loader.exec_module(ma)
ENV = {**os.environ, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@x", "GIT_COMMITTER_NAME": "c",
       "GIT_COMMITTER_EMAIL": "c@x", "GIT_AUTHOR_DATE": "1700000000 +0700", "GIT_COMMITTER_DATE": "1700000000 +0700"}
S, T = "5" * 32, "7" * 32
FILLER = "".join(f"  pad{i}: {i}\n" for i in range(8))  # tách hai chỗ sửa để git tự ghép


def g(cwd, *a, check=True):
    p = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, encoding="utf-8", env=ENV)
    if check and p.returncode:
        raise RuntimeError(f"git {a}: {p.stderr}")
    return p.stdout.strip()


def doc(script, body, file_id=11400000):
    return f"--- !u!114 &{file_id}\nMonoBehaviour:\n  m_Script: {{fileID: 11500000, guid: {script}, type: 3}}\n" \
           f"  m_Name: x\n{body}"


def asset(*docs):
    return "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n" + "".join(docs)


def meta(guid):
    return f"fileFormatVersion: 2\nguid: {guid}\n"


def commit(cwd, msg, files=None, remove=()):
    for k, v in (files or {}).items():
        p = cwd / k; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(v, encoding="utf-8"); g(cwd, "add", k)
        if k.endswith((".asset", ".prefab")) and not (cwd / (k + ".meta")).exists():
            (cwd / (k + ".meta")).write_text(meta(f"{abs(hash(k)) % 16 ** 32:032x}"), encoding="utf-8"); g(cwd, "add", k + ".meta")
    for k in remove:
        g(cwd, "rm", "-q", k, k + ".meta")
    g(cwd, "commit", "-q", "--allow-empty", "-m", msg)


def fixture(root):
    """base: script S (a, b dùng field `level`), script T (t dùng field `level`). Nhánh ours, theirs từ base; HEAD ở ours."""
    m = root / "r"; m.mkdir(); g(m, "init", "-q", "-b", "ours")
    commit(m, "base", {
        "Assets/S.cs": "class S {}\n", "Assets/S.cs.meta": meta(S),
        "Assets/T.cs": "class T {}\n", "Assets/T.cs.meta": meta(T),
        "Assets/a.asset": asset(doc(S, "  level: 1\n" + FILLER + "  speed: 3\n")),
        "Assets/b.asset": asset(doc(S, "  level: 2\n" + FILLER + "  speed: 3\n")),
        "Assets/t.asset": asset(doc(T, "  level: 9\n")),
    })
    g(m, "branch", "theirs")
    return m


def rename_level_in_S(m, msg):
    for name, v in (("a", 1), ("b", 2)):
        p = m / f"Assets/{name}.asset"
        p.write_text(p.read_text(encoding="utf-8").replace(f"  level: {v}\n", f"  tier: {v}\n"), encoding="utf-8")
    g(m, "add", "-A"); g(m, "commit", "-q", "-m", msg)


def merge(m, other, resolve=None):
    rc = subprocess.run(["git", "-C", str(m), "merge", "--no-ff", "-q", "-m", "merge", other], capture_output=True,
                        env=ENV).returncode
    if rc:
        for k, v in (resolve or {}).items():
            (m / k).write_text(v, encoding="utf-8"); g(m, "add", k)
        g(m, "commit", "-q", "--no-edit")


def field_rows(m):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        ma.main(["assets", "HEAD", "--repo", str(m)])
    out = buf.getvalue()
    sec = re.search(r"=== field[^\n]*\n((?:  [^\n]*\n)*)", out)
    assert sec, out
    return [l.strip() for l in sec.group(1).splitlines()]


results = []


def case(name):
    def deco(fn):
        root = pathlib.Path(tempfile.mkdtemp(prefix="fdt"))
        try:
            fn(root); results.append((name, "xanh", ""))
        except AssertionError as e:
            results.append((name, "ĐỎ", str(e)))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return deco


@case("đổi tên field: file mới và file conflict lấy bản nhánh kia bị báo, file git tự ghép thì không")
def _(root):
    m = fixture(root)
    rename_level_in_S(m, "ours đổi level → tier")
    g(m, "checkout", "-q", "theirs")
    commit(m, "theirs", {
        "Assets/a.asset": asset(doc(S, "  level: 5\n" + FILLER + "  speed: 3\n")),   # cùng dòng → conflict
        "Assets/b.asset": asset(doc(S, "  level: 2\n" + FILLER + "  speed: 8\n")),   # xa dòng → tự ghép, ra tier
        "Assets/c.asset": asset(doc(S, "  level: 4\n")),                              # file mới
    })
    g(m, "checkout", "-q", "ours")
    merge(m, "theirs", {"Assets/a.asset": asset(doc(S, "  level: 5\n" + FILLER + "  speed: 3\n"))})
    rows = field_rows(m)
    assert len(rows) == 1 and rows[0].startswith("S.level — cha 1 bỏ; merge còn ghi ở 2 file:"), rows
    assert "Assets/a.asset" in rows[0] and "Assets/c.asset" in rows[0] and "b.asset" not in rows[0], rows


@case("đã đổi sang field mới ở mọi file thì sạch")
def _(root):
    m = fixture(root)
    rename_level_in_S(m, "ours đổi level → tier")
    g(m, "checkout", "-q", "theirs")
    commit(m, "theirs", {"Assets/a.asset": asset(doc(S, "  level: 5\n" + FILLER + "  speed: 3\n")),
                         "Assets/c.asset": asset(doc(S, "  level: 4\n"))})
    g(m, "checkout", "-q", "ours")
    rc = subprocess.run(["git", "-C", str(m), "merge", "--no-ff", "-q", "theirs"], capture_output=True, env=ENV).returncode
    assert rc != 0, "phải conflict ở a.asset"
    (m / "Assets/a.asset").write_text(asset(doc(S, "  tier: 5\n" + FILLER + "  speed: 3\n")), encoding="utf-8")
    (m / "Assets/c.asset").write_text(asset(doc(S, "  tier: 4\n")), encoding="utf-8")
    g(m, "add", "-A"); g(m, "commit", "-q", "--no-edit")
    assert field_rows(m) == [], field_rows(m)


@case("field cùng tên ở script khác vẫn dùng thì không báo cho script đó")
def _(root):
    m = fixture(root)
    rename_level_in_S(m, "ours đổi level → tier ở S, T giữ level")
    g(m, "checkout", "-q", "theirs")
    commit(m, "theirs", {"Assets/u.asset": asset(doc(T, "  level: 3\n"))})
    g(m, "checkout", "-q", "ours")
    merge(m, "theirs")
    assert field_rows(m) == [], field_rows(m)


@case("field nhánh kia mới thêm (base không có) thì không báo")
def _(root):
    m = fixture(root)
    rename_level_in_S(m, "ours đổi level → tier")
    g(m, "checkout", "-q", "theirs")
    commit(m, "theirs", {"Assets/c.asset": asset(doc(S, "  tier: 4\n  bonus: 1\n"))})
    g(m, "checkout", "-q", "ours")
    merge(m, "theirs")
    assert field_rows(m) == [], field_rows(m)


@case("một cha xoá hết file của script thì không báo field (phần tham chiếu gãy lo)")
def _(root):
    m = fixture(root)
    commit(m, "ours bỏ S", remove=("Assets/a.asset", "Assets/b.asset"))
    g(m, "checkout", "-q", "theirs")
    commit(m, "theirs", {"Assets/c.asset": asset(doc(S, "  level: 4\n"))})
    g(m, "checkout", "-q", "ours")
    merge(m, "theirs")
    assert field_rows(m) == [], field_rows(m)


@case("cha 2 bỏ field; prefab nhiều document, phần tử list: chỉ document của script đã bỏ bị tính")
def _(root):
    m = fixture(root)
    g(m, "checkout", "-q", "theirs")
    rename_level_in_S(m, "theirs đổi level → tier")
    g(m, "checkout", "-q", "ours")
    commit(m, "ours thêm prefab", {"Assets/p.prefab": asset(doc(T, "  level: 1\n", 1),
                                                            doc(S, "  items:\n  - level: 3\n    speed: 1\n", 2))})
    merge(m, "theirs")
    rows = field_rows(m)
    assert len(rows) == 1 and rows[0].startswith("S.level — cha 2 bỏ; merge còn ghi ở 1 file: Assets/p.prefab"), rows


for name, res, why in results:
    print(f"{res:4} {name}" + (f"\n      {why[:400]}" if why else ""))
red = sum(r == "ĐỎ" for _, r, _ in results)
print(f"đỏ: {red}/{len(results)}")
sys.exit(1 if red else 0)
