"""Ca khó cho `take` (giải từng khối conflict) và cho cách `lines` so file JSON, trên file và repo giả trong thư mục tạm.
Đáp án viết tay.

  python -X utf8 -I merge_audit_take_test.py      mã 0 khi mọi ca xanh
"""
import contextlib, importlib.util, io, os, pathlib, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("merge_audit.py")
spec = importlib.util.spec_from_file_location("ma", TOOL)
ma = importlib.util.module_from_spec(spec); spec.loader.exec_module(ma)
ENV = {**os.environ, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@x", "GIT_COMMITTER_NAME": "c", "GIT_COMMITTER_EMAIL": "c@x"}
# Khối 1 kiểu diff3 (có phần base), khối 2 kiểu thường; hai dòng `đầu`, `giữa`, `cuối` là phần git đã ghép sạch.
TEXT = ("đầu\n<<<<<<< HEAD\nta 1\n||||||| c006f13\ngốc 1\n=======\nxa 1\n>>>>>>> origin/main\ngiữa\n"
        "<<<<<<< HEAD\nta 2\n=======\nxa 2a\nxa 2b\n>>>>>>> origin/main\ncuối")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = ma.main([str(a) for a in argv])
    return code, buf.getvalue()


results = []


def case(name):
    def deco(fn):
        root = pathlib.Path(tempfile.mkdtemp(prefix="mtt"))
        try:
            fn(root); results.append((name, "xanh", ""))
        except AssertionError as e:
            results.append((name, "ĐỎ", str(e)))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return deco


def take(root, *choices, text=TEXT):
    f = root / "a.md"
    f.write_bytes(text.encode("utf-8"))
    code, out = run("take", f, *choices)
    return code, out, f.read_bytes().decode("utf-8")


@case("mỗi khối một lựa chọn, phần ngoài khối giữ nguyên, bỏ phần base")
def _(root):
    code, out, got = take(root, "ours", "theirs")
    assert (code, got) == (0, "đầu\nta 1\ngiữa\nxa 2a\nxa 2b\ncuối"), (code, out, got)


@case("giữ cả hai theo thứ tự chọn, bỏ cả hai")
def _(root):
    assert take(root, "theirs+ours", "none")[2] == "đầu\nxa 1\nta 1\ngiữa\ncuối"
    assert take(root, "none", "ours+theirs")[2] == "đầu\ngiữa\nta 2\nxa 2a\nxa 2b\ncuối"


@case("keep để lại khối đó nguyên dấu, mã 1")
def _(root):
    code, out, got = take(root, "keep", "ours")
    assert code == 1 and "còn 1" in out, (code, out)
    assert got.startswith(TEXT[:TEXT.index("giữa")]) and got.endswith("giữa\nta 2\ncuối"), got


@case("file CRLF: chữ thay lấy từ file LF vẫn ra CRLF, không lẫn hai kiểu")
def _(root):
    (root / "new.txt").write_bytes("mới 1\nmới 2".encode("utf-8"))
    code, out, got = take(root, f"@{root / 'new.txt'}", "ours", text=TEXT.replace("\n", "\r\n"))
    assert (code, got) == (0, "đầu\r\nmới 1\r\nmới 2\r\ngiữa\r\nta 2\r\ncuối"), (code, out, got)


@case("thiếu lựa chọn, chữ lạ, khối thiếu dấu đóng: mã 2, file không đổi")
def _(root):
    for choices, text in ((("ours",), TEXT), (("ours", "their"), TEXT), (("ours",), TEXT.replace(">>>>>>> origin/main\ncuối", "cuối"))):
        code, out, got = take(root, *choices, text=text)
        assert code == 2 and got == text, (choices, code, out)


@case("không lựa chọn: liệt kê khối kèm dòng, không ghi")
def _(root):
    code, out, got = take(root)
    assert code == 1 and got == TEXT, (code, out)
    assert "khối 1 · dòng 2" in out and "khối 2 · dòng 10" in out and "theirs   2 dòng | xa 2a" in out, out


def json_merge(root, base, ours, theirs, merged):
    """`lines` trên merge commit hai cha dựng bằng commit-tree; mỗi đối số là nội dung file cases.json."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "core.autocrlf=false", *a], env=ENV, check=True,
                                    capture_output=True, text=True, encoding="utf-8").stdout.strip()
    git("init", "-q")
    commits = []
    for text, parents in ((base, []), (ours, [0]), (theirs, [0]), (merged, [1, 2])):
        (root / "cases.json").write_text(text, encoding="utf-8", newline="\n")
        git("add", "cases.json")
        commits.append(git("commit-tree", git("write-tree"), "-m", "x", *[o for p in parents for o in ("-p", commits[p])]))
    return run("lines", commits[3], "--repo", root, "--near", "0")


ONE, TWO, FAR = '{"name": "một", "old": "a"}', '{"name": "hai", "old": "b"}', '{"name": "ba", "old": "c"}'


@case("JSON: một bên thêm mục viết nhiều dòng, merge ghi mục đó một dòng: không báo")
def _(root):
    code, out = json_merge(root, f"[{ONE}]", f'[\n {ONE},\n {{\n  "name": "hai",\n  "old": "b"\n }}\n]', f"[{ONE},\n{FAR}]",
                           f"[{ONE},\n{TWO},\n{FAR}]")
    assert code == 0, out


@case("JSON: mục của một cha rơi thì báo từng giá trị, đúng cha")
def _(root):
    code, out = json_merge(root, f"[{ONE}]", f"[{ONE},\n{TWO}]", f"[{ONE},\n{FAR}]", f"[{ONE},\n{FAR}]")
    first, second = out.split("=== cha 2")
    assert code == 1 and '"name": "hai"' in first and '"old": "b"' in first and "0 file" in second.splitlines()[0], out


@case("JSON một bản đọc không được thì so theo dòng, không ném lỗi, không báo nhầm phần còn nguyên")
def _(root):
    code, out = json_merge(root, f"[\n{ONE}\n]", f"[\n{ONE},\n{TWO}\n]", f"[\n{ONE},,\n]", f"[\n{ONE},\n{TWO}\n]")
    first, second = out.split("=== cha 2")
    assert code == 1 and "0 file" in first and ',,' in second, out


def main():
    for name, state, why in results:
        print(f"[{state}] {name}" + (f"\n      {why[:600]}" if why else ""))
    red = sum(1 for _, s, _ in results if s != "xanh")
    print(f"{len(results) - red}/{len(results)} ca xanh")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
